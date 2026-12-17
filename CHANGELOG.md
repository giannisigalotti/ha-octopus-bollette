# Changelog

## 0.6.1

- **Consumo della bolletta**: quando Octopus ricalcola il mese precedente, la
  bolletta nuova contiene anche la riga rifatta di quel mese, e il consumo
  della bolletta (attributo `consumo` e colonna dell'elenco) la sommava. Ora
  conta solo il periodo della bolletta. Consumi mensili, statistiche, grafici e
  confronti non cambiano: erano già giusti.

## 0.6.0

Correzioni chieste dalla revisione per l'elenco predefinito di HACS.

- **PDF delle bollette**: negli attributi dei sensori non ci sono più link
  firmati (attributo `pdf` tolto). Le card della bolletta e del dettaglio
  firmano il link solo al momento del clic, valido 30 secondi. Chi usava
  l'attributo `pdf` in una propria scheda Markdown deve passare a queste card;
  nelle automazioni resta il servizio `get_bill_pdf`.
- **Diagnostica**: i conti sono indicati come `account_1`, `account_2`… invece
  che con il numero di account.
- **Login**: solo i codici d'errore di credenziali rifiutate chiedono di nuovo
  la password; un errore temporaneo (per esempio un limite di richieste) fa
  riprovare all'aggiornamento successivo.

## 0.5.0

Dashboard personalizzabile: i blocchi Octopus diventano card vere, da spostare,
modificare e mescolare con le tue. Comprende anche le novità preparate per la
0.4.0, che non è stata pubblicata.

### Novità

- **Ogni blocco è una card a sé**, con editor visuale, nell'elenco
  *Aggiungi card* (cerca "Octopus Bollette"):
  - `custom:octopus-bollette-bill`: ultima bolletta con il link al PDF;
  - `custom:octopus-bollette-comparison`: confronto con l'anno precedente;
  - `custom:octopus-bollette-details`: mese per mese ed elenco delle bollette;
  - `custom:octopus-bollette-chart`: grafico dei consumi o della spesa.

  Nell'editor si sceglie conto, fornitura (luce o gas) e, per il grafico,
  consumi o spesa e se seguire il selettore del periodo. Si possono mettere in
  qualsiasi dashboard, accanto a qualsiasi altra card.
- **«Assumi il controllo» ora conviene.** La dashboard automatica è costruita
  con queste card: dopo *Assumi il controllo* ogni blocco resta una card
  piccola (una riga con tipo, conto e fornitura), modificabile con l'editor
  visuale e aggiornata dall'integrazione. Prima restavano lunghi modelli
  markdown, illeggibili e fermi alla versione del momento.
- **Card tue dentro la dashboard automatica** (opzione `cards`), per chi vuole
  restare in automatico: ogni card ha un nome da usare in `order` per metterla
  tra i blocchi Octopus e in `hide` per nasconderla; con `commodity` si mostra
  solo con la luce o solo con il gas. Vale per dashboard, scheda e sezione.
- **Campo «Card tue (YAML)»** nell'editor grafico della dashboard e della
  sezione: le card si scrivono dal modulo e compaiono subito tra i blocchi da
  ordinare e da nascondere.

### Documentazione

- README: card singole e *Assumi il controllo*; card tue nella dashboard
  automatica; come affiancare le sezioni Octopus alle tue card in una pagina a
  sezioni.
- README: dashboard Energia con le voci attuali di Home Assistant
  (*Rete elettrica → Aggiungi connessione alla rete elettrica*, non
  *Consumo domestico*).

### Aggiornamento

- Le dashboard create con la strategy si aggiornano da sole, con lo stesso
  aspetto di prima. Dopo l'aggiornamento ricarica la pagina senza cache.
- Le dashboard di cui avevi già preso il controllo con versioni precedenti
  restano come sono (modelli markdown). Per avere le card nuove, ricrea la
  dashboard con la strategy o aggiungi le card da *Aggiungi card*.
- Nessun cambiamento ai sensori e alle statistiche.

## 0.3.2

- README principale in inglese (è quello che mostrano GitHub e HACS); la
  versione italiana è in `README.it.md`. Nessun cambiamento nel funzionamento.

## 0.3.1

- Icona dell'integrazione (cartella `brand`), richiesta da HACS per l'elenco
  predefinito. Nessun cambiamento nel funzionamento.

## 0.3.0

- Dashboard strategy `custom:octopus-bollette`: costruisce da sola la dashboard
  delle bollette, una scheda per utenza (più un riepilogo con più utenze), con
  ultima bolletta e PDF, confronto con l'anno precedente, dettaglio mensile,
  elenco delle bollette e grafici. Opzioni `title`, `names`, `accounts`,
  `overview`; lingua italiana o inglese secondo Home Assistant.
- Opzione `hide` per nascondere dei blocchi: ultima bolletta, confronto,
  dettaglio, grafici (insieme o uno solo), selettore del periodo, oppure
  un'intera fornitura (luce o gas).
- Opzione `order` per scegliere l'ordine dei blocchi (per esempio i grafici
  prima della bolletta). Nell'editor grafico si scelgono e si trascinano.
- Editor grafico per la dashboard strategy (titolo, Riepilogo, conti, nomi,
  blocchi da nascondere).
- Strategy per sezione: un blocco con luce e/o gas di un conto da mettere in una
  pagina a sezioni già esistente, con editor grafico. I grafici mostrano gli
  ultimi 12 mesi, senza selettore del periodo.
- La stessa strategy funziona anche come singola scheda di una dashboard
  esistente (`views: - strategy: {type: custom:octopus-bollette, account: …}`).
- L'integrazione dipende ora da `frontend` e serve il modulo JS della strategy.
- Il sensore dell'ultima bolletta riporta `conto`, `fornitura` e gli id delle
  statistiche.

## 0.2.0

- Prezzo unitario senza quota fissa (ultimo mese, anno in corso e stesso periodo
  dell'anno precedente) e quota fissa dell'anno: confrontano i prezzi anche
  quando i consumi cambiano molto. L'attributo `mesi` riporta anche la quota
  fissa di ogni mese.
- Statistiche `_previous_year`: l'anno precedente spostato di 12 mesi, per i
  grafici "quest'anno contro l'anno prima".
- Link diretto al PDF negli attributi (`pdf`), firmato e valido 24 ore.
- Correzione: gli addebiti di energia su righe senza consumo (per esempio la
  quota energia della tariffa Octopus Go) ora sono contati nel costo del mese.
  Prima il costo di quei mesi risultava troppo basso.

## 0.1.0

- Prima versione: lettura di tutte le bollette di luce e gas, sensori per
  fornitura, confronto con l'anno precedente, statistiche a lungo termine per la
  dashboard Energia, servizio `get_bill_pdf`.
