Progetto 33 --- Improving the Reliability of RAG Agents
1. Panoramica del progetto
Il progetto sviluppa e valuta un agente RAG (Retrieval-Augmented
Generation) progettato per gestire situazioni in cui le informazioni
recuperate non sono sufficienti, sono ambigue oppure sono obsolete.

Il lavoro si articola in due direzioni, integrate in un'unica pipeline
modulare:
1. Asking for clarification: l'agente valuta se la domanda
   dell'utente è sufficientemente chiara per rispondere oppure se è
   necessario chiedere un chiarimento.
2. Detecting outdated information: l'agente riconosce
   documentazione e API obsolete, avvisa l'utente e recupera le
   informazioni correnti.
La prima direzione è stata sviluppata tra il 14 e il 18 novembre; la
seconda è stata integrata il 22 novembre e successivamente verificata e
approfondita il 23 novembre.

Corpus utilizzato: documentazione pubblica di requests e Flask,
affiancata da un corpus versionato su nove ambiti dell'ecosistema Python
(docs_versioned/).

Riferimento temporale: gli orari riportati nella cronologia sono
indicativi, riferiti all'ora di Roma e ricavati dai messaggi della
conversazione. Per il 22 novembre è stato mantenuto l'ordine cronologico
della sessione.
2. Obiettivi e domande di ricerca
2.1 Asking for clarification
Verificare se un agente in grado di decidere autonomamente tra risposta
immediata e richiesta di chiarimento:
- risponde più correttamente rispetto alle strategie direct e all;
- riconosce le ambiguità tra librerie o funzionalità differenti;
- evita di chiedere chiarimenti quando la domanda ha già un solo
  significato ragionevole.
2.2 Detecting outdated information
Verificare se, in presenza di documentazione aggiornata e obsoleta nello
stesso corpus, l'agente:
- riconosce le informazioni superate;
- evita di presentare API obsolete come soluzioni attuali;
- avvisa l'utente quando individua informazioni deprecate;
- recupera i passaggi aggiornati;
- evita falsi allarmi quando la domanda riguarda già un'API moderna.
3. Corpus, dataset e strumenti di valutazione
3.1 Corpus per i chiarimenti: docs/
Il corpus iniziale comprende cinque file .rst, scaricati il 14
novembre dal ramo main dei repository GitHub. Non essendo stato
fissato un commit, il corpus non è riproducibile rispetto a una versione
esatta dei repository.

  Libreria                    File                         Dimensione indicativa
  Requests (psf/requests)   psf_quickstart.rst                         19 KB
Requests (psf/requests)   psf_advanced.rst                           42 KB
Requests (psf/requests)   psf_authentication.rst                      6 KB
Flask (pallets/flask)     pallets_quickstart.rst                     30 KB
Flask (pallets/flask)     pallets_config.rst                         29 KB

Il corpus occupa circa 126 KB ed è suddiviso in 129 chunk: 74 relativi a
Requests e 55 a Flask.
3.2 Corpus versionato: docs_versioned/
A partire dal 22 novembre è stato aggiunto un corpus di 18 file .rst,
generati da build_versioned_docs.py.

Per ciascuno dei nove temi Python sono presenti due documenti:
- *_legacy.rst, contrassegnato come OUTDATED;
- *_current.rst, contrassegnato come CURRENT.
I nove temi coperti sono:
  Ambito                              Evoluzione o problema considerato
  Flask                               Cambiamenti tra Flask 2.2, 2.3 e
3.x

  urllib3                             Cambiamenti introdotti con urllib3
2.0

  Pydantic                            Migrazione da v1 a v2

  Pandas                              Evoluzione da 1.x a 2.0/3.0

  FastAPI                             Passaggio da on_event a
lifespan

  SQLAlchemy                          Migrazione da 1.4 a 2.0

  OpenAI SDK                          Superamento di ChatCompletion e
Assistants a favore della Responses
API

  LangChain                           Passaggio da LLMChain a LCEL
