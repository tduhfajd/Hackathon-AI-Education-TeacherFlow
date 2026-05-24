"""Pseudonym pool for class rosters — no real PII (plan §6, R6)."""

from __future__ import annotations

import io
import random
import re

# Fixed pool — initials only, not full names.
_PSEUDONYM_POOL: tuple[str, ...] = (
    "Анна В.",
    "Борис М.",
    "Вера С.",
    "Глеб К.",
    "Дина Л.",
    "Егор П.",
    "Жанна Р.",
    "Илья Т.",
    "Кира Н.",
    "Лев О.",
    "Мила Д.",
    "Никита Ф.",
    "Оля Г.",
    "Павел Х.",
    "Рита Ю.",
    "Семён З.",
    "Тимур А.",
    "Ульяна Б.",
    "Фёдор В.",
    "Хлоя Е.",
    "Яна Ж.",
    "Артём И.",
    "Белла К.",
    "Вадим Л.",
    "Галя М.",
    "Данил Н.",
    "Ева О.",
    "Зоя П.",
    "Игорь Р.",
    "Катя С.",
    "Лиза Т.",
    "Марк У.",
    "Нина Ф.",
    "Олег Х.",
    "Полина Ц.",
    "Роман Ш.",
    "Соня Щ.",
    "Таня Э.",
    "Юра Я.",
    "Алиса Ч.",
    "Богдан Ы.",
    "Вика Ь.",
    "Гриша Ъ.",
    "Даша Э.",
    "Елисей Ю.",
    "Женя Я.",
    "Захар А.",
    "Ира Б.",
    "Костя В.",
    "Лёня Г.",
)

_MAX_DISPLAY_NAME_LEN = 120
_SPLIT_RE = re.compile(r"[\n\r,;]+")


def parse_names_from_docx(data: bytes) -> list[str]:
    """Extract display names from a Word roster (one name per paragraph)."""
    if not data:
        raise ValueError("empty docx file")
    from docx import Document
    from docx.opc.exceptions import PackageNotFoundError

    try:
        document = Document(io.BytesIO(data))
    except PackageNotFoundError as exc:
        raise ValueError("invalid or corrupt docx file") from exc
    lines = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
    if not lines:
        raise ValueError("no text in docx")
    return parse_display_names("\n".join(lines))


def parse_display_names(text: str) -> list[str]:
    """Split pasted text into display names (one per line or comma-separated)."""
    seen: set[str] = set()
    out: list[str] = []
    for raw in _SPLIT_RE.split(text):
        name = raw.strip()
        if not name or len(name) > _MAX_DISPLAY_NAME_LEN:
            continue
        key = name.casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(name)
    return out


def generate_pseudonyms(count: int, *, rng: random.Random | None = None) -> list[str]:
    """Return `count` unique pseudonyms; overflow uses «Ученик N»."""
    if count < 1:
        return []
    r = rng or random.Random()
    pool = list(_PSEUDONYM_POOL)
    r.shuffle(pool)
    names: list[str] = []
    used: set[str] = set()
    for item in pool:
        if len(names) >= count:
            break
        if item not in used:
            used.add(item)
            names.append(item)
    n = 1
    while len(names) < count:
        fallback = f"Ученик {n}"
        n += 1
        if fallback not in used:
            used.add(fallback)
            names.append(fallback)
    return names
