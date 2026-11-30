# Revisione del dataset (circa 10 minuti)

Contesto: ogni domanda è rivolta a un assistente che consulta solo la documentazione di `requests` (libreria HTTP per Python) e di `Flask` (framework web per Python). Chi chiede non sempre nomina la libreria.

Per ognuna delle 40 righe di `review_sheet.csv`:

1. Colonna `ambiguous (y/n)`: scrivi `y` se la domanda può voler dire due o più cose diverse, che avrebbero risposte diverse nella documentazione. Scrivi `n` se ha un solo significato ragionevole.
2. Colonna `readings you see (free text)`: se hai scritto `y`, elenca in poche parole i significati che vedi.

Rispondi d'istinto. Non cercare nei documenti e non aprire gli altri file del progetto. Restituisci il CSV compilato.