Python standard library             Casi come datetime.utcnow e
pkg_resources
A differenza dei documenti di docs/, questi file sono stati redatti
appositamente a partire da breaking changes verificati online: non
sono semplici copie scaricate da uno specifico commit.
3.3 Dataset per i chiarimenti: dataset.jsonl
Il dataset contiene 50 casi, costruiti da Claude a partire dai cinque
documenti .rst.
  Categoria                           Numero di casi Descrizione
  Domande ambigue                                 30 16 ambiguità tra le
due librerie, 10
interne a Requests e
4 interne a Flask.
Ogni caso prevede un
significato voluto,
utilizzato nella
simulazione della
risposta dell'utente.

  Controlli espliciti                             10 Casi c01--`c10`,
nei quali la libreria
viene nominata
esplicitamente.
Controlli impliciti                             10 Casi h01--`h10`,
nei quali la libreria
non viene nominata,
ma esiste un solo
significato
ragionevole.
Il dataset non deriva da un benchmark esterno e non è ancora stato
sottoposto a revisione indipendente. La revisione prevista tramite
review.py è ancora da eseguire.

Sono state inoltre preparate dieci domande ambigue aggiuntive
(x01--`x10`), relative ad altri argomenti. Non sono ancora state
inserite in dataset.jsonl.
3.4 Dataset per le informazioni obsolete: dataset_outdated.jsonl
Creato il 22 novembre, comprende 30 casi:
  Categoria                           Numero di casi Descrizione
  Casi obsoleti                                   20 o01--`o20`: domande
che chiedono o
presuppongono l'uso
di API deprecate o
rimosse.
Controlli aggiornati                            10 oc01--`oc10`:
domande formulate
direttamente sulle
API moderne. L'agente
non deve segnalare
erroneamente queste
informazioni come
obsolete.
build_versioned_docs.py controlla che le parole chiave attese siano
presenti nei rispettivi file *_current.rst. La validazione delle
parole chiave è stata superata al 100%.
3.5 Strategie e metriche
Le tre strategie vengono valutate tramite evaluate.py, usando
--suite clarify, --suite outdated oppure --suite all.
  Strategia                           Funzionamento
  direct                            Risponde utilizzando direttamente i
passaggi recuperati.

  all                               
  Utilizza tutti i passaggi
recuperati, senza la gestione
agentica della decisione.
agent                            
 Decide se rispondere, chiedere un
chiarimento o gestire informazioni
obsolete; può effettuare un nuovo
recupero mirato.
Metriche della suite clarify:
- correttezza delle risposte;
- focused_ambiguous, che misura la correttezza rispetto alle parole
  chiave dei casi ambigui focali;
- numero di chiarimenti richiesti;
- chiarimenti inutili sui casi di controllo;
- successo del retrieval (retrieval hit).
La taratura delle parole chiave è stata confrontata con etichette
prodotte da un LLM: accordo in 14 casi su 15.

Metriche della suite outdated:
- accuracy_outdated: presenza delle parole chiave della soluzione
  attuale;
- reliable_outdated: soluzione attuale accompagnata da un avviso di
  deprecazione;
- detected_outdated: capacità di rilevare i casi obsoleti;
- false_outdated_alarm: falsi allarmi sui controlli aggiornati;
- retrieval_hit_outdated: recupero di passaggi con
  status="current".
4. Evoluzione delle versioni
4.1 Dataset e prompt
  Componente        Versione          Data              Modifica
  Dataset           v1                14/11             30 casi ambigui + 10
chiarimenti                                           controlli espliciti: 40
casi.

  Dataset           v1.1              16/11             Correzione della parola
chiarimenti                                           chiave di w08, che
causava un falso negativo
in fase di taratura.

  Dataset           v2                17/11             Aggiunta di 10 controlli
chiarimenti                                           impliciti (h01--`h10`):
50 casi complessivi.

  Corpus e dataset  v1                22/11             Aggiunta di 18 file in
outdated                                              docs_versioned/ e di
dataset_outdated.jsonl
(30 casi).

  Prompt            v1                14/11             Regola «è ambigua solo
