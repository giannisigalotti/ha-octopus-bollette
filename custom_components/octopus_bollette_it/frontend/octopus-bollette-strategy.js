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
 *   hide:                      # blocks to leave out of the account views
 *     - bill                   #   last bill with PDF link
 *     - comparison             #   year-on-year table
 *     - details                #   month by month and list of bills
 *     - charts                 #   both charts (or consumption_chart / cost_chart)
 *     - period_selector        #   the period picker in the footer
 *     - gas                    #   a whole supply (electricity / gas)
 *   order:                     # order of the blocks (the rest follows)
 *     - charts                 #   bill, comparison, details, charts,
 *     - bill                   #   consumption_chart, cost_chart
 *
 * The dashboard and section strategies also have a visual editor and are
 * listed in Home Assistant's pickers ("Add dashboard", "Create section >
 * Automatic section"); the view strategy is configured in YAML only.
 *
 * Every block is also a card of its own (see "Cards of their own" below), and
 * the strategies are built from those cards: after "Take control" each block
 * stays a small card with a visual editor.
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
    thisYear: "Ultimi 12 mesi",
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
    chooseAccount:
      "Scegli il conto da mostrare nelle opzioni della sezione.",
    chooseAccountCard: "Scegli il conto nelle opzioni della card.",
    cardNames: {
      bill: "Octopus Bollette: ultima bolletta",
      comparison: "Octopus Bollette: confronto con l'anno prima",
      details: "Octopus Bollette: mese per mese e bollette",
      chart: "Octopus Bollette: grafico",
    },
    cardDescriptions: {
      bill: "Importo, consumo e PDF dell'ultima bolletta di luce o gas.",
      comparison: "Consumi, spesa e prezzi a confronto con lo stesso periodo dell'anno prima.",
      details: "Il dettaglio mese per mese e l'elenco di tutte le bollette.",
      chart: "Consumi o spesa mensili, a confronto con l'anno prima.",
    },
    editor: {
      title: "Titolo della dashboard",
      overview: "Scheda Riepilogo",
      overviewAuto: "Automatica (solo con più conti)",
      overviewYes: "Sempre",
      overviewNo: "Mai",
      accounts: "Conti da mostrare (vuoto = tutti)",
      hide: "Blocchi da nascondere",
      order: "Ordine dei blocchi",
      orderHelp:
        "Scegli i blocchi nell'ordine in cui li vuoi e trascinali per spostarli. Quelli non scelti seguono in fondo.",
      account: "Conto",
      commodity: "Fornitura",
      commodityAll: "Luce e gas",
      nameOf: "Nome per",
      customCard: "card tua",
      cards: "Card tue (YAML)",
      cardsHelp:
        "Un nome per ogni card, e sotto la card come in \"Mostra editor di codice\". Con card: e commodity: electricity (o gas) compare solo in quella fornitura. Poi mettila al suo posto in \"Ordine dei blocchi\".",
      metric: "Grafico",
      metricConsumption: "Consumi",
      metricCost: "Spesa",
      period_selector: "Segue il selettore del periodo della pagina",
      periodHelp:
        "Solo nelle schede della dashboard Octopus Bollette, che hanno il selettore in fondo. Altrimenti il grafico mostra gli ultimi 12 mesi.",
    },
    hideOptions: {
      bill: "Ultima bolletta e PDF",
      comparison: "Confronto con l'anno prima",
      details: "Mese per mese e elenco bollette",
      charts: "Tutti i grafici",
      consumption_chart: "Solo grafico dei consumi",
      cost_chart: "Solo grafico della spesa",
      period_selector: "Selettore del periodo",
      electricity: "Fornitura luce",
      gas: "Fornitura gas",
    },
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
    thisYear: "Last 12 months",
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
    chooseAccount: "Choose the account to show in the section options.",
    chooseAccountCard: "Choose the account in the card options.",
    cardNames: {
      bill: "Octopus Bollette: latest bill",
      comparison: "Octopus Bollette: comparison with last year",
      details: "Octopus Bollette: month by month and bills",
      chart: "Octopus Bollette: chart",
    },
    cardDescriptions: {
      bill: "Amount, consumption and PDF of the latest electricity or gas bill.",
      comparison: "Consumption, cost and prices compared with the same period of last year.",
      details: "Month by month details and the list of all bills.",
      chart: "Monthly consumption or cost, compared with the previous year.",
    },
    editor: {
      title: "Dashboard title",
      overview: "Summary view",
      overviewAuto: "Automatic (only with several accounts)",
      overviewYes: "Always",
      overviewNo: "Never",
      accounts: "Accounts to show (empty = all)",
      hide: "Blocks to hide",
      order: "Order of the blocks",
      orderHelp:
        "Pick the blocks in the order you want and drag them to move. The ones not picked follow at the end.",
      account: "Account",
      commodity: "Supply",
      commodityAll: "Electricity and gas",
      nameOf: "Name for",
      customCard: "your card",
      cards: "Your cards (YAML)",
      cardsHelp:
        "A name for each card, with the card below it as in \"Show code editor\". With card: and commodity: electricity (or gas) it shows only in that supply. Then place it in \"Order of the blocks\".",
      metric: "Chart",
      metricConsumption: "Consumption",
      metricCost: "Cost",
      period_selector: "Follows the page's period selector",
      periodHelp:
        "Only in the views of the Octopus Bollette dashboard, which have the selector at the bottom. Otherwise the chart shows the last 12 months.",
    },
    hideOptions: {
      bill: "Latest bill and PDF",
      comparison: "Comparison with last year",
      details: "Month by month and list of bills",
      charts: "All charts",
      consumption_chart: "Consumption chart only",
      cost_chart: "Cost chart only",
      period_selector: "Period selector",
      electricity: "Electricity supply",
      gas: "Gas supply",
    },
  },
};

