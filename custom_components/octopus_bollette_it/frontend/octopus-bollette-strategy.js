/**
 * Dashboard strategy "custom:octopus-bollette".
 *
 * Builds a dashboard for every Octopus Energy Italia account found in Home
 * Assistant: last bill with its PDF, year-on-year comparison, month by month
 * detail, list of bills and charts that follow the period selector.
 *
 * Usage (raw configuration editor of a dashboard):
 *
 *   strategy:
 *     type: custom:octopus-bollette
 *
 * Options (all optional):
 *
 *   title: Bollette            # dashboard title
 *   names:                     # friendly names for the account views
 *     A-1B2C3D4E: Casa
 *   accounts:                  # show only these accounts
 *     - A-1B2C3D4E
 *   overview: true|false       # "Summary" view (default: with 2+ accounts)
 */

const DOMAIN = "octopus_bollette_it";
const COLLECTION_KEY = "energy_bollette";

const STRINGS = {
  it: {
    dec: ",",
    summary: "Riepilogo",
    electricity: "Luce",
    gas: "Gas",
    trend: "andamento",
    lastBill: "Ultima bolletta",
    issued: "emessa il",
    number: "n.",
    openPdf: "Apri il PDF",
    noBill: "Nessuna bolletta.",
    vs: "contro",
    months: "mesi",
    consumption: "Consumo",
    totalCost: "Spesa totale",
    fixed: "Quota fissa",
    variableCost: "Spesa senza quota fissa",
    avgPrice: "Prezzo medio",
    variablePrice: "Prezzo senza quota fissa",
    footnote:
      "Prezzi in €/{u}, IVA e imposte incluse. \"Senza quota fissa\" = spesa meno la quota fissa mensile: è il costo che dipende davvero dai consumi.",
    nothingToCompare:
      "Non ci sono ancora mesi da confrontare con l'anno precedente.",
    noData: "Nessun dato.",
    monthByMonth: "Mese per mese",
    allBills: "Tutte le bollette",
    month: "Mese",
    perUnitNoFixed: "€/{u} senza q. fissa",
    bill: "Bolletta",
    period: "Periodo",
    amount: "Importo",
    consumptionChart: "Consumi",
    costChart: "Spesa (€)",
    selected: "Periodo selezionato",
    previousYear: "Stesso mese, anno prima",
    yearCost: "Spesa anno in corso",
    yearChange: "Variazione su anno precedente",
    monthsLong: [
      "gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
      "agosto", "settembre", "ottobre", "novembre", "dicembre",
    ],
    monthsShort: [
      "gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott",
      "nov", "dic",
    ],
    monthsCap: [
      "Gen", "Feb", "Mar", "Apr", "Mag", "Giu", "Lug", "Ago", "Set", "Ott",
      "Nov", "Dic",
    ],
    noAccounts:
      "Nessun conto Octopus trovato. Aggiungi l'integrazione \"Octopus Energy Italia Bollette\" in Impostazioni → Dispositivi e servizi.",
  },
  en: {
    dec: ".",
    summary: "Summary",
    electricity: "Electricity",
    gas: "Gas",
    trend: "trend",
    lastBill: "Latest bill",
    issued: "issued on",
    number: "no.",
    openPdf: "Open the PDF",
    noBill: "No bills.",
    vs: "vs",
    months: "months",
    consumption: "Consumption",
    totalCost: "Total cost",
    fixed: "Fixed charge",
    variableCost: "Cost without fixed charge",
    avgPrice: "Average price",
    variablePrice: "Price without fixed charge",
    footnote:
      "Prices in €/{u}, taxes included. \"Without fixed charge\" = cost minus the monthly fixed charge: the part that really depends on usage.",
    nothingToCompare: "No months to compare with the previous year yet.",
    noData: "No data.",
    monthByMonth: "Month by month",
    allBills: "All bills",
    month: "Month",
    perUnitNoFixed: "€/{u} w/o fixed",
    bill: "Bill",
    period: "Period",
    amount: "Amount",
    consumptionChart: "Consumption",
    costChart: "Cost (€)",
    selected: "Selected period",
    previousYear: "Same month, year before",
    yearCost: "Cost this year",
    yearChange: "Change vs previous year",
    monthsLong: [
      "January", "February", "March", "April", "May", "June", "July",
      "August", "September", "October", "November", "December",
    ],
    monthsShort: [
      "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct",
      "nov", "dec",
    ],
    monthsCap: [
      "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct",
      "Nov", "Dec",
    ],
    noAccounts:
      "No Octopus account found. Add the \"Octopus Energy Italia Bollette\" integration in Settings → Devices & services.",
  },
};