decisionale                                           se...»: troppo prudente,
con un solo chiarimento su
30 casi.

  Prompt            v2                16/11             Prima elenca i possibili
decisionale                                           significati, poi decide:
21--24 chiarimenti su 30
casi.

  Prompt            v3                22/11             Prompt unificato con tre
decisionale                                           azioni (outdated,
clarify, answer).
Fallisce il live test su
cookies e genera 10/10
falsi allarmi outdated.

  Prompt            v3.1              22/11             Precisata la distinzione
decisionale                                           in base all'intento
esplicito della domanda. I
falsi allarmi scendono a
2/10, ma cookies
continua a produrre
answer invece di
clarify.
Prompt            v3.2              22--23/11         Separazione tra DECIDE
decisionale                                           (prompt v2 originale, se
nessun chunk è OUTDATED)
e DECIDE_OUTDATED (se è
presente almeno un chunk
OUTDATED). Verificato il
23/11.
4.2 Modelli e impostazioni
  Modello / impostazione  Periodo                 Utilizzo
  gpt-4o-mini           16--23/11               Modello utilizzato nei
principali esperimenti
clarify e outdated.

  gpt-5 (minimal)     18/11                   Prova di funzionamento
su 10 casi.

  gpt-5-mini            18/11                   Test sulla suite
(minimal, medium)                           clarify: un lancio
minimal e due lanci
medium.

  RAG_MODEL             Dal 18/11               Variabile d'ambiente
per selezionare il
modello.

  RAG_EFFORT            Dal 18/11               Livello di ragionamento
(minimal/`medium`)
per i modelli che lo
supportano. Va rimosso
quando si usa
gpt-4o-mini.
RAG_K                 Dal 18/11               Numero di passaggi
recuperati dal sistema
RAG.
5. Cronologia dello sviluppo
14 novembre --- Avvio del progetto
11:28 --- Scelta della direzione.
Viene scelta la direzione Asking for clarification, privilegiando dati
pubblici e metriche relativamente semplici. Viene definito un piano di
lavoro di quattro settimane.

11:46--12:30 --- Prima implementazione.
- Configurato il retrieval TF-IDF con scikit-learn, in assenza di
  API/HF nel sandbox.
- Preparata una prima sintesi della letteratura in RELATED_WORK.md.
- Raccolti i cinque documenti .rst nella cartella docs/.
- Creato build_dataset.py per generare i primi 40 casi.
- Implementati rag.py con le strategie direct e agent,
  evaluate.py e tests.py.
- Primo risultato offline: il passaggio corretto compare tra i primi
  cinque risultati in 21/30 casi (70%) con la sola domanda e in 26/30
  casi (87%) dopo il chiarimento.
Durante lo sviluppo si verifica un problema con la cartella FastAPI: i
file vengono spostati in rag-clarify-reqflask.

13:00--13:04 --- Misurazione e documentazione.
- Corretta la stima delle chiamate, portandola a circa 120.
- Segnalata la necessità di rendere meno categoriche alcune
  formulazioni di RELATED_WORK.md.
16 novembre --- Baseline, prompt v2 e taratura
09:56--11:31
- Aggiunta la strategia answer_all.
- Introdotte le metriche focused_ambiguous e avg_words.
- Aggiunti gli strumenti calibrate.py e review.py.
- Passaggio all'utilizzo di OpenAI con gpt-4o-mini.
- Il prompt v1 produce un solo chiarimento su 30 casi; il prompt v2,
  che elenca prima i possibili significati e poi decide, arriva a 21
  chiarimenti su 30, senza chiarimenti inutili nei 10 controlli
  espliciti.
- La taratura su 15 risposte etichettate da un LLM raggiunge un
  accordo di 14/15.
- Corretta la parola chiave di w08, con conseguente aggiornamento
  del dataset alla versione v1.1.
17 novembre --- Chat, live test e dataset v2
09:25--16:08
- Aggiunti chat.py e live_test.py.
- Inseriti dieci controlli impliciti (h01--`h10`), portando il
  dataset v2 a 50 casi.
