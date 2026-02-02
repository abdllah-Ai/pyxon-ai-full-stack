from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

from app.utils.text import estimate_tokens, heading_like, split_lines


@dataclass
class PageText:
    page_num: int
    text: str


@dataclass
class ChunkOut:
    chunk_index: int
    text_original: str
    text_normalized: str
    page_start: int
    page_end: int
    section_title: str
    token_count: int
    strategy: str


def _overlap_trim(words: List[str], overlap_tokens: int) -> List[str]:
    if overlap_tokens <= 0 or not words:
        return []
    return words[-overlap_tokens:]


def fixed_chunk_pages(pages: List[PageText], max_tokens: int = 420, overlap_tokens: int = 60) -> List[Tuple[str, int, int, str]]:
    """Return raw chunks as (text, page_start, page_end, section_title).

    Uses a line-aware buffer to keep a best-effort section_title.
    """
    chunks: List[Tuple[str, int, int, str]] = []

    buf_lines: List[str] = []
    buf_tokens = 0
    buf_start_page = pages[0].page_num if pages else 1
    buf_end_page = buf_start_page
    section_title = ""

    for pg in pages:
        lines = split_lines(pg.text)
        if not lines:
            continue
        for ln in lines:
            if heading_like(ln):
                # update latest section title
                section_title = ln.strip()[:120]

            ln_tokens = estimate_tokens(ln)
            if buf_tokens + ln_tokens > max_tokens and buf_lines:
                text = "\n".join(buf_lines).strip()
                chunks.append((text, buf_start_page, buf_end_page, section_title))

                # start new buffer with overlap
                words = text.split()
                overlap_words = _overlap_trim(words, overlap_tokens)
                buf_lines = [" ".join(overlap_words)] if overlap_words else []
                buf_tokens = estimate_tokens(buf_lines[0]) if buf_lines else 0
                buf_start_page = pg.page_num
                buf_end_page = pg.page_num

            buf_lines.append(ln)
            buf_tokens += ln_tokens
            buf_end_page = pg.page_num

    if buf_lines:
        text = "\n".join(buf_lines).strip()
        chunks.append((text, buf_start_page, buf_end_page, section_title))

    return chunks


def dynamic_chunk_pages(pages: List[PageText], max_tokens: int = 420, overlap_tokens: int = 40) -> List[Tuple[str, int, int, str]]:
    """Section-aware chunking.

    Splits by detected headings, then sub-chunks large sections by max_tokens.
    """
    chunks: List[Tuple[str, int, int, str]] = []

    current_title = ""
    current_lines: List[str] = []
    current_start_page = pages[0].page_num if pages else 1
    current_end_page = current_start_page

    def flush_section():
        nonlocal current_lines, current_title, current_start_page, current_end_page
        if not current_lines:
            return
        section_text = "\n".join(current_lines).strip()
        # sub-chunk if too large
        if estimate_tokens(section_text) <= max_tokens:
            chunks.append((section_text, current_start_page, current_end_page, current_title))
        else:
            words = section_text.split()
            idx = 0
            while idx < len(words):
                window = words[idx: idx + max_tokens]
                text = " ".join(window).strip()
                chunks.append((text, current_start_page, current_end_page, current_title))
                idx += max_tokens - overlap_tokens if max_tokens > overlap_tokens else max_tokens
        current_lines = []

    for pg in pages:
        lines = split_lines(pg.text)
        if not lines:
            continue
        for ln in lines:
            if heading_like(ln):
                flush_section()
                current_title = ln.strip()[:120]
                current_start_page = pg.page_num
                current_end_page = pg.page_num
                continue
            current_lines.append(ln)
            current_end_page = pg.page_num

    flush_section()

    return chunks