const list = (items) => "[" + items.map((x) => `'${x}'`).join(",") + "]";

// Jinja macro that formats a number with the language's decimal separator.
const macroN = (L) =>
  `{%- macro n(x, d=2) -%}{{ ('%.' ~ d ~ 'f') | format(x) | replace('.', '${L.dec}') }}{%- endmacro -%}`;

// --- Markdown templates (rendered live by Home Assistant) -------------------

function billTemplate(L, billId) {
  return `{%- set e = '${billId}' -%}
{%- set a = states[e].attributes if states[e] is defined else {} -%}
{%- set nomi = ${list(L.monthsLong)} -%}
{%- if a.get('numero') -%}
{%- set d = as_datetime(a.dal) -%}
<ha-icon icon="mdi:receipt-text-outline"></ha-icon> ${L.lastBill} · {{ nomi[d.month-1] }} {{ d.year }}
# {{ ('%.2f' | format(states(e) | float(0))) | replace('.', '${L.dec}') }} €
{{ (a.consumo | round(0) | int) ~ ' ' ~ a.unita if a.consumo is not none else '' }} · ${L.issued} {{ as_timestamp(a.emessa) | timestamp_custom('%d/%m/%Y') }} · ${L.number} {{ a.numero }}

{%- if a.pdf %}

<a href="{{ a.pdf }}" target="_blank"><ha-icon icon="mdi:file-pdf-box"></ha-icon> ${L.openPdf}</a>
{%- endif -%}
{%- else -%}
${L.noBill}
{%- endif -%}`;
}

