"""app.py: interfaccia web Streamlit per applicare l'agente RAG a documenti reali multi-file.
Avvio: streamlit run app.py"""
import hashlib
import streamlit as st

import ingest, rag

st.set_page_config(page_title="Multi-file & Semantic Search", layout="wide")
st.title("Assistente RAG")
st.caption("Carica documenti reali (.pdf, .docx, .md, .txt, .rst) su qualsiasi argomento. Scegli tra ricerca lessicale (TF-IDF), semantica (Embeddings) o ibrida.")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_q" not in st.session_state:
    st.session_state.pending_q = None
if "index_cache" not in st.session_state:
    st.session_state.index_cache = (None, None)

with st.sidebar:
    st.header("1. Documenti reali")
    uploaded = st.file_uploader(
        "Carica PDF, Word (.docx), Markdown, TXT, CSV o RST",
        type=[e.lstrip(".") for e in ingest.SUPPORTED_EXTS],
        accept_multiple_files=True,
    )

    file_items = []
    if uploaded:
        st.subheader("Metadati per file")
        for f in uploaded:
            with st.expander(f"{f.name}", expanded=False):
                topic = st.text_input("Argomento / Etichetta", value=f.name.rsplit(".", 1)[0], key=f"topic_{f.name}")
                status_label = st.selectbox("Stato", ["Aggiornato (current)", "Obsoleto (outdated)"], key=f"status_{f.name}")
                year = st.text_input("Anno o versione (opzionale)", value="", placeholder="es. 2025", key=f"year_{f.name}")
                file_items.append(dict(
                    name=f.name, data=f.getvalue(), topic=topic,
                    status="outdated" if "Obsoleto" in status_label else "current", year=year,
                ))

    include_builtin = st.checkbox("Includi docs di esempio (requests/Flask)", value=not bool(uploaded))
    include_versioned = st.checkbox("Includi esempi versionati (obsoleti vs attuali)", value=False)

    st.header("2. Motore e Retrieval")
    mock_mode = st.checkbox("Modalità Mock (offline, nessuna chiamata API)", value=False)
    retriever = st.radio(
        "Strategia di recupero",
        options=["tfidf", "embed", "hybrid"],
        index=1 if (rag.OPENAI and not mock_mode) else 0,
        format_func=lambda x: {"tfidf": "TF-IDF (lessicale)", "embed": "Embeddings (semantico)", "hybrid": "Hybrid (0.65 sem + 0.35 lex)"}[x],
        disabled=mock_mode,
    )
    k = st.slider("Passaggi recuperati (k)", min_value=2, max_value=10, value=5)
    default_thresh = 0.22 if retriever == "embed" else (0.16 if retriever == "hybrid" else 0.03)
    min_score = st.slider(
        "Soglia minima pertinenza (astensione)",
        min_value=0.0, max_value=0.50, value=default_thresh, step=0.01,
        help="Sotto questa soglia l'agente si astiene senza inventare risposte.",
    )

    if st.button("Nuova chat"):
        st.session_state.messages = []
        st.session_state.pending_q = None
        st.rerun()

rag.MOCK = mock_mode

sig_hasher = hashlib.md5()
for it in file_items:
    sig_hasher.update(f"{it['name']}|{len(it['data'])}|{it['topic']}|{it['status']}|{it['year']}".encode())
sig_hasher.update(f"{include_builtin}|{include_versioned}|{retriever}|{mock_mode}".encode())
sig = sig_hasher.hexdigest()

if st.session_state.index_cache[0] != sig:
    with st.spinner("Estrazione testo e indicizzazione..."):
        try:
            custom_chunks = ingest.load_uploaded_items(file_items) if file_items else []
            idx = rag.Index(
                include_versioned=include_versioned,
                include_builtin=include_builtin,
                custom_chunks=custom_chunks,
                retriever=retriever,
                min_score=min_score,
            )
            st.session_state.index_cache = (sig, idx)
        except Exception as exc:
            st.error(f"Errore durante l'indicizzazione: {exc}")
            st.stop()
else:
    idx = st.session_state.index_cache[1]
    idx.min_score = min_score