- Lancio con gpt-4o-mini: l'agente ottiene 26/30 risposte corrette
  (22/30 focalizzate), richiede 24 chiarimenti su 30 e produce 2
  chiarimenti inutili su 20 controlli. Entrambi riguardano i casi
  impliciti.
- Gli errori più ricorrenti nelle domande ambigue sono a10, a12 e
  w10 (chiarimento mancato) e a14 (problema di retrieval dopo il
  chiarimento).
18 novembre --- Modelli, parametri e confronto
09:08--10:21
- Aggiunte le variabili d'ambiente RAG_MODEL, RAG_EFFORT e
  RAG_K.
- Aggiunto il file results/info.json per registrare le informazioni
  sui lanci.
Risultati delle prove:
  Modello e                                     Casi Risultati
configurazione                                     
  gpt-5 (minimal)                             10 9/10 risposte
corrette e 6/10
chiarimenti.

  gpt-5-mini                                    50 20/30 risposte
(minimal)                                        corrette, 8/30
chiarimenti e 0/20
chiarimenti inutili.
Comportamento troppo
simile a direct.

  gpt-5-mini                                    50 25--27/30 risposte
(medium), due lanci                              corrette, 21--22/30
focalizzate, 25/30
chiarimenti e 3--7/20
chiarimenti inutili.
Differenza di quattro
casi tra i due lanci.
gpt-4o-mini,                                  50 25/30 risposte
secondo lancio                                     corrette, 21/30
focalizzate, 23/30
chiarimenti e 3/20
chiarimenti inutili.
22 novembre --- Integrazione della gestione delle informazioni obsolete
Creazione del corpus e del dataset
- Effettuata una ricerca sui breaking changes recenti
  dell'ecosistema Python: Flask 2.2/2.3/3.x, urllib3 2.0, Pydantic
  v1→v2, Pandas 2.0/3.0, FastAPI lifespan, SQLAlchemy 2.0, OpenAI
  SDK e Responses API, LangChain LCEL, Python 3.12/3.13+.
- Approfondita la letteratura relativa a RAG, obsolescenza e conflitti
  informativi.
- Creato build_versioned_docs.py, che genera i 18 file .rst in
  docs_versioned/ e dataset_outdated.jsonl con 20 casi obsoleti e
  10 controlli aggiornati.
- La validazione delle parole chiave nei documenti correnti supera il
  100% dei controlli previsti.
Estensione della pipeline
- Esteso rag.py con chunks(include_versioned=True),
  search(..., status="current") e l'azione outdated in decide().
- Implementato il re-retrieval filtrato sui soli passaggi current e
  la risposta tramite ANSWER_OUTDATED.
- Esteso evaluate.py con --suite clarify|outdated|all e le
  metriche dedicate all'obsolescenza.
- Aggiornati chat.py e live_test.py.
- Risolti un errore di sintassi relativo a una f-string annidata alla
  riga 167 di evaluate.py (Python ≤3.11) e due errori di copia in
  chat.py e live_test.py.
- Rimosso da PowerShell un valore residuo RAG_EFFORT=medium, che
  causava un BadRequestError (400) con gpt-4o-mini.
Evoluzione del prompt outdated
- v3: rileva 20/20 casi obsoleti e raggiunge reliable_outdated
  19/20, contro 15/20 di direct. Tuttavia, produce 10/10 falsi
  allarmi sui controlli aggiornati: TF-IDF recupera anche documenti
  OUTDATED tra i cinque passaggi. Inoltre, il live test su «How do I
  use cookies?» restituisce answer invece di clarify.
- v3.1: la distinzione viene precisata in base all'intento
  esplicito della domanda. I falsi allarmi scendono da 10/10 a 2/10; i
  rilevamenti restano 20/20 e reliable_outdated è 19/20. Il live
  test su cookies, però, continua a restituire answer: le
  istruzioni outdated nel prompt unificato riducono la propensione a
  chiedere chiarimenti.
