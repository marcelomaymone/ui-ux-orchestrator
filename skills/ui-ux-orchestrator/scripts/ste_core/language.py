"""Detecção automática de idioma (pt-BR / eng-US) para artefatos BMAD."""

from __future__ import annotations

import re

from ste_core.constants import EN_EXCLUSIVE_STOPWORDS, PT_LANGUAGE_STOPWORDS, URL_RE
from ste_core.segments import (
    _strip_markdown_links,
    strip_frontmatter_and_code_blocks,
    strip_inline_code,
)

# Caracteres acentuados típicos do português para desempate em textos curtos
_PT_ACCENT_RE = re.compile(r"[ãõçáéíóúâêô]", re.IGNORECASE)
_WORD_RE = re.compile(r"\b[A-Za-zÀ-ÖØ-öø-ÿ]+\b")


def detect_language(text: str) -> str:
    """
    Detecta se o artefato está redigido em `pt-BR` ou `eng-US`.

    Remove frontmatter, blocos de código, código inline e URLs antes da contagem
    para evitar que identificadores técnicos em inglês distorçam documentos em português.
    """
    clean_text = strip_frontmatter_and_code_blocks(text)
    lexical_text = URL_RE.sub(" ", strip_inline_code(_strip_markdown_links(clean_text)))
    tokens = _WORD_RE.findall(lexical_text.lower())

    if not tokens:
        return "eng-US"

    pt_stop_hits = sum(1 for tok in tokens if tok in PT_LANGUAGE_STOPWORDS)
    en_stop_hits = sum(1 for tok in tokens if tok in EN_EXCLUSIVE_STOPWORDS)
    accented_words = sum(1 for tok in tokens if _PT_ACCENT_RE.search(tok))

    # Acentuação gráfica típica tem peso equivalente a stopword na decisão em textos curtos
    pt_score = pt_stop_hits + accented_words
    en_score = en_stop_hits

    if pt_score > en_score and pt_score >= 2:
        return "pt-BR"
    if accented_words >= 2 and pt_score >= en_score:
        return "pt-BR"
    return "eng-US"
