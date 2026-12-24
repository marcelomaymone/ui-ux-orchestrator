"""Carregamento e validação fail-closed de dicionários ASD-STE100."""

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
    approved_adjectives_pt: frozenset[str] = field(default_factory=lambda: PT_APPROVED_ADJECTIVES)
    banned_synonyms_pt: dict[str, str] = field(default_factory=dict)


def resolve_dictionary_path(explicit_path: str | None) -> Path:
    """Resolve o dicionário priorizando --dict, depois o repositório local e por fim ~/.bmad-v7."""
    if explicit_path:
        return Path(explicit_path)

    repo_root = Path(__file__).resolve().parent.parent.parent
    local_candidate = repo_root / "dictionaries" / "ste-project-dictionary.json"
    if local_candidate.is_file():
        return local_candidate

    return Path.home() / ".bmad-v7" / "dictionaries" / "ste-project-dictionary.json"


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


def _ingest_project_dictionary(
    dict_path: Path,
    approved_terms: set[str],
    approved_nouns: set[str],
    approved_adjectives: set[str],
    raw_banned: dict[str, dict[str, str]],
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
        word = str(entry.get("word", "")).strip().lower()
        if not word:
            continue
        pos = str(entry.get("part_of_speech", ""))
        meaning = str(entry.get("approved_meaning", ""))
        _register_word_pos(word, pos, approved_terms, approved_nouns, approved_adjectives)
        for banned in entry.get("alternatives_banned", []):
            b_clean = str(banned).strip().lower()
            if b_clean:
                raw_banned[b_clean] = {
                    "approved_replacement": word,
                    "part_of_speech": pos,
                    "meaning": meaning,
                }


def _ingest_official_lexicon(
    official_lex_path: Path,
    approved_terms: set[str],
    approved_nouns: set[str],
    approved_adjectives: set[str],
    raw_banned: dict[str, dict[str, str]],
) -> None:
    """Carrega termos aprovados e não aprovados do léxico oficial ASD-STE100."""
    lex_data = _read_json_object(
        official_lex_path,
        "official lexicon",
        f"Invalid official lexicon schema at {official_lex_path}: expected JSON object.",
    )
    approved_map = lex_data.get("approved_words", {})
    unapproved_map = lex_data.get("unapproved_words", {})
    if not isinstance(approved_map, dict) or not isinstance(unapproved_map, dict):
        raise DictionaryLoadError(
            f"Invalid official lexicon schema at {official_lex_path}: expected object maps."
        )

    for word, info in approved_map.items():
        w_clean = str(word).strip().lower()
        if isinstance(info, dict) and w_clean:
            _register_word_pos(
                w_clean,
                str(info.get("part_of_speech", "")),
                approved_terms,
                approved_nouns,
                approved_adjectives,
            )

    _ingest_unapproved_map(unapproved_map, raw_banned)


def _ingest_unapproved_map(
    unapproved_map: dict[str, Any],
    raw_banned: dict[str, dict[str, str]],
) -> None:
    """Registra termos não aprovados do léxico oficial no mapa de sinônimos banidos."""
    for word, info in unapproved_map.items():
        w_clean = str(word).strip().lower()
        if isinstance(info, dict) and w_clean and w_clean not in raw_banned:
            alts = info.get("suggested_alternatives", [])
            rep = str(alts[0]).strip() if alts else "approved STE term"
            raw_banned[w_clean] = {
                "approved_replacement": rep,
                "part_of_speech": str(info.get("part_of_speech", "")),
                "meaning": "Official ASD-STE100 Issue 9 unapproved term",
            }


def _ingest_ui_ux_dictionary(
    ui_ux_lex_path: Path,
    approved_terms: set[str],
    approved_nouns: set[str],
    approved_adjectives: set[str],
    raw_banned: dict[str, dict[str, str]],
    approved_adjectives_pt: set[str],
    banned_synonyms_pt: dict[str, str],
) -> None:
    """Carrega léxico modular bilíngue de UI/UX, STRIDE e SOLID."""
    _ingest_project_dictionary(
        ui_ux_lex_path, approved_terms, approved_nouns, approved_adjectives, raw_banned
    )
    data = _read_json_object(
        ui_ux_lex_path,
        "UI/UX dictionary",
        f"Invalid UI/UX dictionary schema at {ui_ux_lex_path}: expected JSON object.",
    )
    adj_pt = data.get("approved_adjectives_pt", [])
    if not isinstance(adj_pt, list):
        raise DictionaryLoadError(
            f"Invalid 'approved_adjectives_pt' at {ui_ux_lex_path}: expected list."
        )
    for item in adj_pt:
        clean = str(item).strip().lower()
        if clean:
            approved_adjectives_pt.add(clean)

    banned_pt = data.get("banned_synonyms_pt", {})
    if not isinstance(banned_pt, dict):
        raise DictionaryLoadError(
            f"Invalid 'banned_synonyms_pt' at {ui_ux_lex_path}: expected JSON object."
        )
    for bad_term, replacement in banned_pt.items():
        b_clean = str(bad_term).strip().lower()
        r_clean = str(replacement).strip()
        if b_clean and r_clean:
            banned_synonyms_pt[b_clean] = r_clean


def load_dictionary_bundle(dict_path: Path) -> DictionaryBundle:
    """Carrega dicionário do projeto, extensão UI/UX e léxico oficial em modo fail-closed."""
    approved_terms: set[str] = set()
    approved_nouns: set[str] = set()
    approved_adjectives: set[str] = set(DEFAULT_APPROVED_ADJECTIVES)
    approved_adjectives_pt: set[str] = set(PT_APPROVED_ADJECTIVES)
    raw_banned: dict[str, dict[str, str]] = {}
    banned_synonyms_pt: dict[str, str] = {}

    if dict_path.is_file():
        _ingest_project_dictionary(
            dict_path, approved_terms, approved_nouns, approved_adjectives, raw_banned
        )

    ui_ux_lex_path = dict_path.parent / "ste-ui-ux-dictionary.json"
    if ui_ux_lex_path.is_file() and ui_ux_lex_path.resolve() != dict_path.resolve():
        _ingest_ui_ux_dictionary(
            ui_ux_lex_path,
            approved_terms,
            approved_nouns,
            approved_adjectives,
            raw_banned,
            approved_adjectives_pt,
            banned_synonyms_pt,
        )

    official_lex_path = dict_path.parent / "ste-official-lexicon.json"
    if official_lex_path.is_file():
        _ingest_official_lexicon(
            official_lex_path, approved_terms, approved_nouns, approved_adjectives, raw_banned
        )

    # Defesa em profundidade: termos aprovados nunca podem ser bloqueados como sinônimos banidos
    banned_synonyms = {k: v for k, v in raw_banned.items() if k not in approved_terms}

    return DictionaryBundle(
        approved_terms=frozenset(approved_terms),
        approved_nouns=frozenset(approved_nouns),
        approved_adjectives=frozenset(approved_adjectives),
        banned_synonyms=banned_synonyms,
        approved_adjectives_pt=frozenset(approved_adjectives_pt),
        banned_synonyms_pt=banned_synonyms_pt,
    )