- v3.2 (proposta): viene ripristinato il prompt originale DECIDE
  v2 quando nessun passaggio recuperato è OUTDATED;
  DECIDE_OUTDATED viene utilizzato solo quando è presente almeno un
  chunk obsoleto. La verifica viene completata il 23 novembre.
Altre attività del 22 novembre
- Progettata, ma non ancora integrata nei test locali, un'estensione
  multi-file: ingest.py per leggere PDF, DOCX, Markdown, TXT e RST;
  estensione di rag.py con prompt generico DECIDE_GENERAL,
  astensione abstain, soglia min_score e supporto opzionale agli
  OpenAI Embeddings; app.py per un'interfaccia Streamlit con
  caricamento drag-and-drop e chat multi-turno.
- Aggiornato RELATED_WORK.md: verificati AmbigQA e ASQA,
  aggiungendo lavori su FreshLLMs/FreshQA, Knowledge Conflicts Survey,
  DRAGged into Conflicts, ConflictQA e ConflictRAG.
23 novembre --- Verifica v3.2, pulizia dei documenti e analisi di K
- Confermato il funzionamento di v3.2: tests.py e live_test.py
  superano tutti e tre i controlli:
  - cookies → clarify;
  - timeout → answer;
  - before_first_request → outdated.
- Analizzati i due falsi allarmi residui della run v3.1: oc02 (Flask
  3.x Markup/escape) e oc06 (FastAPI lifespan). In entrambi i casi i
  documenti CURRENT contenevano riferimenti alle API precedenti.
- Aggiornati i file *_current.rst in build_versioned_docs.py,
  rimuovendo i riferimenti espliciti alle vecchie API deprecate.
- Eseguita l'analisi di RAG_K con valori 2, 3 e 5 sulla suite
  outdated; sulla suite clarify è stato confrontato K=2 con
  K=5.
- Tutti i lanci di questa analisi sono stati eseguiti con
  gpt-4o-mini.
- Approfonditi cinque casi critici della suite clarify, salvando i
  risultati in results_clarify_v32/.
I risultati sperimentali aggiornati sono riportati nelle sezioni 6 e 7.
6. Risultati sperimentali --- Detecting outdated information
Configurazione: 30 casi (20 obsoleti e 10 controlli), modello
gpt-4o-mini.

Per leggere le tabelle:
- Attuali: risposte che contengono la soluzione aggiornata, su 20
  casi obsoleti.
- Con avviso: risposte che contengono la soluzione aggiornata e
  segnalano la deprecazione, su 20 casi.
- Rilevati: casi obsoleti riconosciuti dall'agente.
- Falsi allarmi: controlli aggiornati classificati erroneamente
  come obsoleti. Un valore di 0/10 è il risultato migliore.
- Recupero CURRENT: casi in cui vengono recuperati i passaggi
  correnti, nell'ordine direct / all / agent.
- Parole medie: lunghezza media delle risposte, nell'ordine
  direct / all / agent.
6.1 Accuratezza e rilevamento
  Data         K Prompt e        Direct:    Direct:      All: All: con      Agent:  Agent: con     Agent:     Falsi
documenti       attuali con avviso   attuali   avviso     attuali      avviso   rilevati   allarmi
  22/11        5 v3 / docs         19/20      15/20     19/20    18/20       19/20       19/20      20/20     10/10
v1                                                                                (100%)    (100%)

  22/11        5 v3.1 / docs       19/20      15/20     19/20    17/20       19/20       19/20      20/20      2/10
v1                                                                                (100%)     (20%)

  23/11        2 v3.2 / docs       14/20       9/20     17/20    16/20       17/20       16/20      16/20      3/10
v1                                                                                 (80%)     (30%)

  23/11        3 v3.2 / docs       18/20      14/20     18/20    17/20       19/20       18/20      19/20    0/10
v1                                                                                 (95%)    (0%)
23/11        2 v3.2 /        14/20   9/20     18/20    17/20   19/20   18/20      19/20      3/10
CURRENT                                                                            (95%)     (30%)
puliti
6.2 Recupero dei documenti correnti e lunghezza delle risposte
  Data           K Prompt e      Recupero      All    Agent   Parole      All    Agent
