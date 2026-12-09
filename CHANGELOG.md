# Changelog

## 0.5.0

- Ogni blocco è una card a sé con editor visuale, nell'elenco *Aggiungi card*:
  `custom:octopus-bollette-bill` (ultima bolletta), `-comparison` (confronto),
  `-details` (mese per mese e bollette), `-chart` (grafico consumi o spesa).
  Opzioni: conto, fornitura, tipo di grafico e selettore del periodo.
- La dashboard, la scheda e la sezione automatiche usano queste card. Dopo
  *Assumi il controllo* ogni blocco resta una card piccola, modificabile con
  l'editor visuale e aggiornata dall'integrazione.

## 0.4.0

- Opzione `cards` della dashboard: card tue (qualsiasi card di Home Assistant)
  dentro una fornitura, in mezzo ai blocchi Octopus. Ognuna ha un nome da usare
  in `order` per posizionarla e in `hide` per nasconderla; con `commodity` si
  mostra solo con la luce o solo con il gas. Vale per dashboard, scheda e
  sezione.
- Editor grafico della dashboard e della sezione: campo *Card tue (YAML)* per
  scrivere le card dal modulo; compaiono subito tra i blocchi da ordinare e
  nascondere. Se una card viene tolta, il suo nome sparisce anche da ordine e
  blocchi nascosti.
- README: come mettere le sezioni Octopus in una dashboard tua accanto alle tue
  card, e la dashboard Energia con le voci attuali di Home Assistant
  (*Aggiungi connessione alla rete elettrica*).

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
