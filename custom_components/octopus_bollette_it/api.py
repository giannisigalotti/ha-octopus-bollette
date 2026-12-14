"""Minimal async client for the Octopus Energy Italia (Kraken) GraphQL API."""

from __future__ import annotations

import asyncio
from datetime import UTC, date, datetime
import logging
from typing import Any

import aiohttp

from .const import GRAPHQL_URL, REQUEST_TIMEOUT, TOKEN_LIFETIME

_LOGGER = logging.getLogger(__name__)

# Login error codes that mean the e-mail or the password was refused
# ("Invalid data."); any other failure is temporary and retried later.
REFUSED_CREDENTIALS_CODES = frozenset({"KT-CT-1134", "KT-CT-1135", "KT-CT-1138"})

LOGIN_MUTATION = """
mutation obtainToken($email: String!, $password: String!) {
  obtainKrakenToken(input: {email: $email, password: $password}) {
    token
  }
}
"""

ACCOUNTS_QUERY = """
query accounts {
  viewer {
    accounts {
      number
      status
      balance
    }
  }
}
"""

# Note: openingBalance / closingBalance are deliberately not requested: on some
# PeriodBasedDocument bills the API answers them with an internal error
# (KT-CT-7899), which nulls out the whole bill.
BILLS_QUERY = """
query bills($accountNumber: String!, $after: String) {
  account(accountNumber: $accountNumber) {
    bills(
      first: 20
      after: $after
      includeBillsWithoutPDF: true
      includeHistoricStatements: true
      includeInvoices: true
    ) {
      totalCount
      pageInfo { hasNextPage endCursor }
      edges {
        node {
          __typename
          id
          billType
          fromDate
          toDate
          issuedDate
          ... on PeriodBasedDocumentType {
            pbIdentifier: identifier
            isAnnulled
            totalCharges { netTotal taxTotal grossTotal }
            totalCredits { grossTotal }
            transactions(first: 100) { edges { node { ...billTransaction } } }
          }
          ... on InvoiceType {
            identifier
            isAnnulled
            totalCharges { netTotal taxTotal grossTotal }
            totalCredits { grossTotal }
            transactions(first: 100) { edges { node { ...billTransaction } } }
          }
          ... on StatementType {
            paymentDueDate
            totalCharges { netTotal taxTotal grossTotal }
            totalCredits { grossTotal }
          }
          ... on PreKrakenBillType {
            pkIdentifier: identifier
            pkGrossAmount: grossAmount
          }
        }
      }
    }
  }
}

fragment billTransaction on BillTransactionType {
  __typename
  postedDate
  title
  reasonCode
  amounts { net tax gross }
  ... on BillCharge {
    consumption { startDate endDate quantity unit usageCost supplyCharge }
  }
}
"""

BILL_PDF_QUERY = """
query billPdf($accountNumber: String!, $billId: ID!, $billType: BillTypeEnum) {
  account(accountNumber: $accountNumber) {
    bill(id: $billId, billType: $billType) {
      id
      temporaryUrl
    }
  }
}
"""

# Fallback: the bills issued on a given day, with their PDF links.
BILL_PDF_BY_DATE_QUERY = """
query billPdfByDate($accountNumber: String!, $issued: Date!) {
  account(accountNumber: $accountNumber) {
    bills(
      first: 20
      issuedFromDate: $issued
      issuedToDate: $issued
      includeBillsWithoutPDF: true
      includeHistoricStatements: true
      includeInvoices: true
    ) {
      edges {
        node {
          id
          temporaryUrl
        }
      }
    }
  }
}
"""


class OctopusApiError(Exception):
    """Generic API error."""


class OctopusAuthError(OctopusApiError):
    """The credentials were refused."""


class OctopusConnectionError(OctopusApiError):
    """The API could not be reached."""