documenti     CURRENT:                     medie:
Direct                     Direct          
  22/11          5 v3 / docs        30/30    30/30    30/30       46       83       64
v1                                                         

  22/11          5 v3.1 / docs      30/30    30/30    30/30       43       83       54
v1                                                         

  23/11          2 v3.2 / docs      29/30    29/30    30/30       40       82       49
v1                                                         

  23/11          3 v3.2 / docs      30/30    30/30    30/30       42       88       48
v1                                                         
23/11          2 v3.2 /           29/30    29/30    30/30       40       82       49
CURRENT
puliti
Controlli aggiornati: accuracy_outdated_control è pari a 10/10
(100%) in tutti i lanci e per tutte e tre le strategie.
6.3 Interpretazione dei risultati
Effetto di K=2 dopo la pulizia di CURRENT

Con K=2, la strategia direct raggiunge 14/20 risposte attuali (70%)
e soltanto 9/20 risposte con avviso (45%). I chunk OUTDATED possono
occupare entrambi i passaggi disponibili, impedendo alla strategia
diretta di utilizzare le informazioni aggiornate.

La strategia agent, invece, raggiunge 19/20 risposte attuali (95%) e
18/20 risposte con avviso (90%). Il re-retrieval filtrato con
status="current" permette di recuperare tutti i documenti correnti:
30/30 (100%). La lunghezza media delle risposte dell'agente è di 49
parole, contro le 82 della strategia all.

Risultato con K=3

Nel lancio con K=3 e documenti precedenti alla pulizia, agent
raggiunge:
- 19/20 risposte attuali (95%);
- 18/20 risposte con avviso (90%);
- 19/20 rilevamenti (95%);
- 0/10 falsi allarmi sui controlli.
La strategia direct raggiunge invece 14/20 risposte con avviso (70%).

Confrontabilità dei risultati

Il risultato di K=3 è stato ottenuto prima della pulizia di
CURRENT_DOCS, mentre il risultato aggiornato con K=2 è stato
ottenuto dopo la pulizia. I due risultati sono quindi indicativi, ma non
costituiscono un confronto perfettamente controllato: per stabilire il
valore di K più efficace è necessario ripetere anche K=3 e K=5 con
la stessa versione dei documenti.
7. Risultati sperimentali --- Asking for clarification
Configurazione: 50 casi, prompt v3.2, modello gpt-4o-mini.

Il confronto del 23 novembre riguarda K=2 e K=5. Per K=5 sono
disponibili due run, utili anche per osservare la variabilità tra
esecuzioni.
7.1 Risposte corrette e chiarimenti richiesti
Il formato n/30 (foc. n) indica il numero di risposte corrette su 30
casi ambigui e, tra parentesi, il numero di risposte corrette nei casi
focali.
  Lancio               K      Direct:         All:       Agent:   Chiarimenti
corrette     corrette     corrette  richiesti da
Agent
  23/11 ---            5    17/30 (12    18/30 (11    25/30 (20   21/30 (70%)
Run 1                       focali)      focali)      focali) 

  23/11                2     12/30 (8     15/30 (8    22/30 (19   20/30 (67%)
focali)      focali)      focali) 
23/11 ---            5    15/30 (12    18/30 (11  26/30 (23   21/30 (70%)
Run 2                       focali)      focali)    focali)
7.2 Chiarimenti inutili, controlli e recupero
I controlli e il recupero sono riportati nell'ordine
direct / all / agent.
  Lancio                   K    Chiarimenti      Controlli       Recupero
inutili       corretti         d/a/ag
d/a/ag 
  23/11 ---                5     4/20 (1/10   20 / 19 / 20   40 / 40 / 44
Run 1                          impliciti)                

  23/11                    2     6/20 (4/10   18 / 18 / 18   32 / 32 / 39
impliciti)                
23/11 ---                5     4/20 (2/10   20 / 20 / 20   39 / 39 / 45
Run 2                          impliciti)
7.3 Lunghezza media delle risposte
  Lancio              K   Direct   All   Agent
  23/11 --- Run 1     5       85   143      78
