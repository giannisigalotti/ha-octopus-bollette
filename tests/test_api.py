"""Tests of the login and of the PDF link lookup of the API client."""

from __future__ import annotations

from datetime import date
from typing import Any
from unittest.mock import AsyncMock

import pytest

from custom_components.octopus_bollette_it.api import (
    BILL_PDF_BY_DATE_QUERY,
    BILL_PDF_QUERY,
    OctopusApiError,
    OctopusAuthError,
    OctopusBillsClient,
)


def _client(answers: dict[str, dict[str, Any]]) -> tuple[OctopusBillsClient, AsyncMock]:
    client = OctopusBillsClient(AsyncMock(), "user@example.com", "secret")
    query = AsyncMock(side_effect=lambda q, v: answers[q])
    client._query = query
    return client, query


async def test_pdf_from_single_bill() -> None:
    """The bill type is passed to the single bill lookup."""
    client, query = _client(
        {BILL_PDF_QUERY: {"data": {"account": {"bill": {"temporaryUrl": "u1"}}}}}
    )
    url = await client.async_get_bill_pdf_url(
        "A-1", "7", "STATEMENT", date(2026, 11, 20)
    )
    assert url == "u1"
    assert query.await_args.args[1]["billType"] == "STATEMENT"


async def test_pdf_fallback_to_bills_of_the_day() -> None:
    """Without a link from the lookup, the bills issued that day are searched."""
    client, query = _client(
        {
            BILL_PDF_QUERY: {"data": {"account": {"bill": None}}},
            BILL_PDF_BY_DATE_QUERY: {
                "data": {
                    "account": {
                        "bills": {
                            "edges": [
                                {"node": {"id": "6", "temporaryUrl": "other"}},
                                {"node": {"id": "7", "temporaryUrl": "u2"}},
                            ]
                        }
                    }
                }
            },
        }
    )
    url = await client.async_get_bill_pdf_url(
        "A-1", "7", "STATEMENT", date(2026, 11, 20)
    )
    assert url == "u2"
    assert query.await_args.args[1] == {"accountNumber": "A-1", "issued": "2026-11-20"}


async def test_pdf_not_found() -> None:
    """No date, no fallback: None."""
    client, _ = _client({BILL_PDF_QUERY: {"data": {"account": {"bill": None}}}})
    assert await client.async_get_bill_pdf_url("A-1", "7") is None


@pytest.mark.parametrize(
    ("code", "error"),
    [
        ("KT-CT-1135", OctopusAuthError),
        ("KT-CT-1199", OctopusApiError),
    ],
)
async def test_login_errors(code: str, error: type[Exception]) -> None:
    """Only refused credentials ask for the password again."""
    client = OctopusBillsClient(AsyncMock(), "user@example.com", "secret")
    client._post = AsyncMock(
        return_value={
            "data": {"obtainKrakenToken": None},
            "errors": [{"message": "x", "extensions": {"errorCode": code}}],
        }
    )
    with pytest.raises(error) as info:
        await client.async_login()
    assert (info.type is OctopusAuthError) == (error is OctopusAuthError)
