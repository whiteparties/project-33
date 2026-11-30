# RAG che chiede chiarimenti: corpus requests + Flask

```
pip install scikit-learn openai   # (anthropic se usi Claude)
python build_dataset.py        # controlla che ogni parola chiave sia nei documenti e separi i significati; scrive dataset.jsonl
python tests.py                # controlli senza LLM
python evaluate.py --retrieval # retrieval prima/dopo il chiarimento, senza LLM
python evaluate.py --mock      # prova offline dell'intera pipeline (NON è un risultato)
export ANTHROPIC_API_KEY=...   # modello: RAG_MODEL, default claude-haiku-5-5
python evaluate.py             # esecuzione vera, 3 modi: results/direct.jsonl, all.jsonl, agent.jsonl (circa 200 chiamate)
# modello e impostazioni (PowerShell): $env:RAG_MODEL="gpt-5"  $env:RAG_EFFORT="low"  $env:RAG_K="5"
python live_test.py            # 3 chiamate vere: l'agente chiede quando serve e non chiede quando è chiaro?
python chat.py                 # chat interattiva: rispondi tu ai chiarimenti (--mock per provarla senza LLM)
```

Dopo la prima esecuzione vera:
```
python calibrate.py sample     # 15 risposte da valutare tu, alla cieca (colonna finale di calibration.csv)
python calibrate.py score      # accordo tra le tue etichette e il controllo a parole chiave
```
Se l'accordo è basso (indicativamente sotto 85-90%), aggiungi un giudice LLM; altrimenti le parole chiave bastano.

Revisione del dataset:
```
python review.py weak          # domande interne a una libreria i cui significati sono risolti da un solo chunk
python review.py make          # review_sheet.csv per una seconda persona (con review_instructions.md)
python review.py score         # confronto tra le sue risposte e le etichette
```

- `docs/`: documentazione pubblica di requests (psf/requests) e Flask (pallets/flask), 5 file .rst.
- `build_dataset.py`: 30 domande ambigue (16 con la libreria omessa, 10 dentro requests, 4 dentro Flask) e 20 controlli (10 con la libreria nominata, 10 `h01`-`h10` senza, ma con un solo significato ragionevole: qui l'agente non deve chiedere). Il significato voluto è la risposta dell'utente simulato.
- `rag.py`: chunk per sezione, TF-IDF, tre modi: `direct` (risponde sempre), `answer_all` (risponde a tutti i significati) e `agent` (risponde o chiede, poi ricerca di nuovo con il chiarimento).
- Metriche: `accuracy_*` (parole chiave del significato voluto), `focused_ambiguous` (corretta e senza coprire gli altri significati), `avg_words` (quanto deve leggere l'utente), chiarimenti sulle ambigue e inutili sui controlli.
- Le etichette sono una bozza da rileggere riga per riga.

Limiti: `focused` e `accuracy` sono a parole chiave, non un giudice; la risposta dell'utente simulato è un testo fisso, quindi la qualità della domanda di chiarimento non è valutata.