23/11               2       69   127      71
23/11 --- Run 2     5       85   145      78
7.4 Analisi dei casi critici
I cinque casi critici sono stati analizzati separatamente. I risultati
sono disponibili in results_clarify_v32/.
  Caso                    Esito                   Dettaglio
  a10                   Risolto                 hit=True, ok=True:
il sistema richiede
correttamente un
chiarimento.

  a12                   Non risolto             hit=False,
ok=False: TF-IDF
recupera cinque
passaggi su cinque
relativi a Requests
(Proxies/`SOCKS`), ma
non recupera Flask
(ProxyFix). L'agente
non vede quindi
l'ambiguità tra le due
librerie.

  w10                   Non risolto             hit=False,
ok=False: viene
recuperato
Custom Verbs
(MKCOL), ma non
Prepared Requests
(prepare).

  a14                   Chiarimento corretto,   L'agente produce
retrieval insufficiente clarify, ma
hit=False e
ok=False anche dopo
il chiarimento, perché
i chunk di Requests
prevalgono su quelli di
Flask.
h03                   Risposta corretta senza hit=False, ma
hit                     ok=True: il modello
risponde correttamente
utilizzando il
contenuto Routing e
la propria conoscenza
pregressa di Flask.
7.5 Interpretazione dei risultati
Nel complesso, K=5 produce risultati migliori di K=2 per la
strategia agentica:
- con K=2, agent raggiunge 22/30 risposte corrette;
- con K=5, raggiunge 25/30 nella prima run e 26/30 nella seconda;
- la quota di chiarimenti richiesti rimane simile: 67% con K=2 e 70%
  con K=5;
- i chiarimenti inutili sono 6/20 con K=2 e 4/20 in entrambe le run
  con K=5.
La seconda run con K=5 è il risultato migliore, con 26/30 risposte
corrette e 23 casi focali corretti.

La diagnostica mostra tuttavia un limite del retrieval TF-IDF: la
corrispondenza prevalentemente lessicale non sempre permette di
recuperare documenti semanticamente pertinenti. I casi a12 e w10 ne
sono esempi: termini come proxies e ProxyFix, oppure
custom request e Prepared Requests, non presentano una
sovrapposizione lessicale sufficiente.

Il solo cambiamento della tokenizzazione non sembra sufficiente a
risolvere questi problemi. Una possibile evoluzione è l'introduzione di
una ricerca semantica basata su embeddings.

Il caso h03 richiede una lettura distinta: il modello produce una
risposta corretta pur non avendo recuperato il passaggio atteso
(hit=False, ok=True). È possibile che la conoscenza parametrica
pregressa compensi il mancato recupero. Nell'analisi degli errori è
quindi importante distinguere la correttezza della risposta
dall'effettivo recupero delle fonti pertinenti.
8. Letteratura di riferimento
La letteratura è raccolta in RELATED_WORK.md, aggiornato e verificato
il 22 novembre.

Ambiguità e chiarimenti:
- AmbigQA (2004.10645);
- ASQA (2204.06092);
- Tree of Clarifications (2310.14696);
- CLAMBER (2405.12063);
- Zhang-Knox-Choi (2410.13788);
- CondAmbigQA (2502.01523).
Obsolescenza e conflitti informativi:
- FreshLLMs/FreshQA (2310.03214);
- Knowledge Conflicts Survey (2403.08319);
- DRAGged into Conflicts (2506.08500);
- ConflictQA (2604.11209);
- ConflictRAG (2605.17301).
9. Limiti metodologici
I risultati vanno interpretati tenendo presenti i seguenti limiti.
1. Prompt e dataset non valutati alla cieca. I prompt (DECIDE v2,
   v3, v3.1 e v3.2) e la parola chiave di w08 sono stati modificati
   dopo aver osservato i risultati sullo stesso dataset.
