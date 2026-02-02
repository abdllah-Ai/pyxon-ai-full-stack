from __future__ import annotations

import os
from typing import List, Tuple, Dict, Any

from pypdf import PdfReader
from docx import Document as DocxDocument

from app.services.chunking import PageText, fixed_chunk_pages, dynamic_chunk_pages
from app.utils.text import normalize_text, remove_diacritics, detect_language_guess, compute_strategy_signals, extract_top_keywords, estimate_tokens


class ParseError(RuntimeError):
    pass


def _read_pdf(path: str) -> List[PageText]:
    reader = PdfReader(path)
    pages: List[PageText] = []
    for i, page in enumerate(reader.pages):
        try:
            txt = page.extract_text() or ""
        except Exception:
            txt = ""
        pages.append(PageText(page_num=i + 1, text=txt))
    return pages


def _read_docx(path: str) -> List[PageText]:
    doc = DocxDocument(path)
    # Keep headings when possible by prefixing heading paragraphs as separate lines.
    lines = []
    for p in doc.paragraphs:
        t = p.text.strip()
        if not t:
            continue
        style_name = getattr(p.style, "name", "") if getattr(p, "style", None) else ""
        if style_name and style_name.lower().startswith("heading"):
            lines.append(t)
        else:
            lines.append(t)
    return [PageText(page_num=1, text="\n".join(lines))]


def _read_doc(path: str) -> List[PageText]:
    """Parse legacy .doc files (Microsoft Word 97-2003).

    We avoid `textract` to keep installation simple on modern pip versions.
    Extraction strategy (best-effort, in order):

    1) Windows + MS Word installed: use COM automation (pywin32) to convert .doc -> .docx.
    2) If available: use `antiword` or `catdoc` CLI tools.
    3) If available: use LibreOffice (`soffice`) to convert to TXT.

    If none of the above are available, we raise a clear error asking the user to convert to .docx.
    """
    import platform
    import subprocess
    import tempfile
    from pathlib import Path

    abs_path = str(Path(path).resolve())

    # 1) Windows COM automation (requires MS Word installed)
    if platform.system() == "Windows":
        try:
            import win32com.client  # type: ignore

            tmp_dir = Path(tempfile.mkdtemp(prefix="pyxon_doc_"))
            out_docx = tmp_dir / (Path(abs_path).stem + ".docx")

            word = win32com.client.Dispatch("Word.Application")
            word.Visible = False
            doc = word.Documents.Open(abs_path)
            # 16 == wdFormatXMLDocument (.docx)
            doc.SaveAs(str(out_docx), FileFormat=16)
            doc.Close(False)
            word.Quit()

            return _read_docx(str(out_docx))
        except Exception:
            # Fall through to other methods
            pass

    # 2) antiword / catdoc (commonly available in Linux containers)
    for cmd in (["antiword", abs_path], ["catdoc", abs_path]):
        try:
            r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
            text = r.stdout.decode("utf-8", errors="ignore")
            if text.strip():
                return [PageText(page_num=1, text=text)]
        except FileNotFoundError:
            continue
        except subprocess.CalledProcessError:
            continue

    # 3) LibreOffice headless convert to txt
    for soffice in ("soffice", "libreoffice"):
        try:
            tmp_dir = Path(tempfile.mkdtemp(prefix="pyxon_doc_"))
            r = subprocess.run(
                [soffice, "--headless", "--convert-to", "txt:Text", "--outdir", str(tmp_dir), abs_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=True,
            )
            out_txt = tmp_dir / (Path(abs_path).stem + ".txt")
            if out_txt.exists():
                text = out_txt.read_text(encoding="utf-8", errors="ignore")
                if text.strip():
                    return [PageText(page_num=1, text=text)]
        except FileNotFoundError:
            continue
        except subprocess.CalledProcessError:
            continue

    raise ParseError(
        "Unable to parse .doc on this system. "
        "Please convert the file to .docx and re-upload. "
        "On Windows, installing MS Word or LibreOffice can also enable .doc parsing."
    )


def _read_txt(path: str) -> List[PageText]:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()
    return [PageText(page_num=1, text=text)]


def load_pages(path: str, filetype: str) -> List[PageText]:
    ft = filetype.lower().strip(".")
    if ft == "pdf":
        return _read_pdf(path)
    if ft in {"docx", "doc"}:
        return _read_docx(path) if ft == "docx" else _read_doc(path)
    if ft == "txt":
        return _read_txt(path)
    raise ParseError(f"Unsupported filetype: {filetype}")


def parse_and_chunk(path: str, filetype: str, max_tokens: int = 420, overlap_tokens: int = 60) -> Dict[str, Any]:
    pages = load_pages(path, filetype)
    full_text = "\n\n".join([p.text for p in pages])
    full_text = normalize_text(full_text)

    lang = detect_language_guess(full_text)
    signals, structure_score = compute_strategy_signals(full_text)

    strategy = "dynamic" if structure_score >= 0.18 else "fixed"

    if strategy == "dynamic":
        raw_chunks = dynamic_chunk_pages(pages, max_tokens=max_tokens, overlap_tokens=max(20, overlap_tokens // 2))
    else:
        raw_chunks = fixed_chunk_pages(pages, max_tokens=max_tokens, overlap_tokens=overlap_tokens)

    chunks = []
    for idx, (txt, p_start, p_end, section_title) in enumerate(raw_chunks, start=1):
        original = normalize_text(txt)
        normalized = normalize_text(remove_diacritics(original))
        chunks.append(
            {
                "chunk_index": idx,
                "text_original": original,
                "text_normalized": normalized,
                "page_start": p_start,
                "page_end": p_end,
                "section_title": section_title or "",
                "token_count": estimate_tokens(original),
                "strategy": strategy,
                "keywords": extract_top_keywords(original, lang, k=8),
                "extra": {},
            }
        )

    topics = extract_top_keywords(full_text, lang, k=12)

    return {
        "language_guess": lang,
        "strategy": strategy,
        "strategy_signals": signals,
        "topics": topics,
        "pages": len(pages),
        "chunks": chunks,
    }
