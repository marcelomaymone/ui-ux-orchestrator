"""Carregamento fail-closed do dicionário UI/UX do projeto (STE-inspired).

v4: os dicionários derivados da ASD-STE100 (ste-official-lexicon.json e
ste-project-dictionary.json) foram removidos do repositório; o único léxico
carregado é dictionaries/ste-ui-ux-dictionary.json (ou o --dict explícito,
mais o irmão ste-ui-ux-dictionary.json quando distinto). Nenhum arquivo
ste-official-lexicon.json é lido, mesmo se presente ao lado do --dict.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ste_core.constants import DEFAULT_APPROVED_ADJECTIVES, PT_APPROVED_ADJECTIVES


class DictionaryLoadError(RuntimeError):
    """Erro fatal ao carregar ou validar dicionários de conformidade STE."""


@dataclass(frozen=True)
class DictionaryBundle:
    """Conjunto consolidado de termos aprovados, classes gramaticais e sinônimos banidos."""

    approved_terms: frozenset[str]
    approved_nouns: frozenset[str]
    approved_adjectives: frozenset[str]
    banned_synonyms: dict[str, dict[str, str]]
    # OK = dicionário carregado; MISSING = arquivo ausente ou bundle vazio (fail-closed em eng-US)
    status: str = "OK"
    source_path: str = ""
    # Extensões UI/UX pt-BR (ste-ui-ux-dictionary.json)
    approved_adjectives_pt: frozenset[str] = field(default_factory=lambda: PT_APPROVED_ADJECTIVES)
    banned_synonyms_pt: dict[str, str] = field(default_factory=dict)


def resolve_dictionary_path(explicit_path: str | None) -> Path:
    """Resolve o dicionário: --dict explícito, senão dictionaries/ste-ui-ux-dictionary.json da Skill."""
    if explicit_path:
        return Path(explicit_path)
    skill_root = Path(__file__).resolve().parent.parent.parent
    return skill_root / "dictionaries" / "ste-ui-ux-dictionary.json"


def _is_noun_pos(pos: str) -> bool:
    p = pos.strip().lower()
    return p == "n" or p.startswith("noun") or "noun" in p.split("/")


def _is_adj_pos(pos: str) -> bool:
    p = pos.strip().lower()
    return p == "adj" or p.startswith("adj") or "adjective" in p


def _read_json_object(path: Path, label: str, error_prefix: str) -> dict[str, Any]:
    """Lê e valida um arquivo JSON garantindo que a raiz seja um objeto dict."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DictionaryLoadError(f"Could not parse {label} at {path}: {exc}") from exc

    if not isinstance(data, dict):
        raise DictionaryLoadError(error_prefix)
    return data


def _register_word_pos(
    word: str,
    pos: str,
    approved_terms: set[str],
    approved_nouns: set[str],
    approved_adjectives: set[str],
) -> None:
    """Registra um termo aprovado nos conjuntos correspondentes à sua classe gramatical."""
    approved_terms.add(word)
    if _is_noun_pos(pos):
        approved_nouns.add(word)
    if _is_adj_pos(pos):
        approved_adjectives.add(word)



def _require_str(entry: dict[str, Any], key: str, path: Path) -> str:
    value = entry.get(key)
    if not isinstance(value, str):
        raise DictionaryLoadError(
            f"Invalid dictionary schema at {path}: '{key}' must be a string, got {type(value).__name__}."
        )
    return value


def _optional_str(entry: dict[str, Any], key: str, path: Path) -> str:
    value = entry.get(key, "")
    if not isinstance(value, str):
        raise DictionaryLoadError(
            f"Invalid dictionary schema at {path}: '{key}' must be a string, got {type(value).__name__}."
        )
    return value


def _require_str_list(entry: dict[str, Any], key: str, path: Path) -> list[str]:
    value = entry.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise DictionaryLoadError(
            f"Invalid dictionary schema at {path}: '{key}' must be a list of strings."
        )
    return value


