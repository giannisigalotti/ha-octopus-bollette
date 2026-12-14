# Octopus Energy Italia Bollette

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![Validate](https://github.com/giannisigalotti/ha-octopus-bollette/actions/workflows/validate.yml/badge.svg)](https://github.com/giannisigalotti/ha-octopus-bollette/actions/workflows/validate.yml)
[![Tests](https://github.com/giannisigalotti/ha-octopus-bollette/actions/workflows/tests.yml/badge.svg)](https://github.com/giannisigalotti/ha-octopus-bollette/actions/workflows/tests.yml)

🇬🇧 *[Read in English](https://github.com/giannisigalotti/ha-octopus-bollette/blob/main/README.md)*

Integrazione per Home Assistant che legge **tutte le bollette** di luce e gas dal
tuo account **Octopus Energy Italia**, dall'inizio del contratto, e ne ricava
consumi e costi mensili da usare nella dashboard Energia, nei grafici e nelle
automazioni.

> Integrazione non ufficiale, non affiliata a Octopus Energy. Usa la stessa API
> dell'area clienti, in sola lettura.

## Cosa fornisce

Per ogni fornitura (un dispositivo per la luce e uno per il gas di ogni account):

| Sensore | Descrizione |
|---|---|
| Ultima bolletta | Importo (addebiti meno accrediti); negli attributi numero, date, periodo, consumo e l'elenco delle ultime bollette |
| Consumo / Costo ultimo mese | kWh o m³ e € dell'ultimo mese fatturato, con quota energia e quota fissa |
| Prezzo medio unitario | €/kWh o €/m³ realmente pagato nell'ultimo mese, tasse incluse |
| Prezzo unitario senza quota fissa | Come sopra ma tolta la quota fissa mensile: il costo che dipende davvero dai consumi |
| Prezzo senza quota fissa anno in corso / anno precedente | Lo stesso prezzo sui mesi confrontati dei due anni |
| Quota fissa anno in corso | Somma delle quote fisse dall'inizio dell'anno |
| Spesa / Consumo anno in corso | Dall'inizio dell'anno fino all'ultimo mese fatturato |
| … stesso periodo anno precedente | Gli stessi mesi dell'anno prima |
| Variazione su anno precedente | Differenza % calcolata solo sui mesi presenti in entrambi gli anni |
| Spesa / Consumo ultimi 12 mesi | Somma degli ultimi 12 mesi fatturati |

Inoltre:

- **Statistiche a lungo termine** di consumo e costo mensili, importate per tutto
  lo storico: `octopus_bollette_it:<account>_<electricity|gas>_<consumption|cost>`.
  Le statistiche con suffisso `_previous_year` contengono gli stessi valori
  spostati avanti di 12 mesi: in un grafico a barre mettono ogni mese accanto
  allo stesso mese dell'anno prima.
- **PDF delle bollette**: le card della bolletta e del dettaglio aprono il PDF
  di ogni bolletta. Il link viene firmato da Home Assistant solo al momento del
  clic e vale pochi secondi: negli attributi dei sensori c'è l'`id` della
  bolletta, mai un link funzionante.
- **Servizio `octopus_bollette_it.get_bill_pdf`**: restituisce un link temporaneo
  al PDF di una bolletta.
- **Rifatturazioni gestite**: se Octopus ricalcola un mese, viene tenuto solo
  l'ultimo addebito, senza contare due volte i consumi.
- Gas: Octopus fattura in Smc (standard metri cubi); Home Assistant non ha
  questa unità, quindi i valori sono riportati come m³.

## Installazione

Il modo più rapido, con qualsiasi versione, è questo pulsante: apre il
repository nel tuo Home Assistant e propone di aggiungerlo.

[![Apri il repository nel Marketplace del tuo Home Assistant.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=giannisigalotti&repository=ha-octopus-bollette&category=integration)

### Marketplace (Home Assistant 2026.11 e successivi)

Dalla 2026.11 HACS è integrato in Home Assistant con il nome di
**Marketplace**.

1. *Impostazioni → Marketplace*. Alla prima apertura leggi e accetta
   l'avviso.
2. *Aggiungi dal collegamento*, *Collegamento GitHub*
   `https://github.com/giannisigalotti/ha-octopus-bollette`, poi *Aggiungi*. Se
   te lo chiede, come *Tipo* scegli *Integrazione*. Per aggiungere un
   repository serve un collegamento a GitHub: il Marketplace lo chiede la
   prima volta.
3. Apri **Octopus Energy Italia Bollette**, scegli *Installa* e riavvia Home
   Assistant.

Se usavi HACS prima dell'aggiornamento, il repository è già passato da solo
nel Marketplace.

### HACS (Home Assistant 2026.10 e precedenti)

1. HACS → menu ⋮ → *Repository personalizzati* → aggiungi
   `https://github.com/giannisigalotti/ha-octopus-bollette`, categoria *Integrazione*.
2. Installa **Octopus Energy Italia Bollette** e riavvia Home Assistant.

### Manuale

Copia `custom_components/octopus_bollette_it` nella cartella
`custom_components` di Home Assistant e riavvia.

## Configurazione

*Impostazioni → Dispositivi e servizi → Aggiungi integrazione →
Octopus Energy Italia Bollette*, poi inserisci e-mail e password dell'area
clienti Octopus. Per più account (per esempio casa e seconda casa con accessi
diversi) aggiungi l'integrazione una volta per ogni accesso.

I dati vengono aggiornati ogni 6 ore; le bollette sono mensili.

## Dashboard Energia

In *Impostazioni → Dashboard → Energia*:

- **Rete elettrica → Aggiungi connessione alla rete elettrica** (*Aggiungi
  consumo* nelle versioni meno recenti di Home Assistant): in
  *Energia importata dalla rete elettrica* scegli la statistica
  *Octopus … luce consumo*; in *Monitoraggio dei costi* seleziona *Utilizza
  un'entità che tenga traccia dei costi totali* e la statistica
  *Octopus … luce costo*. Non usare la sezione *Consumo domestico*: serve per un
  contatore dell'intera casa e non tiene traccia dei costi.
- **Consumo di gas → Aggiungi fonte di gas**: *Octopus … gas consumo* e, per i
  costi, *Octopus … gas costo*.

Così hai grafici mensili e annuali e il confronto con il periodo precedente. I
dati sono mensili: nella vista giornaliera il mese compare il primo giorno.

## Dashboard automatica

L'integrazione include una *dashboard strategy* che costruisce da sola la
dashboard per tutte le utenze configurate: niente da copiare e da adattare, i
sensori e le statistiche si trovano da soli.

> **Prima di tutto.** Il modulo della dashboard viene caricato solo quando
> l'integrazione è configurata. Dopo l'installazione dal Marketplace o da HACS: riavvia Home
> Assistant, aggiungi l'integrazione (una voce per ogni login Octopus) e
> **ricarica la pagina del browser senza cache** (Cmd+Maiusc+R sul Mac,
> Ctrl+F5 su Windows). Senza queste tre cose la dashboard non compare tra le
> scelte.

Poi, per creare la dashboard:

1. *Impostazioni → Dashboard → Aggiungi dashboard* e scegli **Octopus Bollette**
   in fondo all'elenco, tra le strategy della community: si apre un modulo con
   le opzioni (titolo, conti, blocchi da nascondere…).

   In alternativa, scegli *Nuova dashboard da zero*, aprila, *Modifica*
   (matita) → menu ⋮ → *Editor di configurazione* e sostituisci il contenuto
   con:

```yaml
strategy:
  type: custom:octopus-bollette
```

Ogni utenza ha una scheda con, per luce e gas, ciò che è descritto sotto in
«Dashboard d'esempio». Con più utenze compare anche una scheda *Riepilogo*.
Le opzioni (tutte facoltative):

```yaml
strategy:
  type: custom:octopus-bollette
  title: Bollette              # titolo della dashboard
  names:                       # nomi al posto dei numeri di account
    A-1B2C3D4E: Casa
    A-5F6A7B8C: Montagna
  accounts:                    # mostra solo questi account
    - A-1B2C3D4E
  overview: false              # nasconde la scheda Riepilogo
  hide:                        # blocchi da non mostrare (vedi sotto)
    - details
  order: [charts, bill]        # ordine dei blocchi (vedi sotto)
  cards:                       # card tue in mezzo ai blocchi (vedi sotto)
```

#### Nascondere dei blocchi

`hide` accetta una lista (o un solo nome) tra questi valori, e vale sia per la
dashboard sia per la scheda singola:

| Valore | Cosa nasconde |
|---|---|
| `bill` | ultima bolletta con il link al PDF |
| `comparison` | tabella del confronto con l'anno precedente |
| `details` | dettaglio mese per mese ed elenco delle bollette |
| `charts` | entrambi i grafici (o solo `consumption_chart` / `cost_chart`) |
| `period_selector` | il selettore del periodo in fondo alla pagina |
| `electricity`, `gas` | un'intera fornitura |

Il selettore del periodo sparisce da solo se non resta nessun grafico.

#### Ordine dei blocchi

`order` stabilisce in che ordine compaiono i blocchi. Elenca quelli che vuoi in
testa, nell'ordine voluto; gli altri seguono in fondo, nell'ordine di sempre.
I nomi sono `bill`, `comparison`, `details`, `consumption_chart` e `cost_chart`
(`charts` vale per entrambi i grafici). Per esempio i grafici prima di tutto:

```yaml
strategy:
  type: custom:octopus-bollette
  order: [charts, bill]
```

Con un ordine personalizzato ogni fornitura è una sola colonna con i blocchi
uno sotto l'altro, invece delle due colonne di testo e grafici. Nell'editor
grafico si sceglie e si trascina. Vale per dashboard, scheda e sezione; `hide`
resta valido.

#### Le tue card

Con `cards` aggiungi card tue (qualsiasi card di Home Assistant, anche custom)
dentro una fornitura, in mezzo ai blocchi Octopus. Ogni card ha un nome a tua
scelta, che poi usi in `order` per metterla dove vuoi e in `hide` per
nasconderla:

```yaml
strategy:
  type: custom:octopus-bollette
  cards:
    risparmio_fv:                  # nome a tua scelta
      commodity: electricity       # facoltativo: solo luce (o gas)
      card:
        type: statistics-graph
        title: Risparmio fotovoltaico
        chart_type: bar
        period: month
        stat_types: [change]
        entities: [sensor.risparmio_fotovoltaico_mese]
    nota:                          # senza commodity: in tutte le forniture
      type: markdown
      content: Lettura del contatore il primo del mese.
  order: [bill, risparmio_fv, comparison]
```

- Una voce è direttamente la card, oppure `card:` più `commodity:` per
  mostrarla solo con la luce o solo con il gas.
- Le card che non metti in `order` vanno in fondo alla fornitura.
- I nomi dei blocchi Octopus (`bill`, `charts`, `gas`…) non si possono usare.
- Vale per dashboard, scheda e sezione.

Le card generate dalla strategy non si modificano una per una (è quello che
tiene la dashboard aggiornata da sola): si cambiano nella configurazione della
strategy.

- **Dashboard e sezione:** nel modulo grafico c'è il campo **Card tue (YAML)**.
  Scrivi il contenuto di `cards:` (senza la riga `cards:`); le card compaiono
  subito tra i blocchi da ordinare e da nascondere, e le trascini dove vuoi.
- **Scheda singola:** Home Assistant non ha un modulo, quindi si scrive
  nell'*Editor di configurazione* della dashboard.
- **Senza scrivere il YAML da zero:** crea la card in una sezione qualsiasi con
  l'editor visuale, apri *Mostra editor di codice*, copia e incolla sotto il
  nome che hai scelto.

#### Editor grafico

Per una dashboard intera non serve scrivere il YAML: apri la dashboard,
*Modifica dashboard* e compare un modulo con titolo, scheda Riepilogo, conti da
mostrare, nomi dei conti, blocchi da nascondere, ordine dei blocchi e card tue.
Lo stesso modulo si vede quando crei una nuova dashboard con questa strategy.

### Come scheda di una dashboard che hai già

Se vuoi le bollette come una scheda in mezzo alle altre, usa la strategy per
singola scheda nell'editor di configurazione della dashboard (per le schede
Home Assistant non ha un elenco di scelta: si scrive in YAML). Titolo e icona
della linguetta si impostano sulla scheda, non nella strategy:

```yaml
views:
  - title: Bollette
    icon: mdi:receipt-text
    strategy:
      type: custom:octopus-bollette
      account: A-1B2C3D4E      # una scheda per account
```

Con un solo account `account` si può omettere. Con più account e senza
`account` la scheda mostra il riepilogo. Valgono anche `names`, `accounts` e
`hide`. Per le singole schede le opzioni si scrivono in YAML.

### Come sezione di una pagina tua

Se vuoi un solo blocco (per esempio la luce di un conto) dentro una pagina a
*sezioni* che hai già, usa la strategy per sezione. Si configura anche
dall'editor grafico della sezione:

```yaml
type: sections
sections:
  - strategy:
      type: custom:octopus-bollette
      account: A-1B2C3D4E      # facoltativo con un solo account
      commodity: electricity   # electricity, gas; senza: luce e gas
      hide: [details]          # stessi valori di sopra, tranne period_selector
```

Una sezione non ha il selettore del periodo, quindi i grafici mostrano sempre
gli ultimi 12 mesi, a confronto con gli stessi mesi dell'anno prima.

È anche il modo più semplice per **mescolare le bollette con le tue card**: crea
una dashboard normale a sezioni, aggiungi una o più sezioni *Octopus Bollette*
(*Crea una sezione → Sezione automatica*) e intorno metti le tue sezioni e card,
dove vuoi. Le parti Octopus restano automatiche, il resto lo gestisci tu.
Per inserire card tue *dentro* un blocco Octopus usa `cards` (vedi sopra).

### Card singole e «Prendi il controllo»

Ogni blocco è anche una card a sé, con il suo editor visuale. Le trovi in
*Aggiungi card*, cercando **Octopus Bollette**:

| Card | Cosa mostra |
|---|---|
| `custom:octopus-bollette-bill` | ultima bolletta con il link al PDF |
| `custom:octopus-bollette-comparison` | confronto con l'anno precedente |
| `custom:octopus-bollette-details` | mese per mese ed elenco delle bollette |
| `custom:octopus-bollette-chart` | grafico dei consumi o della spesa |

Nell'editor scegli conto, fornitura (luce o gas) e, per il grafico, consumi o
spesa. In YAML:

```yaml
type: custom:octopus-bollette-chart
account: A-1B2C3D4E        # facoltativo con un solo account
commodity: gas             # electricity (predefinito) o gas
metric: cost               # solo grafico: consumption o cost
period_selector: true      # solo grafico: segue il selettore del periodo
```

Senza `period_selector` il grafico mostra gli ultimi 12 mesi. Con
`period_selector: true` segue il selettore in fondo alle schede della dashboard
Octopus Bollette.

**Per modificare la dashboard pezzo per pezzo:** aprila, matita → menu ⋮ →
*Assumi il controllo*. Da lì ogni blocco è una card normale: la sposti, la
togli, la duplichi, cambi conto o fornitura dall'editor e aggiungi qualsiasi
altra card. Le card Octopus continuano a leggere i dati da sole e a ricevere i
miglioramenti delle nuove versioni; solo i blocchi aggiunti in versioni future
non compaiono da soli (li aggiungi da *Aggiungi card*).

La lingua segue quella di Home Assistant (italiano o inglese). Se la dashboard
risulta vuota o dà errore dopo un aggiornamento, ricarica la pagina senza cache.

## Dashboard d'esempio

Se preferisci una dashboard da personalizzare a mano,
[`docs/dashboard-esempio.yaml`](docs/dashboard-esempio.yaml) è una dashboard
pronta, solo con schede standard di Home Assistant. Per la luce e per il gas
mostra:

- **l'ultima bolletta**: importo, mese e consumo;
- **il confronto con l'anno precedente** sugli stessi mesi: consumo, spesa,
  quota fissa, prezzo medio e **prezzo senza quota fissa**. Quest'ultimo è utile
  quando i consumi cambiano molto, per esempio dopo aver installato il
  fotovoltaico: con meno kWh la quota fissa pesa di più sul prezzo medio;
- **il dettaglio mese per mese** e **l'elenco delle bollette**, in sezioni che
  si aprono con un clic;
- **grafici a barre** con ogni mese accanto allo stesso mese dell'anno prima.
  Seguono un selettore di periodo come quello della dashboard Energia, ma
  separato, quindi non la influenzano.

Per usarla basta sostituire il numero di account fittizio con il tuo: le
istruzioni sono all'inizio del file. Le schede standard non possono aprire il
PDF delle bollette: per quello servono le card dell'integrazione (vedi sotto).

## PDF di una bolletta

La card `custom:octopus-bollette-bill` (ultima bolletta) e la card
`custom:octopus-bollette-details` (elenco delle bollette) aprono il PDF:

```yaml
type: custom:octopus-bollette-bill
account: A-1B2C3D4E
commodity: electricity
```

Il link viene firmato da Home Assistant al momento del clic e scade dopo pochi
secondi, quindi nello stato delle entità non finisce nessun link funzionante. Da
un'automazione o da uno script si può usare il servizio:

```yaml
action: octopus_bollette_it.get_bill_pdf
data:
  config_entry_id: 0123456789abcdef
  bill: KE-26-1B2C3D4E-011
response_variable: pdf
```

`pdf.url` è un link temporaneo, valido per poco tempo.

## Diagnostica

La diagnostica (*menu ⋮ → Scarica diagnostica*) non contiene e-mail né password.

## Novità

Cosa è cambiato in ogni versione: [CHANGELOG](CHANGELOG.md).

## Licenza

MIT
