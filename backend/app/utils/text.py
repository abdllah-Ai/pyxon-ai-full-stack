from __future__ import annotations

import re
from collections import Counter
from typing import List, Tuple

# Arabic diacritics ranges: includes harakat/tashkeel and Quranic annotation marks
ARABIC_DIACRITICS_RE = re.compile(r"[\u0617-\u061A\u064B-\u0652\u0657-\u065F\u0670\u06D6-\u06ED]")
ARABIC_LETTERS_RE = re.compile(r"[\u0600-\u06FF]")


def remove_diacritics(text: str) -> str:
    return ARABIC_DIACRITICS_RE.sub("", text)


def normalize_text(text: str) -> str:
    """Normalize text while preserving line breaks.

    - Removes RTL/LTR marks
    - Normalizes spaces inside lines (keeps newlines)
    - Collapses excessive blank lines
    """
    text = text.replace("‏", "").replace("‎", "")  # RTL/LTR marks
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # normalize horizontal whitespace but keep newlines
    text = re.sub(r"[ \t\f\v]+", " ", text)
    # trim spaces around newlines
    text = re.sub(r" *\n *", "\n", text)
    # collapse 3+ newlines into a double newline
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

def detect_language_guess(text: str) -> str:
    # Simple heuristic: if Arabic letters ratio is high => ar
    if not text:
        return "unknown"
    arabic_count = len(ARABIC_LETTERS_RE.findall(text))
    ratio = arabic_count / max(len(text), 1)
    return "ar" if ratio > 0.12 else "en"


def estimate_tokens(text: str) -> int:
    # Rough token estimate (works OK for chunk sizing without an external tokenizer)
    # Splits on whitespace and punctuation.
    if not text:
        return 0
    parts = re.findall(r"\w+|[^\w\s]", text, flags=re.UNICODE)
    return len(parts)


def extract_top_keywords(text: str, lang: str, k: int = 10) -> List[str]:
    # Lightweight keyword extraction by frequency with stopword filtering.
    # Not meant to be perfect; good enough for metadata and UI.
    text = text.lower()
    text = remove_diacritics(text)
    tokens = re.findall(r"[\w\u0600-\u06FF]+", text, flags=re.UNICODE)

    if lang == "ar":
        stop = {
            "في", "من", "على", "الى", "إلى", "عن", "ما", "لا", "لم", "لن", "هذا", "هذه", "ذلك", "تلك",
            "هو", "هي", "هم", "هن", "كما", "قد", "ثم", "و", "أو", "أ", "ب", "ك", "ل", "ال",
        }
    else:
        stop = {
            "the", "and", "or", "to", "of", "in", "for", "is", "are", "was", "were", "this", "that", "as", "a", "an",
        }

    cleaned = [t for t in tokens if len(t) >= 3 and t not in stop]
    counts = Counter(cleaned)
    return [w for w, _ in counts.most_common(k)]


def split_lines(text: str) -> List[str]:
    return [ln.strip() for ln in re.split(r"\r?\n", text) if ln.strip()]


def heading_like(line: str) -> bool:
    # Heuristics for headings in both Arabic and English.
    if len(line) > 80:
        return False
    if re.match(r"^(chapter|section|part)\b", line.strip(), flags=re.I):
        return True
    if re.match(r"^(الفصل|الباب|المبحث|المطلب)\b", line.strip()):
        return True
    if re.match(r"^\d+(\.\d+)*\s+\S+", line.strip()):
        return True
    # Short line with no terminal punctuation often is a heading
    if len(line) < 55 and not re.search(r"[\.!؟\?]$", line) and re.search(r"[A-Za-z\u0600-\u06FF]", line):
        return True
    if line.endswith(":") or line.endswith("："):
        return True
    return False


def compute_strategy_signals(text: str) -> Tuple[dict, float]:
    lines = split_lines(text)
    if not lines:
        return {"heading_ratio": 0.0, "short_line_density": 0.0, "colon_density": 0.0, "length_std": 0.0}, 0.0

    lengths = [len(ln) for ln in lines]
    mean_len = sum(lengths) / len(lengths)
    var = sum((l - mean_len) ** 2 for l in lengths) / len(lengths)
    std = (var ** 0.5) / max(mean_len, 1)

    headings = sum(1 for ln in lines if heading_like(ln))
    short_lines = sum(1 for ln in lines if len(ln) <= 40)
    colon_lines = sum(1 for ln in lines if ln.endswith(":") or ln.endswith("："))

    signals = {
        "heading_ratio": headings / len(lines),
        "short_line_density": short_lines / len(lines),
        "colon_density": colon_lines / len(lines),
        "length_std": min(std, 1.0),
    }

    # crude structure score
    score = 0.45 * signals["heading_ratio"] + 0.25 * signals["short_line_density"] + 0.10 * signals["colon_density"] + 0.20 * signals["length_std"]
    return signals, score
