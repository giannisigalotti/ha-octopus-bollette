# Changelog

## 0.2.0

- Prezzo unitario senza quota fissa (ultimo mese, anno in corso e stesso periodo
  dell'anno precedente) e quota fissa dell'anno: confrontano i prezzi anche
  quando i consumi cambiano molto. L'attributo `mesi` riporta anche la quota
  fissa di ogni mese.
- Statistiche `_previous_year`: l'anno precedente spostato di 12 mesi, per i
  grafici "quest'anno contro l'anno prima".
- Link diretto al PDF negli attributi (`pdf`), firmato e valido 24 ore.

## 0.1.0

- Prima versione: lettura di tutte le bollette di luce e gas, sensori per
  fornitura, confronto con l'anno precedente, statistiche a lungo termine per la
  dashboard Energia, servizio `get_bill_pdf`.
