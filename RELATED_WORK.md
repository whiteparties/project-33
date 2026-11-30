# Related work (progetto 33 — "Improving the Reliability of RAG Agents")

Direzioni integrate nel progetto:
1. **Asking for clarification before answering** (gestione delle richieste ambigue)
2. **Detecting outdated information** (rilevamento di documentazione obsoleta e conflitti di versione)

---

## 1. Ambiguità e richieste di chiarimento (Asking for clarification)

- **AmbigQA** (Min et al., EMNLP 2020, [arXiv:2004.10645](https://arxiv.org/abs/2004.10645)): introduce il dataset AmbigNQ (14.042 domande tratte da NQ-open) mostrando che oltre metà delle domande open-domain sono ambigue; formalizza il compito di trovare tutte le risposte plausibili e riscrivere la domanda per ciascuna interpretazione.
- **ASQA** (Stelmakh et al., EMNLP 2022, [arXiv:2204.06092](https://arxiv.org/abs/2204.06092)): *Answer Summaries for Questions which are Ambiguous*. Definisce la generazione di risposte lunghe che sintetizzano tutte le interpretazioni possibili da più fonti e propone una metrica automatica di disambiguazione (*DR Score*). Riferimento per il confronto con risposte multi-significato.
- **Tree of Clarifications** (Kim et al., 2023, [arXiv:2310.14696](https://arxiv.org/pdf/2310.14696)): RAG su domande ambigue che costruisce un albero di possibili interpretazioni e risponde a tutte. Corrisponde concettualmente al nostro baseline `answer_all` (copri tutti i significati senza chiedere).
- **CLAMBER** (Zhang et al., 2024, [arXiv:2405.12063](https://arxiv.org/abs/2405.12063)): benchmark per valutare se un LLM riconosce l'ambiguità e chiede chiarimenti. Mostra che gli LLM faticano a riconoscere richieste ambigue e che chain-of-thought o few-shot migliorano poco l'affidabilità: motiva la nostra domanda di ricerca.
- **Modeling Future Conversation Turns to Teach LLMs to Ask Clarifying Questions** (Zhang, Knox, Choi, 2024, [arXiv:2410.13788](https://arxiv.org/abs/2410.13788)): simula i turni conversazionali successivi per decidere se rispondere o chiedere chiarimenti (migliora la decisione di circa il 3% e l'F1 di circa il 5%). È il principio alla base della nostra valutazione con utente simulato.
- **CondAmbigQA** (Li et al., 2025, [arXiv:2502.01523](https://arxiv.org/html/2502.01523v1)): 200 domande ambigue con passaggi recuperati; ragionare sulle condizioni prima di rispondere migliora le prestazioni di circa il 20%.

---

## 2. Informazioni obsolete e conflitti tra fonti (Detecting outdated info)

- **FreshLLMs / FreshQA** (Vu et al., ACL Findings 2024, [arXiv:2310.03214](https://arxiv.org/abs/2310.03214)): introduce *FreshQA*, benchmark dinamico valutato con oltre 50.000 giudizi umani su domande con conoscenza in rapido cambiamento e false premesse. Mostra che tutti gli LLM faticano su fatti aggiornati e false premesse, e propone *FreshPrompt* per integrare evidenze recenti recuperate prima di rispondere.
- **Knowledge Conflicts for LLMs: A Survey** (Xu et al., EMNLP 2024, [arXiv:2403.08319](https://arxiv.org/abs/2403.08319)): tassonomia di riferimento sui conflitti di conoscenza in tre tipi: *context-memory* (contesto vs memoria parametrica), *inter-context* (conflitti tra documenti recuperati, inclusa la presenza di informazioni obsolete accanto a fonti aggiornate) e *intra-memory*.
- **DRAGged into Conflicts** (Cattan et al., Google Research, 2025, [arXiv:2506.08500](https://arxiv.org/abs/2506.08500)): definisce una tassonomia dei conflitti tra fonti recuperate e il benchmark *CONFLICTS*. Dimostra che gli LLM faticano a gestire passaggi contraddittori, mentre far ragionare esplicitamente il modello sul tipo di conflitto prima di generare la risposta migliora in modo marcato qualità e aderenza dello stile (~24 punti se il tipo di conflitto è noto).
- **ConflictQA** (Zhao et al., SIGIR 2026, [arXiv:2604.11209](https://arxiv.org/abs/2604.11209)): analizza i conflitti tra evidenze esterne eterogenee (testo vs Knowledge Graph), evidenziando forti cali di accuratezza in presenza di disaccordo tra fonti recuperate e alta sensibilità al prompt; propone *XoT* (enumerazione delle ipotesi prima del giudizio).
- **ConflictRAG** (Wang, Liu, Shu, 2026, [arXiv:2605.17301](https://arxiv.org/abs/2605.17301)): pipeline *detect–classify–resolve–generate* che rileva e risolve i conflitti tra documenti prima della generazione (F1 di rilevamento 88,7%, +5,3–6,1% di correttezza rispetto ai baseline conflict-aware) e introduce la metrica diagnostica *CARS* (correttezza, rilevamento, risoluzione e fedeltà alle fonti).

---

## 3. Cosa ci aggiunge il nostro progetto

1. **Ambiguità e obsolescenza da documentazione tecnica reale (non Wikipedia generico):**
   - Sul lato *chiarimenti*, l'ambiguità nasce dal corpus: due librerie con sezioni omonime (`requests` e `Flask`: *Sessions, Cookies, Redirects, Errors*) e termini polisemici dentro una singola libreria (30 casi ambigui).
   - Sul lato *obsolescenza*, il corpus versionato riproduce *breaking changes* e deprecazioni reali tra versioni legacy e correnti di 9 ecosistemi Python (`Flask`, `urllib3`, `Pydantic v1→v2`, `Pandas 1→2/3`, `FastAPI`, `SQLAlchemy 1.4→2.0`, `OpenAI SDK`, `LangChain`, `Python 3.12+`: 20 casi obsoleti).
2. **Controllo sistematico dei falsi positivi (over-triggering):**
   A differenza di molti benchmark focalizzati solo sui casi problematici, misuriamo esplicitamente il costo degli interventi inutili tramite due gruppi di controllo:
   - **20 controlli chiari** (10 con libreria esplicita, 10 impliciti senza nome della libreria) per misurare i *chiarimenti inutili*;
   - **10 controlli aggiornati** per misurare i *falsi allarmi di obsolescenza*.
3. **Separazione tra decisione, recupero mirato e generazione:**
   L'agente decide prima se rispondere, chiedere chiarimenti (`clarify` → nuovo retrieval con la risposta utente) oppure segnalare l'obsolescenza (`outdated` → nuovo retrieval filtrato su `status="current"` per escludere i passaggi superati dal contesto di generazione), superando i baseline `direct` (risponde sempre) e `answer_all` (copre tutti i significati).

---

## 4. Sintesi dei risultati sperimentali raccolti

### A. Direzione *Asking for clarification* (50 casi: 30 ambigui + 20 controlli)
- `gpt-4o-mini` (lancio 17/11 – 18/11): accuratezza sulle ambigue **25–26/30 (83–87%)**, risposte focalizzate **21–22/30 (70–73%)**, chiarimenti chiesti **23–24/30**, chiarimenti inutili sui controlli **2–3/20** (vs `direct` 17/30 e `all` 20/30, lunghezza media 76–77 parole contro 144 di `all`).
- `gpt-5-mini` (`effort=minimal`): chiede poco (**8/30**), si comporta quasi come `direct` (**20/30** giuste, **12/30** focalizzate).
- `gpt-5-mini` (`effort=medium`, 2 lanci): **25–27/30** giuste, **21–22/30** focalizzate, chiesto **25/30**, inutili **3–7/20**.

### B. Direzione *Detecting outdated information* (30 casi: 20 obsoleti + 10 controlli aggiornati, `gpt-4o-mini`, `k=5`)
- **Accuratezza + avviso di deprecazione sui casi obsoleti (`reliable_outdated`):** `agent` **19/20 (95%)** vs `direct` **15/20 (75%)** e `all` **17/20 (85%)**.
- **Rilevamento obsolescenza:** **20/20 (100%)** sui casi obsoleti (`direct` e `all`: 0/20 rilevamenti espliciti); **falsi allarmi sui controlli aggiornati** ridotti da 10/10 a **2/10 (20%)** dopo il raffinamento del prompt `DECIDE`.
- **Lunghezza media:** `agent` **54 parole** vs `all` **83 parole** (`direct` 43).