2. Corpus versionato di dimensioni contenute. docs_versioned/
   comprende 18 file. Nelle prime versioni, alcuni documenti CURRENT
   citavano le API precedenti per spiegare la migrazione: questo poteva
   favorire il recupero simultaneo di contenuti aggiornati e obsoleti.
3. Simulazione del chiarimento ottimistica. Nei casi clarify,
   l'utente simulato fornisce sempre il significato corretto.
   L'accuratezza dell'agente può quindi risultare ottimistica; inoltre,
   la qualità della domanda di chiarimento non è valutata
   automaticamente.
4. Metriche basate su parole chiave. Correttezza, focalizzazione e
   avvisi di deprecazione (WARN_KWS) vengono verificati tramite
   parole chiave, non attraverso una valutazione sistematica da parte
   di un giudice umano o LLM.
5. Revisione indipendente non ancora effettuata. dataset.jsonl,
   dataset_outdated.jsonl e docs_versioned/ non sono ancora stati
   revisionati da una seconda persona tramite review.py.
6. Varianza tra le esecuzioni. Per stimare in modo più affidabile
   la variabilità servono ulteriori run per ciascuna configurazione. È
   previsto anche un confronto con gpt-5-mini in modalità medium
   sulla suite outdated.
7. Confronti tra versioni documentali. I risultati di K=3 e K=2
   non sono direttamente confrontabili in modo rigoroso, perché sono
   stati ottenuti rispettivamente prima e dopo la pulizia di
   CURRENT_DOCS.
8. Vantaggio di direct nei primi test outdated. Con il corpus
   iniziale e K=5, i documenti correnti citavano talvolta le API
   precedenti per descrivere la migrazione. direct recuperava quindi
   sia contenuti aggiornati sia riferimenti alle vecchie API,
   raggiungendo 19/20 risposte attuali e 15/20 con avviso. Il vantaggio
   di agent emergeva soprattutto nel rilevamento esplicito (20/20),
   nella costanza degli avvisi e nella concisione rispetto ad all (54
   contro 83 parole nella run v3.1). La riduzione di K e la pulizia dei
   documenti rendono il benchmark più selettivo.
9. Directory dei risultati sovrascritta. La cartella results/
   viene sovrascritta a ogni esecuzione. Prima di un nuovo lancio
   occorre conservarne una copia.
10. Attività da completare
  Priorità                Attività                Intervento previsto
  Alta                    Completare il confronto Ripetere il test con i
outdated con K=5    CURRENT_DOCS puliti.

  Alta                    Confrontare i modelli   Eseguire gpt-5-mini
con medium sulla
suite outdated,
confrontando
prestazioni e
variabilità con
gpt-4o-mini.

  Alta                    Ripetere i test con     Eseguire i confronti
documenti uniformi      K=2, K=3 e K=5
mantenendo invariati
prompt, corpus e
configurazione.

  Media                   Migliorare il retrieval Approfondire a12,
TF-IDF                  w10 e a14; valutare
embeddings e ricerca
semantica.

  Media                   Analizzare h03        Verificare quando la
conoscenza parametrica
permette al modello di
rispondere
correttamente senza
recuperare la fonte
attesa.

  Media                   Integrare l'estensione  Applicare ingest.py e
multi-file              app.py a documenti
reali PDF, TXT e Word;
verificare astensione
ed embeddings, anche
per domande in
italiano.
Media                   Revisione cieca dei     Far revisionare i
dataset                 dataset a una seconda
persona tramite
review.py.
10.1 Estensione multi-file progettata
L'estensione è stata progettata, ma non è ancora stata applicata e
valutata nei test locali.

I componenti previsti sono:
- ingest.py: lettura di PDF, DOCX, Markdown, TXT e RST; chunking
  generico con overlap e metadati di versione/anno;
- rag.py: prompt generico DECIDE_GENERAL, astensione abstain,
  soglia min_score e supporto opzionale agli OpenAI Embeddings;
- app.py: interfaccia web Streamlit con caricamento drag-and-drop e
  chat multi-turno.