st.sidebar.success(f"Blocchi indicizzati: {len(idx.c)} | Retriever: {idx.retriever}")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg.get("notice"):
            st.warning(msg["notice"])
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander("Fonti e punteggi"):
                for chunk, score in msg["sources"]:
                    st.markdown(f"**{chunk['file']}** (`{chunk['lib']}` | `{chunk['status']}`) — score: `{score:.3f}`")
                    st.caption(chunk["text"][:450] + ("..." if len(chunk["text"]) > 450 else ""))

prompt = st.chat_input("Fai una domanda sui documenti caricati...")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        if not idx.c:
            ans = "Nessun documento indicizzato. Carica almeno un file nella barra laterale."
            st.markdown(ans)
            st.session_state.messages.append({"role": "assistant", "content": ans})
        elif st.session_state.pending_q:
            full_q = f"{st.session_state.pending_q} {prompt}".strip()
            st.session_state.pending_q = None
            with st.spinner("Ricerca mirata e generazione risposta..."):
                scored = idx.search_with_scores(full_q, k=k)
                ans = rag.generate(full_q, [c for c, _ in scored], system=rag.SYSTEM_GENERAL)
            st.markdown(ans)
            with st.expander("Fonti e punteggi"):
                for chunk, score in scored:
                    st.markdown(f"**{chunk['file']}** (`{chunk['lib']}` | `{chunk['status']}`) — score: `{score:.3f}`")
                    st.caption(chunk["text"][:450] + ("..." if len(chunk["text"]) > 450 else ""))
            st.session_state.messages.append({"role": "assistant", "content": ans, "sources": scored})
        else:
            with st.spinner("Ricerca e valutazione affidabilità..."):
                scored = idx.search_with_scores(prompt, k=k)
                top_score = scored[0][1] if scored else 0.0
                if not scored or top_score <= min_score:
                    ans = f"Non ho trovato passaggi abbastanza pertinenti nei documenti caricati (score massimo: {top_score:.3f})."
                    st.markdown(ans)
                    st.session_state.messages.append({"role": "assistant", "content": ans, "sources": scored})
                else:
                    ps = [c for c, _ in scored]
                    d = rag.decide(prompt, ps, general=True)
                    action = d["action"]

                    if action == "clarify":
                        q_clar = d.get("clarifying_question") or "La domanda ha più interpretazioni: quale intendi?"
                        st.session_state.pending_q = prompt
                        ans = f"**Chiarimento necessario:** {q_clar}"
                        st.markdown(ans)
                        st.session_state.messages.append({"role": "assistant", "content": ans, "sources": scored})

                    elif action == "outdated":
                        reason = d.get("outdated_reason") or "Documento obsoleto in conflitto con uno più recente."
                        notice = f"Informazione obsoleta rilevata: {reason}"
                        st.warning(notice)
                        scored_cur = idx.search_with_scores(prompt, k=k, status="current")
                        ps_cur = [c for c, _ in scored_cur] if scored_cur else ps
                        ans = rag.generate_outdated(prompt, ps_cur, reason, system=rag.SYSTEM_GENERAL)
                        st.markdown(ans)
                        show_src = scored_cur or scored
                        with st.expander("Fonti aggiornate usate"):
                            for chunk, score in show_src:
                                st.markdown(f"**{chunk['file']}** (`{chunk['lib']}` | `{chunk['status']}`) — score: `{score:.3f}`")
                                st.caption(chunk["text"][:450] + ("..." if len(chunk["text"]) > 450 else ""))
                        st.session_state.messages.append({"role": "assistant", "content": ans, "notice": notice, "sources": show_src})

                    elif action == "abstain":
                        ans = "I documenti caricati non contengono informazioni sufficienti per rispondere."
                        st.markdown(ans)
                        st.session_state.messages.append({"role": "assistant", "content": ans, "sources": scored})

                    else:
                        ans = rag.generate(prompt, ps, system=rag.SYSTEM_GENERAL)
                        st.markdown(ans)
                        with st.expander("Fonti e punteggi"):
                            for chunk, score in scored:
                                st.markdown(f"**{chunk['file']}** (`{chunk['lib']}` | `{chunk['status']}`) — score: `{score:.3f}`")
                                st.caption(chunk["text"][:450] + ("..." if len(chunk["text"]) > 450 else ""))
                        st.session_state.messages.append({"role": "assistant", "content": ans, "sources": scored})