function comparisonTemplate(L, costId, unit) {
  return `{%- set m = state_attr('${costId}', 'mesi') or [] -%}
{%- set u = '${unit}' -%}
{%- if m -%}
{%- set ns = namespace(q={}, c={}, f={}) -%}
{%- for x in m -%}
{%- set ns.q = dict(ns.q, **{x.mese: x.consumo}) -%}{%- set ns.c = dict(ns.c, **{x.mese: x.costo}) -%}{%- set ns.f = dict(ns.f, **{x.mese: x.fisso}) -%}
{%- endfor -%}
{%- set last = (m | last).mese -%}
{%- set y = last[:4] | int -%}{%- set L = last[5:] | int -%}
{%- set t = namespace(n=[], q0=0, q1=0, c0=0, c1=0, f0=0, f1=0) -%}
{%- for i in range(1, L + 1) -%}
{%- set a = '%04d-%02d' | format(y - 1, i) -%}{%- set b = '%04d-%02d' | format(y, i) -%}
{%- if a in ns.c and b in ns.c -%}
{%- set t.n = t.n + [i] -%}
{%- set t.q0 = t.q0 + ns.q[a] -%}{%- set t.q1 = t.q1 + ns.q[b] -%}
{%- set t.c0 = t.c0 + ns.c[a] -%}{%- set t.c1 = t.c1 + ns.c[b] -%}
{%- set t.f0 = t.f0 + ns.f[a] -%}{%- set t.f1 = t.f1 + ns.f[b] -%}
{%- endif -%}
{%- endfor -%}
{%- set nomi = ${list(L.monthsShort)} -%}
${macroN(L)}
{%- macro delta(a, b, lower_is_good=true) -%}
{%- if a -%}{%- set p = (b - a) / a * 100 -%}{{ ('🟢' if (p < 0) == lower_is_good else '🔴') if p | abs >= 0.5 else '⚪' }} {{ ('%+.0f' | format(p)) | replace('-', '−') }}%{%- else -%}—{%- endif -%}
{%- endmacro -%}
{%- if t.n -%}
**{{ y }} ${L.vs} {{ y - 1 }}** · {{ nomi[t.n[0]-1] }}–{{ nomi[t.n[-1]-1] }} ({{ t.n | count }} ${L.months})

| | {{ y - 1 }} | {{ y }} | Δ |
|:--|--:|--:|--:|
| ${L.consumption} | {{ n(t.q0, 0) }} {{ u }} | {{ n(t.q1, 0) }} {{ u }} | {{ delta(t.q0, t.q1) }} |
| ${L.totalCost} | {{ n(t.c0) }} € | {{ n(t.c1) }} € | {{ delta(t.c0, t.c1) }} |
| ${L.fixed} | {{ n(t.f0) }} € | {{ n(t.f1) }} € | {{ delta(t.f0, t.f1) }} |
| ${L.variableCost} | {{ n(t.c0 - t.f0) }} € | {{ n(t.c1 - t.f1) }} € | {{ delta(t.c0 - t.f0, t.c1 - t.f1) }} |
| ${L.avgPrice} | {{ n(t.c0 / t.q0, 3) if t.q0 else '—' }} | {{ n(t.c1 / t.q1, 3) if t.q1 else '—' }} | {{ delta(t.c0 / t.q0, t.c1 / t.q1) if t.q0 and t.q1 else '—' }} |
| **${L.variablePrice}** | **{{ n((t.c0 - t.f0) / t.q0, 3) if t.q0 else '—' }}** | **{{ n((t.c1 - t.f1) / t.q1, 3) if t.q1 else '—' }}** | **{{ delta((t.c0 - t.f0) / t.q0, (t.c1 - t.f1) / t.q1) if t.q0 and t.q1 else '—' }}** |

<sub>${L.footnote.replace("{u}", "{{ u }}")}</sub>
{%- else -%}
${L.nothingToCompare}
{%- endif -%}
{%- else -%}${L.noData}{%- endif -%}`;
}

function detailsTemplate(L, costId, billId, unit) {
  return `{%- set m = state_attr('${costId}', 'mesi') or [] -%}
{%- set b = state_attr('${billId}', 'bollette') or [] -%}
{%- set u = '${unit}' -%}
${macroN(L)}
{%- set nomi = ${list(L.monthsCap)} -%}
<details><summary><b>${L.monthByMonth}</b></summary>

| ${L.month} | {{ u }} | € | ${L.perUnitNoFixed.replace("{u}", "{{ u }}")} |
|:--|--:|--:|--:|
{% for x in m | reverse -%}
| {{ nomi[x.mese[5:] | int - 1] }} {{ x.mese[:4] }} | {{ n(x.consumo, 0) }} | {{ n(x.costo) }} | {{ n((x.costo - x.fisso) / x.consumo, 3) if x.consumo else '—' }} |
{% endfor %}
</details>

<details><summary><b>${L.allBills}</b> ({{ b | count }})</summary>

| ${L.bill} | ${L.period} | ${L.consumption} | ${L.amount} | |
|:--|:--|--:|--:|:-:|
{% for x in b -%}
| {{ x.numero }} | {{ as_timestamp(x.dal) | timestamp_custom('%m/%Y') if x.dal else '—' }} | {{ (n(x.consumo, 0) ~ ' ' ~ x.unita) if x.consumo is not none else '—' }} | {{ n(x.importo) }} € | {% if x.pdf %}<a href="{{ x.pdf }}" target="_blank"><ha-icon icon="mdi:file-pdf-box"></ha-icon></a>{% endif %} |
{% endfor %}
</details>`;
}

