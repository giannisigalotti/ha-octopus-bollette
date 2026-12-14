# Octopus Energy Italia Bollette

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![Validate](https://github.com/giannisigalotti/ha-octopus-bollette/actions/workflows/validate.yml/badge.svg)](https://github.com/giannisigalotti/ha-octopus-bollette/actions/workflows/validate.yml)
[![Tests](https://github.com/giannisigalotti/ha-octopus-bollette/actions/workflows/tests.yml/badge.svg)](https://github.com/giannisigalotti/ha-octopus-bollette/actions/workflows/tests.yml)

🇮🇹 *[Leggi in italiano](https://github.com/giannisigalotti/ha-octopus-bollette/blob/main/README.it.md)*

Home Assistant integration that reads **every electricity and gas bill** of
your **Octopus Energy Italia** account, since the start of the contract, and
turns them into monthly consumption and cost for the Energy dashboard, charts
and automations.

*Bollette* is Italian for *bills*.

> Unofficial integration, not affiliated with Octopus Energy. It uses the same
> API as the customer area, read-only.

## What it provides

For every supply (one device for electricity and one for gas of each account):

| Sensor | Description |
|---|---|
| Last bill | Amount (charges minus credits); the attributes hold number, dates, period, consumption and the list of the latest bills |
| Last month consumption / cost | kWh or m³ and € of the last billed month, with the energy and fixed parts |
| Average unit price | €/kWh or €/m³ actually paid in the last month, taxes included |
| Unit price without fixed fee | As above, without the monthly fixed fee: the cost that really depends on consumption |
| Unit price without fixed fee this year / same period last year | The same price over the compared months of the two years |
| Fixed fees this year | Sum of the fixed fees since the start of the year |
| Cost / consumption this year | From the start of the year up to the last billed month |
| … same period last year | The same months of the previous year |
| Change vs last year | Difference in %, computed only on the months present in both years |
| Cost / consumption last 12 months | Sum of the last 12 billed months |

Also:

- **Long-term statistics** of monthly consumption and cost, imported for the
  whole history: `octopus_bollette_it:<account>_<electricity|gas>_<consumption|cost>`.
  The statistics with the `_previous_year` suffix hold the same values moved
  forward by 12 months: in a bar chart they put every month next to the same
  month of the previous year.
- **Bill PDF**: the bill and details cards open the PDF of every bill. The
  link is signed by Home Assistant only when you click it and works for a few
  seconds: the sensor attributes hold the bill `id`, never a working link.
- **`octopus_bollette_it.get_bill_pdf` action**: returns a temporary link to
  the PDF of a bill.
- **Re-billing handled**: when Octopus recalculates a month, only the latest
  charge is kept, so consumption is never counted twice.
- Gas: Octopus bills in Smc (standard cubic metres); Home Assistant has no such
  unit, so the values are reported as m³.

## Installation

The quickest way, on any version, is this button: it opens the repository in
your Home Assistant and offers to add it.

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=giannisigalotti&repository=ha-octopus-bollette&category=integration)

### Marketplace (Home Assistant 2026.11 and newer)

Since 2026.11 HACS is built into Home Assistant as the **Marketplace**.

1. *Settings → Marketplace*. On the first visit, read and accept the warning.
2. *Add from link*, *GitHub link*
   `https://github.com/giannisigalotti/ha-octopus-bollette`, then *Add*. If
   asked, choose *Integration* as *Type*. Adding a repository needs a GitHub
   connection: the Marketplace asks for it the first time.
3. Open **Octopus Energy Italia Bollette**, select *Install* and restart Home
   Assistant.

If you used HACS before upgrading, the repository has been carried over to the
Marketplace by itself.

### HACS (Home Assistant 2026.10 and older)

1. HACS → ⋮ menu → *Custom repositories* → add
   `https://github.com/giannisigalotti/ha-octopus-bollette`, type *Integration*.
2. Install **Octopus Energy Italia Bollette** and restart Home Assistant.

### Manual

Copy `custom_components/octopus_bollette_it` into the `custom_components`
folder of Home Assistant and restart.

## Configuration

*Settings → Devices & services → Add integration → Octopus Energy Italia
Bollette*, then enter the e-mail and password of the Octopus customer area.
For several accounts (for example home and holiday home with different logins)
add the integration once per login.

Data is refreshed every 6 hours; bills are monthly.

## Energy dashboard

In *Settings → Dashboards → Energy*:

- **Electricity grid → Add grid connection** (*Add consumption* in older
  Home Assistant versions): in *Energy imported from grid* pick the
  statistic *Octopus … luce consumo*; under *Cost tracking* choose *Use an
  entity tracking the total costs* and the statistic *Octopus … luce costo*.
  Don't use the *Home consumption* section: it is meant for a whole-home meter
  and does not track costs.
- **Gas consumption → Add gas source**: *Octopus … gas consumo* and, for
  costs, *Octopus … gas costo*.

The statistic names are in Italian: *luce* is electricity, *consumo*
consumption and *costo* cost.

This gives you monthly and yearly charts and the comparison with the previous
period. The data is monthly: in the daily view a month shows up on its first
day.

## Automatic dashboard

The integration ships a *dashboard strategy* that builds the dashboard for all
configured accounts by itself: nothing to copy and adapt, sensors and
statistics are found automatically.

> **First of all.** The dashboard module is loaded only once the integration
> is configured. After installing it from the Marketplace or HACS: restart Home Assistant, add
> the integration (one entry per Octopus login) and **hard-reload the browser
> page** (Cmd+Shift+R on Mac, Ctrl+F5 on Windows). Without these three steps
> the dashboard does not show up among the choices.

Then, to create the dashboard:

1. *Settings → Dashboards → Add dashboard* and pick **Octopus Bollette** at the
   bottom of the list, among the community strategies: a form opens with the
   options (title, accounts, blocks to hide…).

   Otherwise, choose *New dashboard from scratch*, open it, *Edit* (pencil) →
   ⋮ menu → *Raw configuration editor* and replace the content with:

```yaml
strategy:
  type: custom:octopus-bollette
```

Every account gets a view with, for electricity and gas, what is described
below in «Example dashboard». With several accounts there is also a *Summary*
view. The options (all optional):

```yaml
strategy:
  type: custom:octopus-bollette
  title: Bills                 # dashboard title
  names:                       # names instead of account numbers
    A-1B2C3D4E: Home
    A-5F6A7B8C: Mountain
  accounts:                    # show only these accounts
    - A-1B2C3D4E
  overview: false              # hides the Summary view
  hide:                        # blocks to leave out (see below)
    - details
  order: [charts, bill]        # order of the blocks (see below)
  cards:                       # your own cards among the blocks (see below)
```

#### Hiding blocks

`hide` takes a list (or a single name) of these values, and works both for the
dashboard and for a single view:

| Value | What it hides |
|---|---|
| `bill` | last bill with the PDF link |
| `comparison` | comparison table with the previous year |
| `details` | month by month details and list of bills |
| `charts` | both charts (or only `consumption_chart` / `cost_chart`) |
| `period_selector` | the period selector at the bottom of the page |
| `electricity`, `gas` | a whole supply |

The period selector disappears by itself when no chart is left.

#### Order of the blocks

`order` sets the order of the blocks. List the ones you want first, in the
order you want; the others follow at the end, in the usual order. The names
are `bill`, `comparison`, `details`, `consumption_chart` and `cost_chart`
(`charts` stands for both charts). For example, charts first:

```yaml
strategy:
  type: custom:octopus-bollette
  order: [charts, bill]
```

With a custom order every supply is a single column with the blocks one below
the other, instead of the two columns of text and charts. In the visual editor
you pick and drag. It works for dashboard, view and section; `hide` still
applies.

#### Your own cards

With `cards` you add your own cards (any Home Assistant card, custom ones too)
inside a supply, among the Octopus blocks. Every card gets a name of your
choice, which you then use in `order` to place it and in `hide` to hide it:

```yaml
strategy:
  type: custom:octopus-bollette
  cards:
    solar_savings:                 # a name of your choice
      commodity: electricity       # optional: electricity (or gas) only
      card:
        type: statistics-graph
        title: Solar savings
        chart_type: bar
        period: month
        stat_types: [change]
        entities: [sensor.solar_savings_month]
    note:                          # without commodity: in every supply
      type: markdown
      content: Meter reading on the first of the month.
  order: [bill, solar_savings, comparison]
```

- An entry is the card itself, or `card:` plus `commodity:` to show it only
  with electricity or only with gas.
- Cards you leave out of `order` go at the end of the supply.
- The names of the Octopus blocks (`bill`, `charts`, `gas`…) can't be used.
- It works for dashboard, view and section.

The cards generated by the strategy can't be edited one by one (that is what
keeps the dashboard up to date by itself): you change them in the strategy
configuration.

- **Dashboard and section:** the visual editor has a **Your cards (YAML)**
  field. Write what goes under `cards:` (without the `cards:` line); the cards
  show up right away among the blocks to order and to hide, and you drag them
  where you want.
- **Single view:** Home Assistant has no form there, so you write it in the
  dashboard's *Raw configuration editor*.
- **No YAML from scratch:** build the card in any section with the visual
  editor, open *Show code editor*, copy it and paste it under the name you
  chose.

#### Visual editor

A whole dashboard needs no YAML: open the dashboard, *Edit dashboard* and a
form shows up with title, Summary view, accounts to show, account names, blocks
to hide, order of the blocks and your own cards. The same form appears when you
create a new dashboard with this strategy.

### As a view of a dashboard you already have

If you want the bills as one view among the others, use the per-view strategy
in the raw configuration editor of the dashboard (Home Assistant has no picker
for views: it is written in YAML). The tab title and icon are set on the view,
not in the strategy:

```yaml
views:
  - title: Bills
    icon: mdi:receipt-text
    strategy:
      type: custom:octopus-bollette
      account: A-1B2C3D4E      # one view per account
```

With a single account `account` can be left out. With several accounts and no
`account` the view shows the summary. `names`, `accounts` and `hide` work too.
For single views the options are written in YAML.

### As a section of your own page

If you want a single block (for example the electricity of one account) inside
a *sections* page you already have, use the section strategy. It can also be
set up from the section's visual editor:

```yaml
type: sections
sections:
  - strategy:
      type: custom:octopus-bollette
      account: A-1B2C3D4E      # optional with a single account
      commodity: electricity   # electricity, gas; without it: both
      hide: [details]          # same values as above, except period_selector
```

A section has no period selector, so the charts always show the last 12
months, compared with the same months of the previous year.

It is also the simplest way to **mix the bills with your own cards**: create a
normal sections dashboard, add one or more *Octopus Bollette* sections
(*Create section → Automatic section*) and put your own sections and cards
around them, wherever you like. The Octopus parts stay automatic, the rest is
yours. To put your own cards *inside* an Octopus block use `cards` (see above).

### Single cards and «Take control»

Every block is also a card of its own, with its visual editor. Find them in
*Add card* by searching **Octopus Bollette**:

| Card | What it shows |
|---|---|
| `custom:octopus-bollette-bill` | latest bill with the PDF link |
| `custom:octopus-bollette-comparison` | comparison with the previous year |
| `custom:octopus-bollette-details` | month by month details and list of bills |
| `custom:octopus-bollette-chart` | consumption or cost chart |

In the editor you pick the account, the supply (electricity or gas) and, for
the chart, consumption or cost. In YAML:

```yaml
type: custom:octopus-bollette-chart
account: A-1B2C3D4E        # optional with a single account
commodity: gas             # electricity (default) or gas
metric: cost               # chart only: consumption or cost
period_selector: true      # chart only: follow the period selector
```

Without `period_selector` the chart shows the last 12 months. With
`period_selector: true` it follows the selector at the bottom of the views of
the Octopus Bollette dashboard.

**To edit the dashboard piece by piece:** open it, pencil → ⋮ menu → *Take
control*. From then on every block is a normal card: move it, remove it,
duplicate it, change account or supply in the editor and add any other card.
The Octopus cards keep reading their data by themselves and get the
improvements of new versions; only blocks added in future versions don't show
up by themselves (add them from *Add card*).

The language follows Home Assistant's (Italian or English). If the dashboard is
empty or shows an error after an update, hard-reload the page.

## Example dashboard

If you prefer a dashboard to customise by hand,
[`docs/dashboard-esempio.yaml`](docs/dashboard-esempio.yaml) is a ready made
dashboard that uses only standard Home Assistant cards (its texts are in
Italian). For electricity and gas it shows:

- **the last bill**: amount, month and consumption;
- **the comparison with the previous year** over the same months: consumption,
  cost, fixed fee, average price and **price without fixed fee**. The latter is
  useful when consumption changes a lot, for example after installing solar
  panels: with fewer kWh the fixed fee weighs more on the average price;
- **month by month details** and **the list of bills**, in sections that open
  with a click;
- **bar charts** with every month next to the same month of the previous year.
  They follow a period selector like the Energy dashboard's, but separate, so
  they don't affect it.

To use it, replace the sample account number with yours: the instructions are
at the top of the file. Standard cards can't open the PDF of a bill: use the
integration's cards for that (see below).

## PDF of a bill

The `custom:octopus-bollette-bill` card (last bill) and the
`custom:octopus-bollette-details` card (list of bills) open the PDF:

```yaml
type: custom:octopus-bollette-bill
account: A-1B2C3D4E
commodity: electricity
```

The link is signed by Home Assistant at the moment you click it and expires
after a few seconds, so no working link ends up in the entity state. From an
automation or a script you can use the action:

```yaml
action: octopus_bollette_it.get_bill_pdf
data:
  config_entry_id: 0123456789abcdef
  bill: KE-26-1B2C3D4E-011
response_variable: pdf
```

`pdf.url` is a temporary link, valid for a short time.

## Diagnostics

The diagnostics (*⋮ menu → Download diagnostics*) contain neither e-mail nor
password.

## What's new

What changed in each version (in Italian): [CHANGELOG](CHANGELOG.md).

## License

MIT
