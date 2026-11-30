# Progetto 33 — cronologia dettagliata delle modifiche

Direzioni scelte:
1. **Asking for clarification** (un agente RAG decide se rispondere subito o chiedere un chiarimento).
2. **Detecting outdated information** (integrata il 22/11: l'agente rileva API/documentazione obsoleta o conflitti di versione, avvisa l'utente e recupera solo i passaggi correnti).

Corpus: documentazione pubblica di `requests` e `Flask` + corpus versionato su 9 ambiti Python (`docs_versioned/`). Orari = ora di Roma, ricavati dai messaggi della conversazione (indicativi; per il 22/11 ordine cronologico della sessione).

## Cos'è il progetto e da dove vengono i dati

**Traccia (progetto 33, "Improving the Reliability of RAG Agents").** Costruire e valutare un agente RAG che gestisce i limiti delle sue informazioni, delle richieste o della memoria. Il progetto implementa prima **"Asking for clarification before answering"** (14–18/11) e integra poi **"Detecting outdated information"** (22/11). *(Nota storica: in un altro scambio allegato il 18/11 era stata suggerita la direzione "Detecting outdated information"; dal 22/11 il progetto le copre entrambe in un'unica pipeline modulare).*

**Domanda di ricerca.**
1. Quando una domanda è ambigua, un agente che sceglie se rispondere o chiedere un chiarimento risponde meglio di `direct` o `answer_all`? Quante volte chiede senza motivo?
2. Quando nel corpus coesistono documenti obsoleti e aggiornati, l'agente riconosce l'informazione superata, evita falsi allarmi sui controlli moderni e migliora l'affidabilità rispetto a `direct` e `answer_all`?

**Corpus (documenti).**
- **Corpus chiarimenti (`docs/`):** 5 file `.rst` scaricati il 14/11 dal ramo `main` dei repository GitHub (nessun commit fissato: non riproducibile a una versione esatta):
  - `requests` (`psf/requests`): `psf_quickstart.rst` (19 KB), `psf_advanced.rst` (42 KB), `psf_authentication.rst` (6 KB);
  - `Flask` (`pallets/flask`): `pallets_quickstart.rst` (30 KB), `pallets_config.rst` (29 KB).
  Totale circa 126 KB, 129 chunk (74 requests, 55 Flask) divisi per sezione.
- **Corpus versionato (`docs_versioned/`, aggiunto il 22/11):** 18 file `.rst` generati da `build_versioned_docs.py` (coppia `*_legacy.rst` marcata `OUTDATED` e `*_current.rst` marcata `CURRENT`) per **9 temi Python**: `Flask`, `urllib3`, `Pydantic` (v1→v2), `Pandas` (1.x→2.0/3.0), `FastAPI` (`on_event`→`lifespan`), `SQLAlchemy` (1.4→2.0), `OpenAI SDK` (`ChatCompletion`/Assistants→Responses API), `LangChain` (`LLMChain`→LCEL), `Python` stdlib (`datetime.utcnow`, `pkg_resources`). A differenza di `docs/`, questi file sono stati redatti appositamente a partire da *breaking changes* verificati online, non scaricati da un commit.

**Domande e dataset.**
- **`dataset.jsonl` (chiarimenti, 50 casi):** scritti da Claude a partire dai 5 `.rst`, non da un benchmark esterno né rivisti da una seconda persona (`review.py` non ancora eseguita):
  - **30 ambigue**: 16 tra le due librerie, 10 dentro `requests`, 4 dentro `Flask`, ciascuna con significato voluto (risposta dell'utente simulato);
  - **10 controlli espliciti** (`c01`–`c10`): libreria nominata;
  - **10 controlli impliciti** (`h01`–`h10`): libreria omessa ma un solo significato ragionevole.
- **`dataset_outdated.jsonl` (obsolescenza, 30 casi, 22/11):**
  - **20 casi obsoleti** (`o01`–`o20`): domande che chiedono o presuppongono API deprecate/rimosse;
  - **10 controlli aggiornati** (`oc01`–`oc10`): domande formulate direttamente sulle API moderne (l'agente non deve dare falsi allarmi).
  `build_versioned_docs.py` verifica che tutte le parole chiave attese compaiano nei rispettivi file `*_current.rst`.
- Preparate inoltre 10 bozze di domande ambigue extra su altri argomenti (`x01`–`x10`), non ancora inserite in `dataset.jsonl`.

**Come si misura.** Tre strategie (`direct`, `all`, `agent`) via `evaluate.py` (`--suite clarify|outdated|all`).
- Sul lato **clarify**: correttezza, `focused_ambiguous` (parole chiave), chiarimenti chiesti, chiarimenti inutili sui controlli, retrieval hit. Taratura delle parole chiave: 14/15 su etichette LLM.
- Sul lato **outdated**: `accuracy_outdated` (parole chiave della soluzione attuale), `reliable_outdated` (soluzione attuale + avviso di deprecazione), `detected_outdated`, `false_outdated_alarm` sui controlli aggiornati, `retrieval_hit_outdated` (passaggi `status="current"` nei recuperati).

**Letteratura** (in `RELATED_WORK.md`, aggiornata e verificata il 22/11):
- Chiarimenti: `AmbigQA` (2004.10645), `ASQA` (2204.06092), `Tree of Clarifications` (2310.14696), `CLAMBER` (2405.12063), `Zhang-Knox-Choi` (2410.13788), `CondAmbigQA` (2502.01523).
- Obsolescenza e conflitti: `FreshLLMs/FreshQA` (2310.03214), `Knowledge Conflicts Survey` (2403.08319), `DRAGged into Conflicts` (2506.08500), `ConflictQA` (2604.11209), `ConflictRAG` (2605.17301).

## Versioni in breve

| Componente | Versione | Quando | Cosa cambia |
|---|---|---|---|
| Dataset chiarimenti | v1 | 14/11 | 30 ambigue + 10 controlli espliciti (40 casi) |
| Dataset chiarimenti | v1.1 | 16/11 | parola chiave di `w08` corretta (falso negativo in taratura) |
| Dataset chiarimenti | v2 | 17/11 | +10 controlli senza nome della libreria (`h01`–`h10`): 50 casi |
| Corpus + Dataset outdated | v1 | 22/11 | 18 `.rst` in `docs_versioned/` + `dataset_outdated.jsonl` (30 casi: 20 obsoleti + 10 controlli) |
| Prompt di decisione | v1 | 14/11 | "è ambigua solo se..." (troppo prudente: 1 chiarimento su 30) |
| Prompt di decisione | v2 | 16/11 | prima elenca i significati, poi decide (21–24 chiarimenti su 30) |
| Prompt di decisione | v3 | 22/11 | prompt unificato 3 azioni (`outdated`/`clarify`/`answer`): `live_test` fallisce su `cookies`, 10/10 falsi allarmi `outdated` |
| Prompt di decisione | v3.1 | 22/11 | regola centrata sull'intento della domanda: falsi allarmi `outdated` scesi a 2/10, ma `live_test` (`cookies`) ancora `answer` |
| Prompt di decisione | v3.2 | 22/11 | separazione `DECIDE` (v2 originale se nessun chunk è `outdated`) / `DECIDE_OUTDATED` (se presente almeno un chunk `outdated`) — *da verificare* |
| Modello | gpt-4o-mini | 16–22/11 | usato nei lanci `clarify` (16–18/11) e nei primi lanci `outdated` (22/11) |
| Modello | gpt-5 (`minimal`, 10 casi) | 18/11 | solo prova di funzionamento |
| Modello | gpt-5-mini (`minimal`, `medium`) | 18/11 | provato sui 50 casi `clarify` (1 lancio `minimal`, 2 lanci `medium`) |
| Impostazione | `RAG_EFFORT` | 18/11 | `minimal`/`medium` (solo modelli con ragionamento; va rimossa per `gpt-4o-mini`) |

## Cronologia

### Sabato 14 novembre

**11:28 — Pianificazione.** Scelta della direzione "Asking for clarification" (dati pubblici, metriche semplici). Piano a 4 settimane.

**11:46–12:30 — Avvio del progetto.**
- Retrieval TF-IDF (`scikit-learn`) per assenza API/HF nel sandbox; sintesi letteratura in `RELATED_WORK.md`; corpus 5 `.rst` (`docs/`); `build_dataset.py` (40 casi); `rag.py` (`direct`, `agent`); `evaluate.py`, `tests.py`.
- Primo risultato offline: passaggio giusto tra i primi 5 in 21/30 (70%) con sola domanda, 26/30 (87%) dopo chiarimento.
- Incidente cartella FastAPI: file spostati in `rag-clarify-reqflask`.

**13:00–13:04 — Guida alla misura e correzioni.** Stima chiamate corretta (~120); segnalate frasi da ammorbidire in `RELATED_WORK.md`.

### Lunedì 16 novembre

**09:56–11:31 — Baseline `answer_all`, prompt v2 e taratura.**
- Aggiunti `answer_all`, `focused_ambiguous`, `avg_words`, `calibrate.py`, `review.py`.
- Passaggio a OpenAI (`gpt-4o-mini`); prompt v1 (1/30 chiarimenti) → prompt v2 (21/30 chiarimenti, 0/10 inutili).
- Taratura su 15 risposte (etichettate da LLM): accordo 14/15; corretta parola chiave `w08` → dataset v1.1.

### Martedì 17 novembre

**09:25–16:08 — Chat, live test, dataset v2 e analisi errori.**
- Aggiunti `chat.py`, `live_test.py` e 10 controlli impliciti (`h01`–`h10`) → dataset v2 (50 casi).
- Lancio sui 50 casi (`gpt-4o-mini`): `agent` 26/30 giuste (22/30 focalizzate), 24/30 chiarimenti, 2/20 inutili (tutti sugli impliciti).
- Errori stabili sulle ambigue: `a10`, `a12`, `w10` (chiarimento mancato), `a14` (retrieval dopo chiarimento).

### Mercoledì 18 novembre

**09:08–10:21 — `RAG_MODEL`, `RAG_EFFORT`, `gpt-5` e `gpt-5-mini`.**
- Aggiunte variabili ambiente `RAG_MODEL`, `RAG_EFFORT`, `RAG_K` e `results/info.json`.
- `gpt-5` (`minimal`, 10 casi): 9/10 giuste, 6/10 chiarimenti.
- `gpt-5-mini` (`minimal`, 50 casi): 20/30 giuste, 8/30 chiarimenti, 0/20 inutili (troppo simile a `direct`).
- `gpt-5-mini` (`medium`, 2 lanci): 25–27/30 giuste, 21–22/30 focalizzate, 25/30 chiarimenti, 3–7/20 inutili (varianza di 4 casi tra lanci).
- `gpt-4o-mini` (secondo lancio): 25/30 giuste, 21/30 focalizzate, 23/30 chiarimenti, 3/20 inutili.

### Domenica 22 novembre

**Integrazione "Detecting outdated information" e nuovi argomenti.**
- Ricerca web su *breaking changes* recenti in ecosistemi Python (Flask 2.2/2.3/3.x, urllib3 2.0, Pydantic v1→v2, Pandas 2.0/3.0, FastAPI `lifespan`, SQLAlchemy 2.0, OpenAI SDK v1/v3 Responses API, LangChain LCEL, Python 3.12/3.13+) e sulla letteratura RAG per obsolescenza e conflitti.
- Creato `build_versioned_docs.py`: genera 18 file `.rst` in `docs_versioned/` e `dataset_outdated.jsonl` (20 casi obsoleti + 10 controlli aggiornati); validazione parole chiave superata al 100%.
- Esteso `rag.py`: `chunks(include_versioned=True)`, `search(..., status="current")`, azione `"outdated"` in `decide()` con re-retrieval filtrato sui soli passaggi `current` e risposta tramite `ANSWER_OUTDATED`.
- Esteso `evaluate.py`: `--suite clarify|outdated|all` e metriche dedicate all'obsolescenza (`reliable_outdated`, `detected_outdated`, `false_outdated_alarm`, `retrieval_hit_outdated`).
- Aggiornati `chat.py` e `live_test.py` (risolti un errore di sintassi su f-string annidata alla riga 167 di `evaluate.py` in Python ≤3.11 e due errori di copia su `chat.py` e `live_test.py`).
- Rimosso `RAG_EFFORT=medium` residuo in PowerShell per evitare `BadRequestError` (400) con `gpt-4o-mini`.

**Primi test e iterazioni sul prompt `outdated` (`gpt-4o-mini`, `k=5`):**
- *Prompt v3:* `evaluate.py --suite outdated` rileva 20/20 casi obsoleti (`reliable_outdated` 19/20 vs `direct` 15/20), ma genera **10/10 (100%)** falsi allarmi sui controlli aggiornati perché TF-IDF pesca anche il file `OUTDATED` nei 5 passaggi. Inoltre `live_test.py` fallisce su `"How do I use cookies?"` (risponde `"answer"` invece di `"clarify"`).
- *Prompt v3.1:* precisata la distinzione rispetto all'intento esplicito della domanda. I falsi allarmi sui controlli scendono da 10/10 a **2/10 (20%)** (20/20 rilevamenti, 19/20 `reliable_outdated`, 54 parole medie), ma `live_test.py` continua a restituire `"answer"` su `"How do I use cookies?"` perché le istruzioni `outdated` nel prompt unico attenuano la propensione a chiarire.
- *Prompt v3.2 (proposto):* ripristino del prompt `DECIDE` v2 originale quando nessuno dei passaggi recuperati ha `status="outdated"`, usando `DECIDE_OUTDATED` solo quando nei passaggi compare un documento `outdated` (*esito di `live_test.py` e `--suite outdated` ancora da eseguire*).

**Progettazione estensione multi-dominio e UI web (non ancora applicata nei test locali):**
- Scritti `ingest.py` (lettura `.pdf`, `.docx`, `.md`, `.txt`, `.rst`, chunking generico con overlap e metadati di versione/anno), estensione di `rag.py` (prompt generico `DECIDE_GENERAL` con astensione `abstain`, soglia `min_score`, supporto opzionale OpenAI Embeddings) e `app.py` (interfaccia web Streamlit con drag-and-drop e chat multi-turno). Non ancora integrati nei lanci di test.

**Aggiornamento `RELATED_WORK.md`:**
- Verificati `AmbigQA` e `ASQA` e aggiunti `FreshLLMs/FreshQA`, `Knowledge Conflicts Survey`, `DRAGged into Conflicts`, `ConflictQA` e `ConflictRAG`.

## Risultati dei lanci

### A. Direzione *Asking for clarification* (sulle 30 ambigue salvo dove indicato)

| Lancio | Dataset | Prompt | `direct` giuste | `all` giuste | `agent` giuste | `agent` ha chiesto | Chiarimenti inutili | Focalizzate d/a/ag |
|---|---|---|---|---|---|---|---|---|
| 16/11 10:58 | v1 (40) | v1 | 16 | 20 | 18 | 1 | 0/10 | 11 / 10 / 12 |
| 16/11 11:10 | v1 (40) | v2 | 16 | 20 | 23 | 21 | 0/10 | 11 / 9 / 20 |
| 17/11 10:47 | v1.1 (40) | v2 | 17 | 20 | 25 | 23 | 2/10 | 12 / 9 / 21 |
| 17/11 10:52 | v2 (50) | v2 | 17 | 20 | 26 | 24 | 2/20 (2/10 impliciti) | 12 / 10 / 22 |

Lanci del 18/11 sui 50 casi, solo `agent`:
- `gpt-4o-mini`: 25/30 giuste, 21/30 focalizzate, 23/30 chiesto, 3/20 inutili, 77 parole, recupero 43/50.
- `gpt-5-mini` (`minimal`): 20/30 giuste, 12/30 focalizzate, 8/30 chiesto, 0/20 inutili, 71 parole, recupero 40/50.
- `gpt-5-mini` (`medium`, 2 lanci): 25–27/30 giuste, 21–22/30 focalizzate, 25/30 chiesto, 3–7/20 inutili, 74–76 parole, recupero 44/50.

### B. Direzione *Detecting outdated information* (30 casi: 20 obsoleti + 10 controlli, `gpt-4o-mini`, `k=5`)

| Lancio | Prompt | `direct` attuale / +avviso | `all` attuale / +avviso | `agent` attuale / +avviso | `agent` rilevati | Falsi allarmi controlli | Parole d/a/ag |
|---|---|---|---|---|---|---|---|
| 22/11 (run 1) | v3 | 19/20 / 15/20 | 19/20 / 18/20 | 19/20 / 19/20 | 20/20 (100%) | 10/10 (100%) | 46 / 83 / 64 |
| 22/11 (run 2) | v3.1 | 19/20 / 15/20 | 19/20 / 17/20 | 19/20 / 19/20 | 20/20 (100%) | 2/10 (20%) | 43 / 83 / 54 |

Controlli aggiornati giusti (`accuracy_outdated_control`): 10/10 in tutte e tre le modalità in entrambi i lanci. Recupero `CURRENT`: 30/30 già in `direct` (vedi avvertenza sotto).

## Decisioni di metodo e avvertenze da riportare nel report

- I prompt (`DECIDE` v2, v3, v3.1, v3.2) e la parola chiave di `w08` sono stati modificati **dopo** aver visto i risultati sullo stesso dataset: non è una valutazione alla cieca.
- **Vantaggio di `direct` in `--suite outdated`:** nel corpus `docs_versioned/`, i file sono piccoli (18 file) e molti file `*_current.rst` citano la vecchia API per spiegare la migrazione; con `k=5`, `direct` recupera entrambi (`30/30`) e raggiunge già `19/20` (e `15/20` con avviso). Il vero vantaggio di `agent` emerge sul rilevamento esplicito (`20/20` vs `0/20`), sull'avviso costante (`95%` vs `75%`) e nel confronto con `all` sulla concisione (`54` vs `83` parole). Con `RAG_K=2` o rimuovendo i cenni alle API vecchie dai file `*_current.rst` la separazione da `direct` diventerebbe più realistica.
- L'utente simulato risponde sempre col significato giusto (`clarify`): l'accuratezza dell'agente è ottimistica e la qualità della domanda di chiarimento non è valutata automaticamente.
- Correttezza, focalizzazione e avviso di deprecazione (`WARN_KWS`) sono verificati a parole chiave, non da un giudice umano/LLM.
- I dataset (`dataset.jsonl` e `dataset_outdated.jsonl`) e i file `docs_versioned/` non sono ancora stati revisionati da una seconda persona (`review.py`).
- Serve un terzo lancio per ciascuna configurazione (e verifica con `gpt-5-mini` `medium` anche su `--suite outdated`) per stimare la varianza.
- `results/` viene sovrascritta a ogni esecuzione: copiare manualmente prima di ogni nuovo lancio (`Copy-Item results results_<nome> -Recurse`).

## Problemi aperti

1. **Verifica prompt v3.2:** confermare che `live_test.py` torni a passare su `"How do I use cookies?"` e rieseguire `evaluate.py --suite outdated` e `--suite clarify` (nonché ispezionare i 2 controlli con falso allarme residuo in v3.1).
2. **Realismo benchmark `outdated`:** provare `RAG_K=2` o `3` per verificare il crollo di `direct` quando il documento `OUTDATED` satura i primi passaggi.
3. **Chiarimenti mancati e retrieval (`clarify`):** `a10`, `a12`, `w10`, `a14`, `h03` sui 50 casi originali.
4. **Applicazione estensione multi-file (`ingest.py` + `app.py`):** ancora solo progettata, da applicare e testare su PDF/documenti reali non Python (inclusi test di astensione e ricerca con OpenAI Embeddings per domande in italiano).
5. **Revisione cieca del dataset** da parte di una seconda persona (`review.py`).

## Come riprodurre

```powershell
pip install scikit-learn openai
python build_dataset.py             # dataset.jsonl (50 casi clarify)
python build_versioned_docs.py      # docs_versioned/ (18 file) + dataset_outdated.jsonl (30 casi)
python tests.py

# Impostazione modello (PowerShell):
$env:OPENAI_API_KEY="..."
$env:RAG_MODEL="gpt-4o-mini"
Remove-Item Env:RAG_EFFORT -ErrorAction SilentlyContinue   # obbligatorio con gpt-4o-mini
# oppure per modelli reasoning: $env:RAG_MODEL="gpt-5-mini"; $env:RAG_EFFORT="medium"

python live_test.py
python evaluate.py --retrieval --suite all
Copy-Item results results_precedente -Recurse -ErrorAction SilentlyContinue
python evaluate.py --suite clarify     # oppure --suite outdated, oppure --suite all
python chat.py



### Lunedì 23 novembre

**Verifica prompt v3.2, analisi `K` (2 vs 3 vs 5) e pulizia `CURRENT_DOCS`.**
- Confermato il funzionamento di prompt **v3.2** (split `DECIDE` v2 originale quando nessun passaggio è `outdated` / `DECIDE_OUTDATED` quando compare almeno un chunk `OUTDATED`): `tests.py` e `live_test.py` passano tutti e tre i controlli (`cookies` → `clarify`, `timeout` → `answer`, `before_first_request` → `outdated`).
- Ispezionati i 2 falsi allarmi residui della run v3.1 su `--suite outdated`: erano **`oc02`** (*Flask 3.x Markup/escape*, dove il vecchio `CURRENT_DOCS` citava l'import deprecato da `flask`) e **`oc06`** (*FastAPI lifespan*, dove il vecchio `CURRENT_DOCS` iniziava spiegando la sostituzione di `@app.on_event`).
- Aggiornati i file `*_current.rst` in `build_versioned_docs.py` rimuovendo i riferimenti espliciti alle vecchie API deprecate, per rendere realistico lo scenario in cui il documento moderno descrive solo la soluzione attuale.
- Eseguita **analisi al variare di `RAG_K` (`k=2`, `k=3`, `k=5`)** su `--suite outdated` e confronto a `k=2` vs `k=5` su `--suite clarify` (tutti i lanci con `gpt-4o-mini`).
- **Risultato chiave su `outdated` con `k=2` (dopo pulizia `CURRENT_DOCS`):** `direct` crolla al **14/20 (70%)** e solo **9/20 (45%)** con avviso di deprecazione (perché i chunk `OUTDATED` saturano i 2 passaggi disponibili), mentre `agent` raggiunge **19/20 (95%)** e **18/20 (90%)** con avviso grazie al re-retrieval filtrato `status="current"` (recupero `CURRENT` **30/30 = 100%**, **49 parole** medie contro 82 di `all`).
- **Punto di equilibrio a `k=3` (pre-pulizia `CURRENT_DOCS`):** `agent` **19/20 (95%)** risposta attuale, **18/20 (90%)** con avviso, **19/20 (95%)** rilevamenti e **0/10 (0%) falsi allarmi** (vs `direct` 14/20 = 70% con avviso).
- **Diagnostica sui 5 casi critici di `clarify` (salvati in `results_clarify_v32/`):**
  - `a10`: risolto (`hit=True`, `ok=True`, `clarify`).
  - `a12`: `hit=False`, `ok=False` — TF-IDF recupera 5/5 passaggi solo da `requests` (`Proxies`/`SOCKS`), mancando Flask (`ProxyFix`), quindi l'agente non può vedere l'ambiguità.
  - `w10`: `hit=False`, `ok=False` — TF-IDF recupera `Custom Verbs` (`MKCOL`) ma non `Prepared Requests` (`prepare`).
  - `a14`: `clarify` corretto, ma `hit=False` / `ok=False` anche dopo il chiarimento (i chunk `requests` dominano su quelli Flask).
  - `h03`: `hit=False` ma `ok=True` (il modello risponde correttamente basandosi su `Routing` e conoscenza pregressa di Flask).

  ### B. Direzione *Detecting outdated information* (30 casi: 20 obsoleti + 10 controlli, `gpt-4o-mini`)

| Lancio | `K` | Prompt / Docs | `direct` attuale / +avviso | `all` attuale / +avviso | `agent` attuale / +avviso | `agent` rilevati | Falsi allarmi controlli | Recupero `CURRENT` (d/a/ag) | Parole d/a/ag |
|---|---|---|---|---|---|---|---|---|---|
| 22/11 | 5 | v3 / docs v1 | 19/20 / 15/20 | 19/20 / 18/20 | 19/20 / 19/20 | 20/20 (100%) | 10/10 (100%) | 30 / 30 / 30 | 46 / 83 / 64 |
| 22/11 | 5 | v3.1 / docs v1 | 19/20 / 15/20 | 19/20 / 17/20 | 19/20 / 19/20 | 20/20 (100%) | 2/10 (20%) | 30 / 30 / 30 | 43 / 83 / 54 |
| 23/11 | 2 | v3.2 / docs v1 | 14/20 / 9/20 | 17/20 / 16/20 | 17/20 / 16/20 | 16/20 (80%) | 3/10 (30%) | 29 / 29 / 30 | 40 / 82 / 49 |
| 23/11 | 3 | v3.2 / docs v1 | 18/20 / 14/20 | 18/20 / 17/20 | 19/20 / 18/20 | 19/20 (95%) | **0/10 (0%)** | 30 / 30 / 30 | 42 / 88 / 48 |
| 23/11 | 2 | v3.2 / `CURRENT` puliti | **14/20 / 9/20** | 18/20 / 17/20 | **19/20 / 18/20** | 19/20 (95%) | 3/10 (30%) | 29 / 29 / 30 | 40 / 82 / 49 |

Controlli aggiornati giusti (`accuracy_outdated_control`): **10/10 (100%)** in tutti i lanci e per tutte e tre le strategie.

### C. Effetto di `K` su *Asking for clarification* (`gpt-4o-mini`, prompt v3.2, 50 casi)

| Lancio | `K` | `direct` giuste (foc.) | `all` giuste (foc.) | `agent` giuste (foc.) | `agent` chiarimenti | Chiarimenti inutili (impliciti) | Controlli d/a/ag | Recupero d/a/ag | Parole d/a/ag |
|---|---|---|---|---|---|---|---|---|---|
| 23/11 (run 1) | 5 | 17/30 (12) | 18/30 (11) | 25/30 (20) | 21/30 (70%) | 4/20 (1/10) | 20 / 19 / 20 | 40 / 40 / 44 | 85 / 143 / 78 |
| 23/11 | 2 | 12/30 (8) | 15/30 (8) | 22/30 (19) | 20/30 (67%) | 6/20 (4/10) | 18 / 18 / 18 | 32 / 32 / 39 | 69 / 127 / 71 |
| 23/11 (run 2) | 5 | 15/30 (12) | 18/30 (11) | **26/30 (23)** | 21/30 (70%) | 4/20 (2/10) | 20 / 20 / 20 | 39 / 39 / 45 | 85 / 145 / 78 |


## Problemi aperti

1. **Verifica `outdated` a `k=5` con `CURRENT` puliti** (e un lancio con `gpt-5-mini` `medium` su `--suite outdated` per confrontare modelli e varianza).
2. **Limiti del retrieval TF-IDF (`a12`, `w10`, `a14`, `h03`):** non risolti dal solo cambio di tokenizzazione per differenze lessicali (`proxies` vs `ProxyFix`, `custom request` vs `Prepared Requests`); superabili con ricerca semantica/embeddings.
3. **Nota su `h03` (`hit=False` ma `ok=True`):** verifica che su alcuni controlli il modello compensa il mancato recupero con la conoscenza parametrica pregressa (da segnalare nell'analisi errori).
4. **Applicazione estensione multi-file (`ingest.py` + `app.py`)** su documenti reali esterni (PDF/TXT/Word) con astensione ed embeddings.
5. **Revisione cieca dei dataset** da parte di una seconda persona (`review.py`).