// --- Discovery --------------------------------------------------------------

/** Find the supplies of this integration through the entity registry. */
function discoverSupplies(hass) {
  const byDevice = {};
  for (const entry of Object.values(hass.entities || {})) {
    if (entry.platform !== DOMAIN || !entry.device_id || !entry.translation_key)
      continue;
    (byDevice[entry.device_id] ||= {})[entry.translation_key] = entry.entity_id;
  }

  const supplies = [];
  for (const [deviceId, keys] of Object.entries(byDevice)) {
    const billId = keys.last_bill;
    const costId = keys.last_month_cost;
    if (!billId || !costId) continue;
    const device = (hass.devices || {})[deviceId] || {};
    const attrs = (hass.states[billId] || {}).attributes || {};
    const deviceName = device.name || "";
    const account =
      attrs.conto || (deviceName.match(/A-[0-9A-Za-z]+/) || [])[0] || deviceId;
    const commodity =
      attrs.fornitura ||
      (device.model === "Gas" || / gas$/i.test(deviceName) ? "gas" : "electricity");
    const slug = account.toLowerCase().replace(/-/g, "_");
    const stat = (kind) =>
      attrs[`statistica_${kind}`] || `${DOMAIN}:${slug}_${commodity}_${kind}`;
    const consumptionUnit = ((hass.states[keys.last_month_consumption] || {})
      .attributes || {}).unit_of_measurement;
    supplies.push({
      account,
      commodity,
      keys,
      billId,
      costId,
      unit: consumptionUnit || (commodity === "gas" ? "m³" : "kWh"),
      consumptionStat: stat("consumption"),
      costStat: stat("cost"),
    });
  }
  return supplies;
}

function groupByAccount(supplies, config) {
  const wanted = Array.isArray(config.accounts)
    ? config.accounts.map((a) => String(a).toUpperCase())
    : null;
  const accounts = {};
  for (const s of supplies) {
    if (wanted && !wanted.includes(s.account.toUpperCase())) continue;
    (accounts[s.account] ||= []).push(s);
  }
  for (const group of Object.values(accounts))
    group.sort((a, b) => (a.commodity === "gas") - (b.commodity === "gas"));
  return Object.entries(accounts).sort(([a], [b]) => a.localeCompare(b));
}

// --- Cards ------------------------------------------------------------------

const icons = { electricity: "mdi:flash", gas: "mdi:fire" };

function supplySections(L, s) {
  const name = L[s.commodity];
  return [
    {
      type: "grid",
      cards: [
        { type: "heading", heading: name, icon: icons[s.commodity] },
        { type: "markdown", content: billTemplate(L, s.billId) },
        { type: "markdown", content: comparisonTemplate(L, s.costId, s.unit) },
        {
          type: "markdown",
          content: detailsTemplate(L, s.costId, s.billId, s.unit),
        },
      ],
    },
    {
      type: "grid",
      cards: [
        {
          type: "heading",
          heading: `${name}: ${L.trend}`,
          icon: "mdi:chart-bar",
          heading_style: "subtitle",
        },
        chart(L, `${L.consumptionChart} (${s.unit})`, s.unit, [
          s.consumptionStat,
        ]),
        chart(L, L.costChart, "€", [s.costStat]),
      ],
    },
  ];
}

function chart(L, title, unit, [stat]) {
  return {
    type: "statistics-graph",
    title,
    chart_type: "bar",
    period: "month",
    stat_types: ["change"],
    energy_date_selection: true,
    collection_key: COLLECTION_KEY,
    unit,
    entities: [
      { entity: stat, name: L.selected },
      { entity: `${stat}_previous_year`, name: L.previousYear },
    ],
  };
}