const list = (items) => "[" + items.map((x) => `'${x}'`).join(",") + "]";

// Jinja macro that formats a number with the language's decimal separator.
const macroN = (L) =>
  `{%- macro n(x, d=2) -%}{{ ('%.' ~ d ~ 'f') | format(x) | replace('.', '${L.dec}') }}{%- endmacro -%}`;

// --- Markdown templates (rendered live by Home Assistant) -------------------

// PDF links in the templates point here; the card signs the real path only
// when the link is used (see signPdfLink), so no working link sits in a state.
const PDF_HASH = "#octopus-bollette-pdf/";

function billTemplate(L, billId) {
  return `{%- set e = '${billId}' -%}
{%- set a = states[e].attributes if states[e] is defined else {} -%}
{%- set nomi = ${list(L.monthsLong)} -%}
{%- if a.get('numero') -%}
{%- set d = as_datetime(a.dal) -%}
<ha-icon icon="mdi:receipt-text-outline"></ha-icon> ${L.lastBill} · {{ nomi[d.month-1] }} {{ d.year }}
# {{ ('%.2f' | format(states(e) | float(0))) | replace('.', '${L.dec}') }} €
{{ (a.consumo | round(0) | int) ~ ' ' ~ a.unita if a.consumo is not none else '' }} · ${L.issued} {{ as_timestamp(a.emessa) | timestamp_custom('%d/%m/%Y') }} · ${L.number} {{ a.numero }}

{%- if a.id %}

<a href="${PDF_HASH}{{ config_entry_id(e) }}/{{ a.id }}"><ha-icon icon="mdi:file-pdf-box"></ha-icon> ${L.openPdf}</a>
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
| {{ x.numero }} | {{ as_timestamp(x.dal) | timestamp_custom('%m/%Y') if x.dal else '—' }} | {{ (n(x.consumo, 0) ~ ' ' ~ x.unita) if x.consumo is not none else '—' }} | {{ n(x.importo) }} € | {% if x.id %}<a href="${PDF_HASH}{{ config_entry_id('${billId}') }}/{{ x.id }}"><ha-icon icon="mdi:file-pdf-box"></ha-icon></a>{% endif %} |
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

/**
 * Blocks that `hide` can switch off (config option, a list or a single name):
 *   bill, comparison, details, charts, consumption_chart, cost_chart,
 *   period_selector, electricity, gas
 */
function hiddenSet(config) {
  const raw = (config || {}).hide;
  const list = Array.isArray(raw) ? raw : raw ? [raw] : [];
  return new Set(list.map((h) => String(h).trim().toLowerCase()));
}

function groupByAccount(supplies, config) {
  const hide = hiddenSet(config);
  const wanted = Array.isArray(config.accounts)
    ? config.accounts.map((a) => String(a).toUpperCase())
    : null;
  const accounts = {};
  for (const s of supplies) {
    if (wanted && !wanted.includes(s.account.toUpperCase())) continue;
    if (hide.has(s.commodity)) continue;
    (accounts[s.account] ||= []).push(s);
  }
  for (const group of Object.values(accounts))
    group.sort((a, b) => (a.commodity === "gas") - (b.commodity === "gas"));
  return Object.entries(accounts).sort(([a], [b]) => a.localeCompare(b));
}

// --- Cards ------------------------------------------------------------------

const icons = { electricity: "mdi:flash", gas: "mdi:fire" };

const DEFAULT_ORDER = [
  "bill",
  "comparison",
  "details",
  "consumption_chart",
  "cost_chart",
];

// Names that already mean something in `order` or `hide`.
const RESERVED = new Set([
  ...DEFAULT_ORDER,
  "charts",
  "period_selector",
  "electricity",
  "gas",
]);

/**
 * The user's own cards (`cards` option), by name, to place among the blocks
 * with `order` and to switch off with `hide`. Each entry is either a card or
 * `{ card, commodity }` to show it only with electricity or gas:
 *
 *   cards:
 *     solar_savings:
 *       commodity: electricity
 *       card: { type: statistics-graph, ... }
 *   order: [bill, solar_savings, comparison]
 *
 * Without `commodity` (the argument) every card is returned, whatever supply
 * it is meant for. Entries without a card `type` or with a reserved name are
 * ignored.
 */
function customCards(config, commodity) {
  const raw = (config || {}).cards;
  const out = {};
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) return out;
  for (const [name, entry] of Object.entries(raw)) {
    const key = String(name).trim().toLowerCase();
    if (!key || RESERVED.has(key) || !entry || typeof entry !== "object") continue;
    const wrapped = entry.card && typeof entry.card === "object";
    const card = wrapped ? entry.card : entry;
    if (!card.type) continue;
    const only = wrapped && entry.commodity
      ? String(entry.commodity).trim().toLowerCase()
      : "all";
    if (commodity && only !== "all" && only !== commodity) continue;
    out[key] = card;
  }
  return out;
}

// `order` lists blocks in the wanted order ("charts" = both charts); the ones
// not listed follow in the default order, then the user's own cards (`extra`).
// Unknown names are ignored.
function blockOrder(order, extra = []) {
  const known = [...DEFAULT_ORDER, ...extra];
  const wanted = (Array.isArray(order) ? order : order ? [order] : [])
    .map((o) => String(o).trim().toLowerCase())
    .flatMap((o) => (o === "charts" ? ["consumption_chart", "cost_chart"] : [o]))
    .filter((o) => known.includes(o));
  return [...new Set([...wanted, ...known])];
}

function supplySections(
  L,
  s,
  hide = new Set(),
  fixedYear = false,
  order,
  custom = {},
  allCustom = Object.keys(custom),
) {
  const name = L[s.commodity];
  // Every block is one of our cards: after "Take control" they stay small,
  // editable with the visual editor and up to date with the integration.
  const card = (kind, extra = {}) => ({
    type: `custom:${CARD_TAGS[kind]}`,
    account: s.account,
    commodity: s.commodity,
    ...extra,
  });
  const graph = (metric) =>
    card("chart", { metric, ...(fixedYear ? {} : { period_selector: true }) });
  const blocks = {
    bill: () => card("bill"),
    comparison: () => card("comparison"),
    details: () => card("details"),
    consumption_chart: () => graph("consumption"),
    cost_chart: () => graph("cost"),
  };
  const extra = Object.keys(custom);
  // A copy each time: Home Assistant must not share one object between views.
  for (const key of extra) blocks[key] = () => structuredClone(custom[key]);
  const shown = (key) =>
    !hide.has(key) &&
    !(DEFAULT_ORDER.slice(3).includes(key) && hide.has("charts"));
  const heading = { type: "heading", heading: name, icon: icons[s.commodity] };

  // Custom order: one flat block per supply, in the order asked for. Whether
  // the order is custom depends on all the user's cards, not only on the ones
  // of this supply, so that electricity and gas get the same layout.
  if (
    order !== undefined &&
    blockOrder(order, allCustom).join() !== [...DEFAULT_ORDER, ...allCustom].join()
  ) {
    const cards = blockOrder(order, extra)
      .filter(shown)
      .map((key) => blocks[key]());
    return cards.length ? [{ type: "grid", cards: [heading, ...cards] }] : [];
  }

  const textCards = DEFAULT_ORDER.slice(0, 3)
    .filter(shown)
    .map((key) => blocks[key]());
  const charts = DEFAULT_ORDER.slice(3)
    .filter(shown)
    .map((key) => blocks[key]());

  const sections = [];
  if (textCards.length)
    sections.push({ type: "grid", cards: [heading, ...textCards] });
  if (charts.length)
    sections.push({
      type: "grid",
      cards: [
        textCards.length
          ? {
              type: "heading",
              heading: `${name}: ${L.trend}`,
              icon: "mdi:chart-bar",
              heading_style: "subtitle",
            }
          : heading,
        ...charts,
      ],
    });
  // The user's own cards, not placed with `order`, close the supply.
  const extraCards = extra.filter(shown).map((key) => blocks[key]());
  if (extraCards.length) {
    if (sections.length) sections[sections.length - 1].cards.push(...extraCards);
    else sections.push({ type: "grid", cards: [heading, ...extraCards] });
  }
  return sections;
}

// With `fixedYear` the chart shows the last 12 months and ignores the period
// selector (a section has no footer to host one).
function chart(L, title, unit, [stat], fixedYear = false) {
  return {
    type: "statistics-graph",
    title,
    chart_type: "bar",
    period: "month",
    stat_types: ["change"],
    ...(fixedYear
      ? { days_to_show: 365 }
      : { energy_date_selection: true, collection_key: COLLECTION_KEY }),
    unit,
    entities: [
      { entity: stat, name: fixedYear ? L.thisYear : L.selected },
      { entity: `${stat}_previous_year`, name: L.previousYear },
    ],
  };
}

function accountView(L, account, supplies, config) {
  const friendly = (config.names || {})[account];
  const hide = hiddenSet(config);
  const sections = supplies.flatMap((s) =>
    supplySections(
      L,
      s,
      hide,
      false,
      config.order,
      customCards(config, s.commodity),
      Object.keys(customCards(config)),
    ),
  );
  const hasCharts = sections.some((sec) =>
    sec.cards.some((c) => c.type === `custom:${CARD_TAGS.chart}`),
  );
  const view = {
    title: friendly || account,
    path: `bollette-${account.toLowerCase()}`,
    type: "sections",
    max_columns: 2,
    icon: "mdi:receipt-text",
    sections,
  };
  // The period picker only drives the charts: without them it is useless.
  if (hasCharts && !hide.has("period_selector"))
    view.footer = {
      card: {
        type: "energy-date-selection",
        collection_key: COLLECTION_KEY,
        disable_compare: true,
        opening_direction: "right",
        vertical_opening_direction: "up",
      },
    };
  return view;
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

/**
 * Section strategy: one supply block to drop into a "sections" view.
 *
 *   sections:
 *     - strategy:
 *         type: custom:octopus-bollette
 *         account: A-1B2C3D4E    # optional with a single account
 *         commodity: electricity # electricity | gas; default: both
 *         hide: [details]        # same values as the other strategies
 *
 * A section has no footer, so charts show the last 12 months.
 */
class OctopusBolletteSectionStrategy extends HTMLElement {
  static async generate(config, hass) {
    const cfg = config || {};
    const L = STRINGS[(hass.language || "en").startsWith("it") ? "it" : "en"];
    const hide = hiddenSet(cfg);
    const accounts = groupByAccount(discoverSupplies(hass), cfg);
    const wanted = cfg.account && String(cfg.account).toUpperCase();
    const found = wanted
      ? accounts.find(([a]) => a.toUpperCase() === wanted)
      : accounts.length === 1
        ? accounts[0]
        : undefined;
    const note = (content) => ({
      type: "grid",
      cards: [{ type: "markdown", content }],
    });
    if (!found) return note(accounts.length ? L.chooseAccount : L.noAccounts);

    const supplies = found[1].filter(
      (s) => !cfg.commodity || cfg.commodity === "all" || s.commodity === cfg.commodity,
    );
    const cards = supplies
      .flatMap((s) =>
        supplySections(
          L,
          s,
          hide,
          true,
          cfg.order,
          customCards(cfg, s.commodity),
          Object.keys(customCards(cfg)),
        ),
      )
      .flatMap((section) => section.cards);
    return cards.length ? { type: "grid", cards } : note(L.noData);
  }

  static async getConfigElement() {
    return document.createElement("octopus-bollette-section-editor");
  }

  // Used by Home Assistant for the preview in the section picker.
  static async getStubConfig(hass) {
    const [first] = groupByAccount(discoverSupplies(hass), {});
    return {
      type: "custom:octopus-bollette",
      ...(first ? { account: first[0] } : {}),
    };
  }
}

// --- Cards of their own ---------------------------------------------------------
// Each block is also a card ("custom:octopus-bollette-bill" and so on), listed
// in "Add card" with a visual editor. A card builds the same Home Assistant
// card the strategy used to emit (markdown or statistics-graph) and shows it.
//
//   type: custom:octopus-bollette-chart
//   account: A-1B2C3D4E      # optional with a single account
//   commodity: electricity   # electricity | gas (default: electricity)
//   metric: cost             # chart only: consumption | cost
//   period_selector: true    # chart only: follow the view's period picker

const CARD_TAGS = {
  bill: "octopus-bollette-bill",
  comparison: "octopus-bollette-comparison",
  details: "octopus-bollette-details",
  chart: "octopus-bollette-chart",
};

const strings = (hass) =>
  STRINGS[((hass && hass.language) || "en").startsWith("it") ? "it" : "en"];

/** The supply a card config points to, or the reason why there is none. */
function cardSupply(supplies, config) {
  const accounts = groupByAccount(supplies, {});
  const wanted = config.account && String(config.account).toUpperCase();
  const found = wanted
    ? accounts.find(([a]) => a.toUpperCase() === wanted)
    : accounts.length === 1
      ? accounts[0]
      : undefined;
  if (!found) return { problem: accounts.length ? "chooseAccountCard" : "noAccounts" };
  const commodity = config.commodity || "electricity";
  const supply = found[1].find((s) => s.commodity === commodity);
  return supply ? { supply } : { problem: "noData" };
}

/** The Home Assistant card that shows `kind` for a supply. */
function innerCard(L, kind, s, config) {
  const markdown = (content) => ({ type: "markdown", content });
  if (kind === "bill") return markdown(billTemplate(L, s.billId));
  if (kind === "comparison")
    return markdown(comparisonTemplate(L, s.costId, s.unit));
  if (kind === "details")
    return markdown(detailsTemplate(L, s.costId, s.billId, s.unit));
  const fixedYear = !config.period_selector;
  return config.metric === "cost"
    ? chart(L, L.costChart, "€", [s.costStat], fixedYear)
    : chart(
        L,
        `${L.consumptionChart} (${s.unit})`,
        s.unit,
        [s.consumptionStat],
        fixedYear,
      );
}

// PDF links: the path is signed as soon as the link is touched or pressed,
// so that the click itself opens the signed address as a normal link. The
// companion apps then show it in their viewer, with a close button, and no
// browser blocks it as a popup.
const SIGNED_FOR = 20000; // ms; the signature itself lasts 30 s

const pdfLink = (ev) =>
  ev
    .composedPath()
    .find(
      (el) =>
        el.tagName === "A" &&
        (el.dataset?.octopusPdf || (el.getAttribute("href") || "").startsWith(PDF_HASH)),
    );

async function signPdfLink(hass, link) {
  const ref = link.dataset.octopusPdf || link.getAttribute("href");
  link.dataset.octopusPdf = ref;
  const [entryId, billId] = ref.slice(PDF_HASH.length).split("/");
  const { path } = await hass.callWS({
    type: "auth/sign_path",
    path: `/api/${DOMAIN}/pdf/${entryId}/${billId}`,
    expires: 30,
  });
  link.href = hass.hassUrl ? hass.hassUrl(path) : path;
  link.target = "_blank";
  link.rel = "noopener";
  link._octopusSignedAt = Date.now();
  return link.href;
}

/** Start signing the path of a PDF link when it is touched or pressed. */
function onPdfPointerDown(ev, hass) {
  const link = pdfLink(ev);
  if (link && hass) signPdfLink(hass, link).catch(() => {});
}

/** Let a freshly signed link open by itself; otherwise sign it and open it. */
function onPdfClick(ev, hass) {
  const link = pdfLink(ev);
  if (!link || !hass) return;
  if (link._octopusSignedAt && Date.now() - link._octopusSignedAt < SIGNED_FOR) return;
  ev.preventDefault();
  ev.stopPropagation();
  // Not signed in time: open the tab now, while the click still counts as a
  // user gesture, and send it to the PDF once the path is signed.
  const tab = window.open("", "_blank");
  signPdfLink(hass, link)
    .then((url) => {
      if (tab) {
        tab.opener = null;
        tab.location.href = url;
      } else {
        window.location.href = url;
      }
    })
    .catch((err) => {
      if (tab) tab.close();
      console.error("Octopus Bollette: the PDF could not be opened", err);
    });
}

function makeCard(kind) {
  return class extends HTMLElement {
    constructor() {
      super();
      this.addEventListener("pointerdown", (ev) => onPdfPointerDown(ev, this._hass), true);
      this.addEventListener("click", (ev) => onPdfClick(ev, this._hass), true);
    }

    setConfig(config) {
      if (!config || typeof config !== "object") throw new Error("Invalid configuration");
      this._config = config;
      this._update();
    }

    set hass(hass) {
      this._hass = hass;
      this._update();
    }

    _supplies() {
      // `hass` changes at every state change: discover again only when the
      // entity registry or the language does.
      const key = this._hass.entities;
      if (key !== this._suppliesKey) {
        this._suppliesKey = key;
        this._cachedSupplies = discoverSupplies(this._hass);
      }
      return this._cachedSupplies;
    }

    async _update() {
      if (!this._config || !this._hass) return;
      const L = strings(this._hass);
      const { supply, problem } = cardSupply(this._supplies(), this._config);
      const key = JSON.stringify([
        this._hass.language,
        this._config,
        supply && [supply.billId, supply.costId, supply.unit, supply.costStat],
        problem,
      ]);
      if (key !== this._key) {
        this._key = key;
        const config = supply
          ? innerCard(L, kind, supply, this._config)
          : { type: "markdown", content: L[problem] };
        const helpers = await window.loadCardHelpers();
        if (key !== this._key) return; // a newer config arrived meanwhile
        const card = helpers.createCardElement(config);
        if (this._card) this._card.replaceWith(card);
        else this.appendChild(card);
        this._card = card;
      }
      if (this._card) this._card.hass = this._hass;
    }

    getCardSize() {
      return (this._card && this._card.getCardSize && this._card.getCardSize()) || 3;
    }

    getGridOptions() {
      return kind === "chart"
        ? { columns: 12, min_columns: 6, rows: "auto" }
        : { columns: 12, min_columns: 4, rows: "auto" };
    }

    static getConfigElement() {
      return document.createElement(`${CARD_TAGS[kind]}-editor`);
    }

    static getStubConfig(hass) {
      const [first] = groupByAccount(discoverSupplies(hass), {});
      return {
        ...(first ? { account: first[0], commodity: first[1][0].commodity } : {}),
        ...(kind === "chart" ? { metric: "cost" } : {}),
      };
    }
  };
}

function cardEditorSchema(kind, L, accounts) {
  const select = (name, options) => ({
    name,
    selector: { select: { options, mode: "dropdown" } },
  });
  return [
    select(
      "account",
      accounts.map((a) => ({ value: a, label: a })),
    ),
    select("commodity", [
      { value: "electricity", label: L.electricity },
      { value: "gas", label: L.gas },
    ]),
    ...(kind === "chart"
      ? [
          select("metric", [
            { value: "consumption", label: L.editor.metricConsumption },
            { value: "cost", label: L.editor.metricCost },
          ]),
          { name: "period_selector", selector: { boolean: {} } },
        ]
      : []),
  ];
}

function makeCardEditor(kind) {
  return class extends HTMLElement {
    setConfig(config) {
      this._config = config || {};
      this._render();
    }

    set hass(hass) {
      this._hass = hass;
      this._render();
    }

    _render() {
      if (!this._hass || !this._config) return;
      const L = strings(this._hass);
      const accounts = groupByAccount(discoverSupplies(this._hass), {}).map(
        ([a]) => a,
      );
      if (!this._form) {
        this._form = document.createElement("ha-form");
        this._form.addEventListener("value-changed", (ev) => {
          ev.stopPropagation();
          const out = { ...this._config, ...ev.detail.value };
          for (const [k, v] of Object.entries(out)) if (isEmpty(v)) delete out[k];
          if (out.period_selector === false) delete out.period_selector;
          this._config = out;
          this.dispatchEvent(
            new CustomEvent("config-changed", {
              detail: { config: out },
              bubbles: true,
              composed: true,
            }),
          );
        });
        this.appendChild(this._form);
      }
      const key = `${this._hass.language}|${accounts.join(",")}`;
      if (key !== this._schemaKey) {
        this._schemaKey = key;
        this._form.schema = cardEditorSchema(kind, L, accounts);
        this._form.computeLabel = (field) => L.editor[field.name];
        this._form.computeHelper = (field) =>
          field.name === "period_selector" ? L.editor.periodHelp : undefined;
      }
      this._form.hass = this._hass;
      this._form.data = {
        account:
          this._config.account || (accounts.length === 1 ? accounts[0] : undefined),
        commodity: this._config.commodity || "electricity",
        ...(kind === "chart"
          ? {
              metric: this._config.metric || "consumption",
              period_selector: Boolean(this._config.period_selector),
            }
          : {}),
      };
    }
  };
}

// --- Visual editors -----------------------------------------------------------
// Home Assistant asks a strategy for `getConfigElement()` and then drives the
// returned element with setConfig(), `hass` and "config-changed" events.
// The pure helpers below build the form and map it to/from the strategy config.

const HIDE_VALUES = {
  dashboard: [
    "bill", "comparison", "details", "charts", "consumption_chart",
    "cost_chart", "period_selector", "electricity", "gas",
  ],
  section: [
    "bill", "comparison", "details", "charts", "consumption_chart",
    "cost_chart",
  ],
};

const isEmpty = (v) =>
  v === undefined ||
  v === null ||
  v === "" ||
  (Array.isArray(v) && v.length === 0) ||
  (typeof v === "object" && !Array.isArray(v) && Object.keys(v).length === 0);

function editorSchema(kind, L, accounts, extra = []) {
  const select = (name, options, multiple = false, reorder = false) => ({
    name,
    selector: {
      select: {
        options,
        multiple,
        reorder,
        mode: multiple ? "list" : "dropdown",
      },
    },
  });
  const accountOptions = accounts.map((a) => ({ value: a, label: a }));
  const mine = extra.map((v) => ({
    value: v,
    label: `${v} (${L.editor.customCard})`,
  }));
  const order = select(
    "order",
    [
      ...DEFAULT_ORDER.map((v) => ({ value: v, label: L.hideOptions[v] })),
      ...mine,
    ],
    true,
    true,
  );
  const hide = select(
    "hide",
    [
      ...HIDE_VALUES[kind].map((v) => ({ value: v, label: L.hideOptions[v] })),
      ...mine,
    ],
    true,
  );
  const cards = { name: "cards", selector: { object: {} } };

  if (kind === "section")
    return [
      select("account", accountOptions),
      select("commodity", [
        { value: "all", label: L.editor.commodityAll },
        { value: "electricity", label: L.electricity },
        { value: "gas", label: L.gas },
      ]),
      hide,
      order,
      cards,
    ];

  return [
    { name: "title", selector: { text: {} } },
    select("overview", [
      { value: "auto", label: L.editor.overviewAuto },
      { value: "yes", label: L.editor.overviewYes },
      { value: "no", label: L.editor.overviewNo },
    ]),
    select("accounts", accountOptions, true),
    hide,
    order,
    cards,
    ...accounts.map((a) => ({ name: `name_${a}`, selector: { text: {} } })),
  ];
}

function editorData(kind, config, accounts) {
  const c = config || {};
  if (kind === "section")
    return {
      account: c.account || (accounts.length === 1 ? accounts[0] : undefined),
      commodity: c.commodity || "all",
      hide: c.hide ? [].concat(c.hide) : [],
      order: c.order ? [].concat(c.order) : [],
      cards: c.cards,
    };
  const data = {
    title: c.title,
    overview: c.overview === undefined ? "auto" : c.overview ? "yes" : "no",
    accounts: c.accounts || [],
    hide: c.hide ? [].concat(c.hide) : [],
    order: c.order ? [].concat(c.order) : [],
    cards: c.cards,
  };
  for (const a of accounts) data[`name_${a}`] = (c.names || {})[a];
  return data;
}

function editorConfig(kind, base, data) {
  const out = { ...base };
  const set = (key, value) => {
    if (isEmpty(value)) delete out[key];
    else out[key] = value;
  };
  set("cards", data.cards);
  // Names of the user's cards that are gone leave `order` and `hide` too.
  const known = new Set([
    ...HIDE_VALUES.dashboard,
    ...Object.keys(customCards(out)),
  ]);
  const keep = (list) =>
    list &&
    [].concat(list).filter((v) => known.has(String(v).trim().toLowerCase()));
  set("hide", keep(data.hide));
  set("order", keep(data.order));
  if (kind === "section") {
    set("account", data.account);
    set("commodity", data.commodity === "all" ? undefined : data.commodity);
    return out;
  }
  set("title", data.title);
  set("accounts", data.accounts);
  if (data.overview === "yes") out.overview = true;
  else if (data.overview === "no") out.overview = false;
  else delete out.overview;
  const names = {};
  for (const [key, value] of Object.entries(data))
    if (key.startsWith("name_") && !isEmpty(value)) names[key.slice(5)] = value;
  set("names", Object.keys(names).length ? names : undefined);
  return out;
}

function makeEditor(kind) {
  return class extends HTMLElement {
    setConfig(config) {
      this._config = config || {};
      this._render();
    }

    set hass(hass) {
      this._hass = hass;
      this._render();
    }

    get hass() {
      return this._hass;
    }

    _render() {
      if (!this._hass || !this._config) return;
      const L = STRINGS[(this._hass.language || "en").startsWith("it") ? "it" : "en"];
      const accounts = groupByAccount(discoverSupplies(this._hass), {}).map(
        ([a]) => a,
      );
      if (!this._form) {
        this._form = document.createElement("ha-form");
        this._form.addEventListener("value-changed", (ev) => {
          ev.stopPropagation();
          this._config = editorConfig(kind, this._config, ev.detail.value);
          this.dispatchEvent(
            new CustomEvent("config-changed", {
              detail: { config: this._config },
              bubbles: true,
              composed: true,
            }),
          );
        });
        this.appendChild(this._form);
      }
      // Rebuild the schema only when it can change: `hass` updates all the time.
      // The user's own cards are written in YAML: the form only places them.
      const extra = Object.keys(customCards(this._config));
      const key = `${this._hass.language}|${accounts.join(",")}|${extra.join(",")}`;
      if (key !== this._schemaKey) {
        this._schemaKey = key;
        this._form.schema = editorSchema(kind, L, accounts, extra);
        this._form.computeHelper = (field) =>
          field.name === "order"
            ? L.editor.orderHelp
            : field.name === "cards"
              ? L.editor.cardsHelp
              : undefined;
        this._form.computeLabel = (field) =>
          field.name.startsWith("name_")
            ? `${L.editor.nameOf} ${field.name.slice(5)}`
            : L.editor[field.name];
      }
      this._form.hass = this._hass;
      this._form.data = editorData(kind, this._config, accounts);
    }
  };
}

const OctopusBolletteDashboardEditor = makeEditor("dashboard");
const OctopusBolletteSectionEditor = makeEditor("section");

OctopusBolletteDashboardStrategy.getConfigElement = async () =>
  document.createElement("octopus-bollette-dashboard-editor");

// Listing in the pickers of Home Assistant ("Add dashboard", "Create section
// > Automatic section"). There is no picker for view strategies.
if (typeof window !== "undefined") {
  const lang = (document.documentElement.lang || navigator.language || "en")
    .toLowerCase()
    .startsWith("it")
    ? "it"
    : "en";
  const info = {
    it: {
      name: "Octopus Bollette",
      dashboard:
        "Bollette, confronto con l'anno prima e grafici di tutti i tuoi conti Octopus Energy Italia.",
      section: "Luce e/o gas di un conto Octopus Energy Italia, in un blocco.",
    },
    en: {
      name: "Octopus Bollette",
      dashboard:
        "Bills, year-on-year comparison and charts for all your Octopus Energy Italia accounts.",
      section: "Electricity and/or gas of one Octopus Energy Italia account, as a block.",
    },
  }[lang];
  window.customCards = window.customCards || [];
  const cardText = STRINGS[lang];
  for (const [kind, tag] of Object.entries(CARD_TAGS))
    if (!window.customCards.some((c) => c.type === tag))
      window.customCards.push({
        type: tag,
        name: cardText.cardNames[kind],
        description: cardText.cardDescriptions[kind],
        preview: true,
      });
  window.customStrategies = window.customStrategies || [];
  for (const strategyType of ["dashboard", "section"]) {
    if (
      !window.customStrategies.some(
        (c) => c.type === "octopus-bollette" && c.strategyType === strategyType,
      )
    )
      window.customStrategies.push({
        type: "octopus-bollette",
        strategyType,
        name: info.name,
        description: info[strategyType],
      });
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
customElements.define(
  "ll-strategy-section-octopus-bollette",
  OctopusBolletteSectionStrategy,
);
customElements.define(
  "octopus-bollette-dashboard-editor",
  OctopusBolletteDashboardEditor,
);
customElements.define(
  "octopus-bollette-section-editor",
  OctopusBolletteSectionEditor,
);
for (const [kind, tag] of Object.entries(CARD_TAGS)) {
  if (!customElements.get(tag)) customElements.define(tag, makeCard(kind));
  if (!customElements.get(`${tag}-editor`))
    customElements.define(`${tag}-editor`, makeCardEditor(kind));
}

export {
  OctopusBolletteDashboardStrategy,
  OctopusBolletteViewStrategy,
  OctopusBolletteSectionStrategy,
  editorSchema,
  editorData,
  editorConfig,
  customCards,
  blockOrder,
  cardSupply,
  innerCard,
  cardEditorSchema,
};
