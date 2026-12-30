"""Classificador determinístico de remediação automática vs. escalonamento ao usuário."""

from __future__ import annotations

from typing import Any

# Regras cuja correção é determinística sem alterar decisões de negócio.
# NON_COMPLIANT_LANGUAGE (tradução integral) e PASSIVE_VOICE_SUSPECT (exige inventar ator)
# foram removidas: são mutação semântica, não correção textual (revisão 2026-12-29, P0-6).
AUTO_FIX_RULES: frozenset[str] = frozenset({
    "SENTENCE_LENGTH_LIMIT",
    "BANNED_DICTIONARY_SYNONYM",
    "BANNED_SLASH_CONNECTOR",
    "MULTI_ACTION_STEP",
    "NOMINALIZATION_DETECTED",
})

# Tokens de omissão editorial que podem ser removidos/reescritos diretamente sem decisão de negócio
EDITORIAL_OMISSION_TOKENS: frozenset[str] = frozenset({
    "e.g.",
    "i.e.",
    "appropriately",
    "suitably",
    "adequadamente",
    "apropriadamente",
})


def classify_violation(violation: dict[str, Any], lang: str) -> dict[str, Any]:
    """
    Classifica uma violação em `AUTO_FIX` (corrigível no mesmo arquivo) ou `ASK_USER`
    (ambiguidade/omissão sem solução mapeada no artefato).
    """
    enriched = dict(violation)
    rule = str(violation.get("rule", ""))
    token = str(violation.get("token", "")).strip().lower()

    if rule in AUTO_FIX_RULES:
        enriched["remediation_action"] = "AUTO_FIX"
        enriched["escalation_reason"] = None
        enriched["recommended_fix"] = str(violation.get("suggestion", ""))
        return enriched

    if rule == "BANNED_OMISSION_TOKEN" and token in EDITORIAL_OMISSION_TOKENS:
        enriched["remediation_action"] = "AUTO_FIX"
        enriched["escalation_reason"] = None
        enriched["recommended_fix"] = str(violation.get("suggestion", ""))
        return enriched

    # Omissões de fase, termos vagos sem métrica, fallbacks ausentes e lacunas tipo TBD exigem decisão
    enriched["remediation_action"] = "ASK_USER"
    enriched["escalation_reason"] = "UNMAPPED_AMBIGUITY"
    if lang == "pt-BR":
        enriched["recommended_fix"] = (
            f"Questionar o usuário para definir objetivamente '{violation.get('token', '')}': "
            f"{violation.get('suggestion', '')}"
        )
    else:
        enriched["recommended_fix"] = (
            f"Ask the user to define '{violation.get('token', '')}' objectively: "
            f"{violation.get('suggestion', '')}"
        )
    return enriched


def summarize_remediation(violations: list[dict[str, Any]]) -> dict[str, Any]:
    """Consolida contagens de ações automáticas e escalonamentos ao usuário."""
    auto_fix_count = sum(int(v.get("occurrences", 1)) for v in violations if v.get("remediation_action") == "AUTO_FIX")
    ask_user_count = sum(int(v.get("occurrences", 1)) for v in violations if v.get("remediation_action") == "ASK_USER")
    reasons = sorted({
        str(v["escalation_reason"])
        for v in violations
        if v.get("escalation_reason")
    })
    return {
        "auto_fix_count": auto_fix_count,
        "ask_user_count": ask_user_count,
        "escalation_reasons": reasons,
    }
