"""ingest.py: lettura di file reali (.pdf, .docx, .md, .txt, .rst, .csv) e taglio in chunk con metadati."""
import glob, io, os, re

SUPPORTED_EXTS = (".txt", ".md", ".rst", ".csv", ".pdf", ".docx")
HEAD_RST = re.compile(r"^([=\-~^\"`#*])\1{2,}$")


def extract_text(raw_bytes, filename):
    """Estrae il testo da byte di file di formato diverso."""
    ext = os.path.splitext(filename)[1].lower()

    if ext in (".txt", ".md", ".rst", ".csv", ".log"):
        return raw_bytes.decode("utf-8", errors="replace")

    if ext == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as e:
            raise RuntimeError("Per leggere i PDF installa pypdf: pip install pypdf") from e
        reader = PdfReader(io.BytesIO(raw_bytes))
        pages = []
        for idx, page in enumerate(reader.pages, 1):
            txt = (page.extract_text() or "").strip()
            if txt:
                pages.append(f"[Pagina {idx}]\n{txt}")
        if not pages:
            raise RuntimeError(f"Nessun testo estraibile da '{filename}' (PDF vuoto o scansionato senza OCR).")
        return "\n\n".join(pages)

    if ext == ".docx":
        try:
            import docx
        except ImportError as e:
            raise RuntimeError("Per leggere file .docx installa python-docx: pip install python-docx") from e
        doc = docx.Document(io.BytesIO(raw_bytes))
        return "\n\n".join(p.text for p in doc.paragraphs if p.text.strip())

    raise RuntimeError(f"Formato non supportato: {ext}")


def _window_split(text, max_chars=1200, overlap=200):
    """Taglia testi lunghi senza a-capo doppi mantenendo overlap tra blocchi consecutivi."""
    out, start, n = [], 0, len(text)
    overlap = min(overlap, max_chars // 2)
    while start < n:
        end = min(n, start + max_chars)
        if end < n:
            cut = text.rfind("\n", start + max_chars // 2, end)
            if cut == -1:
                cut = text.rfind(" ", start + max_chars // 2, end)
            if cut > start:
                end = cut
        piece = text[start:end].strip()
        if piece:
            out.append(piece)
        if end >= n:
            break
        start = max(start + 1, end - overlap)
    return out


def split_paragraphs(body, max_chars=1200, overlap=200):
    """Raggruppa paragrafi fino a max_chars con leggera sovrapposizione ai bordi."""
    parts, cur = [], ""
    for para in re.split(r"\n\s*\n", body):
        para = para.strip()
        if not para:
            continue
        if len(para) > max_chars:
            if cur:
                parts.append(cur.strip())
                cur = ""
            parts.extend(_window_split(para, max_chars=max_chars, overlap=overlap))
        elif cur and len(cur) + len(para) + 2 > max_chars:
            parts.append(cur.strip())
            tail = cur[-overlap:].strip() if overlap else ""
            cur = (tail + "\n\n" + para).strip() if tail else para
        else:
            cur = (cur + "\n\n" + para).strip() if cur else para
    if cur.strip():
        parts.append(cur.strip())
    return parts


def split_sections_rst(text):
    lines, out, title, buf = text.split("\n"), [], "", []
    for i, line in enumerate(lines):
        if i and HEAD_RST.match(line) and lines[i - 1].strip() and not HEAD_RST.match(lines[i - 1]):
            buf.pop()
            out.append((title, "\n".join(buf)))
            title, buf = lines[i - 1].strip(), []
        else:
            buf.append(line)
    out.append((title, "\n".join(buf)))
    return [(t, b.strip()) for t, b in out if b.strip()]


def split_sections_markdown(text):
    sections, title, buf = [], "Introduzione", []
    for line in text.splitlines():
        if re.match(r"^#{1,4}\s+\S", line):
            body = "\n".join(buf).strip()
            if body:
                sections.append((title, body))
            title = line.lstrip("#").strip()
            buf = []
        else:
            buf.append(line)
    body = "\n".join(buf).strip()
    if body:
        sections.append((title, body))
    return sections or [("", text.strip())]


def chunk_document(raw_bytes, filename, topic="", status="current", year="", max_chars=1200, overlap=200):
    """Converte un file in chunk pronti per rag.Index."""
    text = extract_text(raw_bytes, filename)
    ext = os.path.splitext(filename)[1].lower()
    base = os.path.splitext(os.path.basename(filename))[0]
    lib = (topic or base).strip()
    state_label = "OUTDATED" if status == "outdated" else "CURRENT"
    tag = f"{lib} | {state_label} ({year.strip()})" if year and year.strip() else f"{lib} | {state_label}"

    if ext == ".rst":
        secs = split_sections_rst(text)
    elif ext == ".md":
        secs = split_sections_markdown(text)
    else:
        secs = [(base, text)]

    chunks = []
    for title, body in secs:
        sec_title = title or base
        for piece in split_paragraphs(body, max_chars=max_chars, overlap=overlap):
            if piece.count("..") >= 5 and piece.count(".") > len(piece) * 0.20:
                continue
            chunks.append(dict(
                lib=lib, file=filename, title=sec_title,
                status=status, year=year.strip(),
                text=f"[{tag}] {sec_title}\n{piece}",
            ))
    return chunks


def load_uploaded_items(items):
    """items: lista di {name, data, topic, status, year}."""
    out = []
    for it in items:
        out.extend(chunk_document(
            raw_bytes=it["data"], filename=it["name"],
            topic=it.get("topic", ""), status=it.get("status", "current"), year=it.get("year", ""),
        ))
    return out


def load_folder(folder):
    """Legge tutti i file supportati da una cartella locale (es. 'uploads')."""
    out = []
    if not os.path.isdir(folder):
        return out
    for path in sorted(glob.glob(os.path.join(folder, "*"))):
        ext = os.path.splitext(path)[1].lower()
        if os.path.isfile(path) and ext in SUPPORTED_EXTS:
            name = os.path.basename(path)
            status = "outdated" if "outdated" in name.lower() or "old" in name.lower() else "current"
            with open(path, "rb") as f:
                out.extend(chunk_document(f.read(), name, status=status))
    return out