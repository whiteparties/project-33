"""ingest.py: lettura file reali (.pdf, .docx, .md, .txt, .rst, .csv), chunking e rilevamento automatico versioni."""
import glob, io, os, re

SUPPORTED_EXTS = (".txt", ".md", ".rst", ".csv", ".pdf", ".docx")
HEAD_RST = re.compile(r"^([=\-~^\"`#*])\1{2,}$")
LEGACY_WORDS = ("old", "legacy", "outdated", "deprecated", "obsolete", "vecchio", "obsoleto")


def _pdf_meta_year(raw_bytes):
    try:
        from pypdf import PdfReader
        meta = PdfReader(io.BytesIO(raw_bytes)).metadata or {}
        for k in ("/CreationDate", "/ModDate"):
            m = re.search(r"(199\d|20[0-3]\d)", str(meta.get(k, "")))
            if m:
                return int(m.group(1))
    except Exception:
        pass
    return 0


def extract_text(raw_bytes, filename):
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


def _clean_for_tokens(s):
    return re.sub(r"[_\-]+", " ", s.lower())


def _group_key(name):
    s = _clean_for_tokens(os.path.splitext(os.path.basename(name))[0])
    s = re.sub(r"\b(199\d|20[0-3]\d)\b", " ", s)
    s = re.sub(r"\bv\d+(?:\.\d+)*\b", " ", s)
    s = re.sub(r"\b(" + "|".join(LEGACY_WORDS) + r"|current|new|latest|final|draft)\b", " ", s)
    s = re.sub(r"[^a-zà-ÿ0-9]+", " ", s).strip()
    return s or os.path.splitext(os.path.basename(name))[0].lower()


def _detect_signals(raw_bytes, filename, text, manual_year=""):
    fname_clean = _clean_for_tokens(os.path.basename(filename))
    legacy_hint = any(re.search(rf"\b{w}\b", fname_clean) for w in LEGACY_WORDS)

    year = int(manual_year) if str(manual_year).strip().isdigit() else 0
    if not year:
        m = re.search(r"\b(199\d|20[0-3]\d)\b", fname_clean)
        if m:
            year = int(m.group(1))
    if not year:
        head = _clean_for_tokens(text[:2500])
        years = [int(y) for y in re.findall(r"\b(199\d|20[0-3]\d)\b", head)]
        if years:
            year = max(years) if len(years) <= 3 else years[0]
    if not year and filename.lower().endswith(".pdf"):
        year = _pdf_meta_year(raw_bytes)

    vm = re.search(r"\bv(\d+(?:\.\d+)*)\b", fname_clean) or re.search(r"\bversion\s+(\d+(?:\.\d+)*)\b", text[:1500].lower())
    ver = tuple(int(x) for x in vm.group(1).split(".")) if vm else (0,)
    return year, ver, legacy_hint


def resolve_items(items):
    """Risolve stato ('current'|'outdated') e anno per ogni file (rispettando le scelte manuali)."""
    prepared = []
    for it in items:
        text = extract_text(it["data"], it["name"])
        year, ver, legacy_hint = _detect_signals(it["data"], it["name"], text, it.get("year", ""))
        group = _group_key(it.get("topic") or it["name"])
        prepared.append(dict(it, text=text, det_year=year, det_ver=ver, legacy_hint=legacy_hint, group=group))

    groups = {}
    for p in prepared:
        groups.setdefault(p["group"], []).append(p)

    out = []
    for p in prepared:
        req_status = p.get("status", "auto")
        if req_status in ("current", "outdated"):
            final_status = req_status
        else:
            peers = groups[p["group"]]
            keys = [(x["det_year"], x["det_ver"]) for x in peers if x["det_year"] > 0 or x["det_ver"] > (0,)]
            my_key = (p["det_year"], p["det_ver"])
            if p["legacy_hint"]:
                final_status = "outdated"
            elif len(set(keys)) >= 2 and my_key > (0, (0,)) and my_key < max(keys):
                final_status = "outdated"
            else:
                final_status = "current"
        final_year = str(p.get("year") or (p["det_year"] if p["det_year"] else "")).strip()
        out.append(dict(p, status=final_status, year=final_year))
    return out


def _window_split(text, max_chars=1200, overlap=200):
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


def chunk_resolved(item, max_chars=1200, overlap=200):
    filename, text = item["name"], item["text"]
    ext = os.path.splitext(filename)[1].lower()
    base = os.path.splitext(os.path.basename(filename))[0]
    lib = (item.get("topic") or _group_key(base)).strip()
    status, year = item["status"], item["year"]
    state_label = "OUTDATED" if status == "outdated" else "CURRENT"
    tag = f"{lib} | {state_label} ({year})" if year else f"{lib} | {state_label}"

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
                status=status, year=year,
                text=f"[{tag}] {sec_title}\n{piece}",
            ))
    return chunks


def load_uploaded_items(items):
    resolved = resolve_items(items)
    out = []
    for r in resolved:
        out.extend(chunk_resolved(r))
    return out


def load_folder(folder):
    if not os.path.isdir(folder):
        return []
    items = []
    for path in sorted(glob.glob(os.path.join(folder, "*"))):
        if os.path.isfile(path) and os.path.splitext(path)[1].lower() in SUPPORTED_EXTS:
            with open(path, "rb") as f:
                items.append(dict(name=os.path.basename(path), data=f.read(), status="auto"))
    return load_uploaded_items(items)