function accountView(L, account, supplies, config) {
  const friendly = (config.names || {})[account];
  return {
    title: friendly || account,
    path: `bollette-${account.toLowerCase()}`,
    type: "sections",
    max_columns: 2,
    icon: "mdi:receipt-text",
    sections: supplies.flatMap((s) => supplySections(L, s)),
    footer: {
      card: {
        type: "energy-date-selection",
        collection_key: COLLECTION_KEY,
        disable_compare: true,
        opening_direction: "right",
        vertical_opening_direction: "up",
      },
    },
  };
}

function overviewView(L, accounts, config) {
  const sections = accounts.map(([account, supplies]) => ({
    type: "grid",
    cards: [
      {
        type: "heading",
        heading: (config.names || {})[account] || account,
        icon: "mdi:home-lightning-bolt-outline",
        badges: [],
      },
      ...supplies.flatMap((s) => [
        {
          type: "tile",
          entity: s.billId,
          name: `${L[s.commodity]} · ${L.lastBill}`,
          icon: icons[s.commodity],
          vertical: false,
          features_position: "bottom",
        },
        ...(s.keys.year_cost_change
          ? [
              {
                type: "tile",
                entity: s.keys.year_cost_change,
                name: `${L[s.commodity]} · ${L.yearChange}`,
                icon: "mdi:swap-vertical",
                vertical: false,
              },
            ]
          : []),
      ]),
    ],
  }));
  return {
    title: L.summary,
    path: "riepilogo",
    type: "sections",
    max_columns: 3,
    icon: "mdi:view-dashboard-outline",
    sections,
  };
}

// --- Strategy ---------------------------------------------------------------

class OctopusBolletteDashboardStrategy extends HTMLElement {
  static async generate(config, hass) {
    const L = STRINGS[(hass.language || "en").startsWith("it") ? "it" : "en"];
    const accounts = groupByAccount(discoverSupplies(hass), config || {});
    const title = (config && config.title) || "Octopus Bollette";

    if (!accounts.length) {
      return {
        title,
        views: [
          {
            title,
            path: "bollette",
            cards: [{ type: "markdown", content: L.noAccounts }],
          },
        ],
      };
    }

    const views = accounts.map(([account, supplies]) =>
      accountView(L, account, supplies, config || {}),
    );
    const showOverview =
      (config || {}).overview ?? accounts.length > 1;
    if (showOverview) views.unshift(overviewView(L, accounts, config || {}));
    return { title, views };
  }
}

/**
 * View strategy: one tab of a normal dashboard, generated by itself.
 *
 *   views:
 *     - title: Bollette          # tab title and icon are set here: Home
 *       icon: mdi:receipt-text   # Assistant ignores the generated ones
 *       strategy:
 *         type: custom:octopus-bollette
 *         account: A-1B2C3D4E   # optional: with one account it is implied;
 *                               # with several and no account: the summary
 *
 * Also accepts `names` and `accounts`, like the dashboard strategy.
 */
class OctopusBolletteViewStrategy extends HTMLElement {
  static async generate(config, hass) {
    const cfg = config || {};
    const L = STRINGS[(hass.language || "en").startsWith("it") ? "it" : "en"];
    const accounts = groupByAccount(discoverSupplies(hass), cfg);
    const wanted = cfg.account && String(cfg.account).toUpperCase();
    const found = wanted
      ? accounts.filter(([a]) => a.toUpperCase() === wanted)
      : accounts;

    let view;
    if (!found.length) {
      view = {
        title: cfg.title || "Octopus",
        path: "bollette",
        cards: [{ type: "markdown", content: L.noAccounts }],
      };
    } else if (found.length === 1) {
      view = accountView(L, found[0][0], found[0][1], cfg);
    } else {
      view = overviewView(L, found, cfg);
    }
    return view;
  }
}

customElements.define(
  "ll-strategy-dashboard-octopus-bollette",
  OctopusBolletteDashboardStrategy,
);
customElements.define(
  "ll-strategy-view-octopus-bollette",
  OctopusBolletteViewStrategy,
);

export { OctopusBolletteDashboardStrategy, OctopusBolletteViewStrategy };