class OctopusBillsClient:
    """Read-only client for accounts and bills."""

    def __init__(
        self, session: aiohttp.ClientSession, email: str, password: str
    ) -> None:
        """Store the session and the credentials."""
        self._session = session
        self._email = email
        self._password = password
        self._token: str | None = None
        self._token_time: datetime | None = None

    async def _post(
        self, query: str, variables: dict[str, Any], *, auth: bool
    ) -> dict[str, Any]:
        """Send one GraphQL request and return the decoded JSON body."""
        headers = {"Content-Type": "application/json"}
        if auth:
            await self._ensure_token()
            headers["Authorization"] = self._token or ""
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                resp = await self._session.post(
                    GRAPHQL_URL,
                    json={"query": query, "variables": variables},
                    headers=headers,
                )
                try:
                    body = await resp.json(content_type=None)
                except (aiohttp.ContentTypeError, ValueError) as err:
                    raise OctopusApiError(
                        f"Unexpected response (HTTP {resp.status})"
                    ) from err
        except (TimeoutError, aiohttp.ClientError) as err:
            raise OctopusConnectionError(str(err) or type(err).__name__) from err
        if not isinstance(body, dict):
            raise OctopusApiError(f"Unexpected response (HTTP {resp.status})")
        return body

    @staticmethod
    def _error_codes(body: dict[str, Any]) -> list[str]:
        return [
            str((err.get("extensions") or {}).get("errorCode", ""))
            for err in body.get("errors") or []
        ]

    async def async_login(self) -> None:
        """Obtain a new token; raise OctopusAuthError on refused credentials."""
        body = await self._post(
            LOGIN_MUTATION,
            {"email": self._email, "password": self._password},
            auth=False,
        )
        token = ((body.get("data") or {}).get("obtainKrakenToken") or {}).get("token")
        if not token:
            messages = [e.get("message") for e in body.get("errors") or []]
            codes = self._error_codes(body)
            _LOGGER.debug("Login failed: %s %s", messages, codes)
            if REFUSED_CREDENTIALS_CODES.intersection(codes):
                raise OctopusAuthError("Login refused")
            raise OctopusApiError(f"Login failed: {messages or codes}")
        self._token = token
        self._token_time = datetime.now(UTC)

    async def _ensure_token(self) -> None:
        if (
            self._token is None
            or self._token_time is None
            or datetime.now(UTC) - self._token_time > TOKEN_LIFETIME
        ):
            await self.async_login()

    async def _query(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        """Run an authenticated query, renewing the token once if needed."""
        body = await self._post(query, variables, auth=True)
        if body.get("data") is None and body.get("errors"):
            # Most likely an expired or revoked token: log in again and retry once.
            self._token = None
            body = await self._post(query, variables, auth=True)
            if body.get("data") is None:
                messages = [e.get("message") for e in body.get("errors") or []]
                raise OctopusApiError(f"Query failed: {messages}")
        return body

    async def async_get_accounts(self) -> list[dict[str, Any]]:
        """Return the accounts visible to the logged-in user."""
        body = await self._query(ACCOUNTS_QUERY, {})
        viewer = (body.get("data") or {}).get("viewer") or {}
        return [acc for acc in viewer.get("accounts") or [] if acc]

    async def async_get_bills(self, account_number: str) -> list[dict[str, Any]]:
        """Return every bill of an account, oldest pages included."""
        bills: list[dict[str, Any]] = []
        after: str | None = None
        while True:
            body = await self._query(
                BILLS_QUERY, {"accountNumber": account_number, "after": after}
            )
            if body.get("errors"):
                _LOGGER.debug(
                    "Partial errors reading bills of %s: %s",
                    account_number,
                    [e.get("message") for e in body["errors"]][:5],
                )
            conn = ((body.get("data") or {}).get("account") or {}).get("bills") or {}
            bills.extend(
                edge["node"]
                for edge in conn.get("edges") or []
                if edge and edge.get("node")
            )
            page = conn.get("pageInfo") or {}
            if not page.get("hasNextPage") or not page.get("endCursor"):
                return bills
            after = page["endCursor"]

    async def async_get_bill_pdf_url(
        self,
        account_number: str,
        bill_id: str,
        bill_type: str | None = None,
        issued: date | None = None,
    ) -> str | None:
        """Return a fresh temporary URL of a bill PDF, if available.

        The single bill lookup needs the bill type; when it still gives nothing,
        the bills issued on the same day are listed and matched by id.
        """
        body = await self._query(
            BILL_PDF_QUERY,
            {
                "accountNumber": account_number,
                "billId": bill_id,
                "billType": bill_type or None,
            },
        )
        account = (body.get("data") or {}).get("account") or {}
        if url := (account.get("bill") or {}).get("temporaryUrl"):
            return url
        if body.get("errors"):
            _LOGGER.debug(
                "PDF lookup of bill %s: %s",
                bill_id,
                [e.get("message") for e in body["errors"]][:3],
            )
        if issued is None:
            return None
        body = await self._query(
            BILL_PDF_BY_DATE_QUERY,
            {"accountNumber": account_number, "issued": issued.isoformat()},
        )
        conn = ((body.get("data") or {}).get("account") or {}).get("bills") or {}
        for edge in conn.get("edges") or []:
            node = (edge or {}).get("node") or {}
            if str(node.get("id")) == str(bill_id) and node.get("temporaryUrl"):
                return node["temporaryUrl"]
        return None