def _ingest_project_dictionary(
    dict_path: Path,
    approved_terms: set[str],
    approved_nouns: set[str],
    approved_adjectives: set[str],
    raw_banned: dict[str, dict[str, str]],
    approved_adjectives_pt: set[str] | None = None,
    banned_synonyms_pt: dict[str, str] | None = None,
) -> None:
    """Carrega termos aprovados e alternativas banidas do dicionário do projeto."""
    try:
        data = json.loads(dict_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DictionaryLoadError(f"Could not parse dictionary at {dict_path}: {exc}") from exc

    if not isinstance(data, dict) or not isinstance(data.get("approved_words"), list):
        raise DictionaryLoadError(
            f"Invalid dictionary schema at {dict_path}: expected object with 'approved_words' list."
        )

    for entry in data["approved_words"]:
        if not isinstance(entry, dict):
            raise DictionaryLoadError(
                f"Invalid entry in 'approved_words' at {dict_path}: expected JSON object."
            )
        word = _require_str(entry, "word", dict_path).strip().lower()
        if not word:
            raise DictionaryLoadError(f"Invalid entry in 'approved_words' at {dict_path}: 'word' must be non-empty.")
        pos = _optional_str(entry, "part_of_speech", dict_path)
        meaning = _optional_str(entry, "approved_meaning", dict_path)
        _register_word_pos(word, pos, approved_terms, approved_nouns, approved_adjectives)
        for banned in _require_str_list(entry, "alternatives_banned", dict_path):
            b_clean = banned.strip().lower()
            if b_clean:
                raw_banned[b_clean] = {
                    "approved_replacement": word,
                    "part_of_speech": pos,
                    "meaning": meaning,
                }

    # Extensões pt-BR do dicionário UI/UX (opcionais, validadas se presentes)
    adj_pt = data.get("approved_adjectives_pt", [])
    if not isinstance(adj_pt, list) or not all(isinstance(v, str) for v in adj_pt):
        raise DictionaryLoadError(
            f"Invalid 'approved_adjectives_pt' at {dict_path}: expected list of strings."
        )
    if approved_adjectives_pt is not None:
        approved_adjectives_pt.update(v.strip().lower() for v in adj_pt if v.strip())
    banned_pt = data.get("banned_synonyms_pt", {})
    if not isinstance(banned_pt, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in banned_pt.items()
    ):
        raise DictionaryLoadError(
            f"Invalid 'banned_synonyms_pt' at {dict_path}: expected object of strings."
        )
    if banned_synonyms_pt is not None:
        for bad_term, replacement in banned_pt.items():
            if bad_term.strip() and replacement.strip():
                banned_synonyms_pt[bad_term.strip().lower()] = replacement.strip()


def load_dictionary_bundle(dict_path: Path) -> DictionaryBundle:
    """Carrega o dicionário UI/UX (e o irmão ste-ui-ux, se distinto) em modo fail-closed.

    Sem léxico oficial ASD: bundle vazio => status MISSING (erro fatal em
    eng-US e com --dict explícito; ver STELinter.__init__).
    """
    approved_terms: set[str] = set()
    approved_nouns: set[str] = set()
    approved_adjectives: set[str] = set(DEFAULT_APPROVED_ADJECTIVES)
    approved_adjectives_pt: set[str] = set(PT_APPROVED_ADJECTIVES)
    raw_banned: dict[str, dict[str, str]] = {}
    banned_synonyms_pt: dict[str, str] = {}

    candidates = [dict_path]
    sibling = dict_path.parent / "ste-ui-ux-dictionary.json"
    if sibling.resolve() != dict_path.resolve():
        candidates.append(sibling)
    for candidate in candidates:
        if candidate.is_file():
            _ingest_project_dictionary(
                candidate, approved_terms, approved_nouns, approved_adjectives,
                raw_banned, approved_adjectives_pt, banned_synonyms_pt,
            )

    # Defesa em profundidade: termos aprovados nunca podem ser bloqueados como sinônimos banidos
    _NOISE_REPLACEMENTS = {"the", "a", "an", "to", "of", "in", "on", "for", "and", "or"}
    banned_synonyms = {
        k: v for k, v in raw_banned.items()
        if k not in approved_terms
        and v.get("approved_replacement", "").strip().lower() not in _NOISE_REPLACEMENTS
    }

    status = "OK" if approved_terms else "MISSING"
    return DictionaryBundle(
        approved_terms=frozenset(approved_terms),
        approved_nouns=frozenset(approved_nouns),
        approved_adjectives=frozenset(approved_adjectives),
        banned_synonyms=banned_synonyms,
        status=status,
        source_path=str(dict_path),
        approved_adjectives_pt=frozenset(approved_adjectives_pt),
        banned_synonyms_pt=banned_synonyms_pt,
    )
