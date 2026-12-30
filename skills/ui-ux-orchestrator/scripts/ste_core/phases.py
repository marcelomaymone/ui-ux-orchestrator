"""Portão estrito das 9 fases pré-código do método BMAD e detector de omissões."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# As 9 fases permitidas pelo fluxo pós-artefato (estritamente pré-código)
ALLOWED_PHASES: tuple[str, ...] = (
    "business",
    "planning",
    "briefing",
    "prd",
    "ux-ui",
    "architecture",
    "epics",
    "stories",
    "sprints",
)

# Aliases normalizados (sem acento, minúsculos) para suportar invocações e artefatos em pt-BR e eng-US
PHASE_ALIASES: dict[str, str] = {
    "business": "business",
    "negocio": "business",
    "business-case": "business",
    "analise-de-negocio": "business",
    "analise": "business",
    "planning": "planning",
    "planejamento": "planning",
    "plano": "planning",
    "ux-plan": "planning",
    "ui-plan": "planning",
    "design-plan": "planning",
    "roadmap": "planning",
    "iniciativa": "planning",
    "initiative": "planning",
    "gestao": "planning",
    "briefing": "briefing",
    "brefing": "briefing",
    "brief": "briefing",
    "product-brief": "briefing",
    "prfaq": "briefing",
    "prd": "prd",
    "pdr": "prd",
    "requisitos": "prd",
    "requirements": "prd",
    "srs": "prd",
    "spec": "prd",
    "especificacao": "prd",
    "ux-ui": "ux-ui",
    "ux": "ux-ui",
    "ui": "ux-ui",
    "ui-spec": "ux-ui",
    "ux-spec": "ux-ui",
    "design-system": "ux-ui",
    "design-tokens": "ux-ui",
    "component-contract": "ux-ui",
    "states-matrix": "ux-ui",
    "design": "ux-ui",
    "wireframe": "ux-ui",
    "prototipo": "ux-ui",
    "interface": "ux-ui",
    "architecture": "architecture",
    "arquitetura": "architecture",
    "adr": "architecture",
    "blueprint": "architecture",
    "design-tecnico": "architecture",
    "ui-architecture": "architecture",
    "frontend-architecture": "architecture",
    "threat-model": "architecture",
    "stride": "architecture",
    "spine": "architecture",
    "arch-spine": "architecture",
    "design-spine": "architecture",
    "ux-spine": "architecture",
    "epics": "epics",
    "epic": "epics",
    "epicos": "epics",
    "epico": "epics",
    "stories": "stories",
    "story": "stories",
    "historias": "stories",
    "historia": "stories",
    "user-story": "stories",
    "user-stories": "stories",
    "sprints": "sprints",
    "sprint": "sprints",
    "tickets": "sprints",
    "backlog-sprint": "sprints",
    "sprint-plan": "sprints",
}

# Extensões de código-fonte e artefatos de implementação sempre fora do escopo das 9 fases
CODE_EXTENSIONS: frozenset[str] = frozenset({
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".go", ".rs", ".java", ".kt", ".cs", ".cpp", ".cc", ".c", ".h", ".hpp",
    ".rb", ".php", ".swift", ".scala", ".sql", ".sh", ".bash", ".ps1", ".bat", ".cmd",
    ".css", ".scss", ".less", ".html", ".vue", ".svelte",
    ".json", ".yaml", ".yml", ".xml", ".toml",
})

CODE_DIR_NAMES: frozenset[str] = frozenset({"src", "scripts", "tests", "lib", "app", "components"})

# Aliases genéricos demais para detecção por caminho (design-notes.md não é ux-ui).
# Continuam válidos via CLI explícito e frontmatter.
GENERIC_PATH_ALIASES: frozenset[str] = frozenset({
    "analise", "plano", "spec", "design", "interface", "ui", "ux", "gestao",
    "iniciativa", "initiative", "brief", "pdr", "adr", "tickets", "historia",
    "historias", "epico", "epicos", "requisitos", "requirements",
})


@dataclass(frozen=True)
class PhaseResolution:
    """Resultado da resolução de escopo e fase BMAD para um artefato."""

    in_scope: bool
    scope_status: str
    phase: str | None
    detection_source: str
    reason: str


@dataclass(frozen=True)
class PhaseRequirement:
    """Requisito estrutural mínimo esperado em uma fase BMAD."""

    key: str
    label_pt: str
    label_en: str
    pattern: re.Pattern[str]


def _normalize_token(value: str) -> str:
    """Remove acentos e normaliza separadores para comparação determinística de aliases."""
    decomposed = unicodedata.normalize("NFKD", value)
    ascii_str = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", ascii_str.lower()).strip("-")
    return cleaned


def _normalize_text_for_search(text: str) -> str:
    """Normaliza o texto sem acentos em minúsculas para casamento robusto de seções."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch)).lower()


def normalize_phase_name(
    raw_phase: str, *, from_path: bool = False, exact: bool = False
) -> str | None:
    """Converte nome ou alias de fase para uma das 9 fases canônicas, ou None se inválido.

    Com from_path=True, aliases genéricos (design, spec, plano...) são ignorados.
    Com exact=True (fase explícita na CLI), só alias exato vale: typo como
    'ux-u1' não pode cair em 'ux-ui' por casamento de subtoken (fail-closed).
    """
    norm = _normalize_token(raw_phase)
    aliases = {
        k: v for k, v in PHASE_ALIASES.items()
        if not (from_path and k in GENERIC_PATH_ALIASES)
    }
    if norm in aliases:
        return aliases[norm]
    if exact:
        return None
    for alias in sorted(aliases, key=len, reverse=True):
        if re.search(rf"(?:^|-){re.escape(alias)}(?:-|$)", norm):
            return aliases[alias]
    return None


def extract_frontmatter_metadata(text: str) -> dict[str, str]:
    """Extrai pares simples `chave: valor` do frontmatter YAML inicial usando apenas stdlib."""
    match = re.match(r"\A---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)", text)
    if not match:
        return {}
    metadata: dict[str, str] = {}
    for line in match.group(1).splitlines():
        kv = re.match(r"^\s*([A-Za-z0-9_\-]+)\s*:\s*(.+?)\s*$", line)
        if not kv:
            continue
        key = kv.group(1).strip().lower()
        val = kv.group(2).strip().strip("\"'")
        metadata[key] = val
    return metadata


def _is_code_path(file_path: str | None) -> tuple[bool, str]:
    """Identifica se o caminho pertence a código-fonte ou pasta de implementação."""
    if not file_path:
        return False, ""
    p = Path(file_path)
    suffix = p.suffix.lower()
    if suffix in CODE_EXTENSIONS:
        return True, f"File extension '{suffix}' is source/config code outside pre-code BMAD phases."
    parts_lower = {part.lower() for part in p.parts[:-1]}
    matched_dirs = sorted(parts_lower & CODE_DIR_NAMES)
    if matched_dirs:
        return True, f"Path resides under implementation directory '{matched_dirs[0]}'."
    return False, ""


def _detect_phase_from_path(file_path: str | None) -> str | None:
    if not file_path:
        return None
    p = Path(file_path)
    # Priorizar o nome do arquivo antes dos diretórios pais
    candidates = [p.stem, *reversed(p.parts[:-1])]
    for candidate in candidates:
        resolved = normalize_phase_name(candidate, from_path=True)
        if resolved is not None:
            return resolved
    return None


def _detect_phase_from_headings(text: str) -> str | None:
    lines = text.splitlines()[:40]
    for line in lines:
        m = re.match(r"^\s{0,3}#{1,3}\s+(.+)$", line)
        if not m:
            continue
        resolved = normalize_phase_name(m.group(1))
        if resolved is not None:
            return resolved
    return None


def resolve_phase(
    file_path: str | None,
    text: str,
    requested_phase: str = "none",
) -> PhaseResolution:
    """
    Resolve se o artefato está no escopo das 9 fases pré-código do BMAD.

    - `requested_phase == "none"`: preserva o modo legado sem filtro de fase.
    - `requested_phase == "auto"`: exige identificação em uma das 9 fases; caso contrário
      ou se for código-fonte, retorna `SKIPPED_OUT_OF_SCOPE` (exit 4).
    - Fase explícita: valida se o alvo não é código-fonte e normaliza para a fase canônica.
    """
    if requested_phase == "none":
        return PhaseResolution(
            in_scope=True,
            scope_status="LEGACY_NO_PHASE",
            phase=None,
            detection_source="none",
            reason="Legacy mode without --phase gate.",
        )

    if requested_phase != "auto":
        canonical = normalize_phase_name(requested_phase, exact=True)
        if canonical is None:
            return PhaseResolution(
                in_scope=False,
                scope_status="INVALID_PHASE",
                phase=None,
                detection_source="cli",
                reason=(
                    f"Invalid phase '{requested_phase}'. Expected 'auto', 'none', or one of: "
                    + ", ".join(ALLOWED_PHASES)
                    + " (pt-BR aliases supported)."
                ),
            )
        # Fase explícita só é vetada por extensão de código; diretório (app/, lib/)
        # nunca veta artefato .md com fase explícita.
        suffix = Path(file_path).suffix.lower() if file_path else ""
        if suffix in CODE_EXTENSIONS:
            return PhaseResolution(
                in_scope=False,
                scope_status="SKIPPED_OUT_OF_SCOPE",
                phase=None,
                detection_source="path",
                reason=f"File extension '{suffix}' is source/config code outside pre-code BMAD phases.",
            )
        return PhaseResolution(
            in_scope=True,
            scope_status="IN_SCOPE",
            phase=canonical,
            detection_source="cli",
            reason=f"Explicitly scoped to BMAD phase '{canonical}'.",
        )

    is_code, code_reason = _is_code_path(file_path)
    if is_code:
        return PhaseResolution(
            in_scope=False,
            scope_status="SKIPPED_OUT_OF_SCOPE",
            phase=None,
            detection_source="path",
            reason=code_reason,
        )

    # Modo automático: frontmatter -> caminho -> cabeçalhos H1..H3
    meta = extract_frontmatter_metadata(text)
    for meta_key in ("phase", "bmad_phase", "artifact_type", "type"):
        if meta_key in meta:
            resolved = normalize_phase_name(meta[meta_key])
            if resolved is not None:
                return PhaseResolution(
                    in_scope=True,
                    scope_status="IN_SCOPE",
                    phase=resolved,
                    detection_source="frontmatter",
                    reason=f"Detected phase '{resolved}' from frontmatter '{meta_key}'.",
                )

    from_path = _detect_phase_from_path(file_path)
    if from_path is not None:
        return PhaseResolution(
            in_scope=True,
            scope_status="IN_SCOPE",
            phase=from_path,
            detection_source="path",
            reason=f"Detected phase '{from_path}' from artifact path.",
        )

    from_headings = _detect_phase_from_headings(text)
    if from_headings is not None:
        return PhaseResolution(
            in_scope=True,
            scope_status="IN_SCOPE",
            phase=from_headings,
            detection_source="heading",
            reason=f"Detected phase '{from_headings}' from document heading.",
        )

    return PhaseResolution(
        in_scope=False,
        scope_status="SKIPPED_OUT_OF_SCOPE",
        phase=None,
        detection_source="none",
        reason="Artifact did not match any of the 9 allowed BMAD pre-code phases.",
    )


def _req(key: str, label_pt: str, label_en: str, pattern: str) -> PhaseRequirement:
    return PhaseRequirement(
        key=key,
        label_pt=label_pt,
        label_en=label_en,
        pattern=re.compile(pattern),
    )


# Checklist estrutural mínimo por fase para mitigar omissões críticas antes de avançar
PHASE_REQUIREMENTS: dict[str, tuple[PhaseRequirement, ...]] = {
    "business": (
        _req("problem", "problema ou oportunidade", "problem or opportunity", r"\b(?:problema|oportunidade|dor|problem|opportunity|pain)\b"),
        _req("metrics", "objetivos ou KPIs mensuraveis", "measurable goals or KPIs", r"\b(?:objetivo|meta|kpi|metrica|sucesso|goal|objective|metric|roi)\b"),
        _req("stakeholders", "publico-alvo ou stakeholders", "target audience or stakeholders", r"\b(?:publico|cliente|usuario|stakeholder|segmento|audience|customer|persona)\b"),
        _req("scope", "escopo e limites", "scope and boundaries", r"\b(?:escopo|limite|nao inclui|fora de escopo|scope|boundary|out of scope)\b"),
        _req("risks", "riscos ou restricoes", "risks or constraints", r"\b(?:risco|restricao|premissa|risk|constraint|assumption)\b"),
    ),
    "planning": (
        _req("milestones", "objetivos ou marcos", "goals or milestones", r"\b(?:marco|objetivo|entrega|fase|milestone|goal|deliverable|phase)\b"),
        _req("dependencies", "dependencias", "dependencies", r"\b(?:dependencia|pre-requisito|bloqueio|dependency|prerequisite|blocker)\b"),
        _req("risks", "riscos e mitigacoes", "risks and mitigations", r"\b(?:risco|mitigacao|contingencia|risk|mitigation)\b"),
        _req("exit_criteria", "criterios de saida ou aceite", "exit or acceptance criteria", r"\b(?:criterio|aceite|pronto|saida|exit criteria|acceptance|definition of done|dod)\b"),
    ),
    "briefing": (
        _req("problem", "problema", "problem statement", r"\b(?:problema|contexto|oportunidade|problem|context|opportunity)\b"),
        _req("value_prop", "proposta de valor ou visao", "value proposition or vision", r"\b(?:proposta de valor|visao|solucao|beneficio|value proposition|vision|solution)\b"),
        _req("users", "usuarios ou personas", "target users or personas", r"\b(?:usuario|persona|publico|cliente|user|persona|audience)\b"),
        _req("scope_mvp", "escopo MVP e exclusoes", "MVP scope and exclusions", r"\b(?:escopo|mvp|fora de escopo|nao escopo|scope|out of scope|non-goal)\b"),
        _req("success_metrics", "metricas de sucesso", "success metrics", r"\b(?:metrica|indicador|kpi|sucesso|metric|kpi|success)\b"),
    ),
    "prd": (
        _req("functional_reqs", "requisitos funcionais", "functional requirements", r"\b(?:requisito funcional|requisitos funcionais|funcionalidade|rf-\d+|functional requirement|feature|fr-\d+)\b"),
        _req("non_functional_reqs", "requisitos nao funcionais", "non-functional requirements", r"\b(?:nao funcional|nao funcionais|desempenho|latencia|disponibilidade|seguranca|rnf-\d+|non-functional|performance|latency|nfr-\d+)\b"),
        _req("error_flows", "regras de negocio e fluxos de erro", "business rules and error flows", r"\b(?:regra de negocio|fluxo de erro|excecao|falha|fallback|business rule|error flow|exception|failure)\b"),
        _req("acceptance", "criterios de aceite", "acceptance criteria", r"\b(?:criterio de aceite|criterios de aceite|dado que|quando|entao|acceptance criteria|given|when|then)\b"),
    ),
    "ux-ui": (
        _req("user_flows", "fluxos ou jornadas do usuario", "user flows or journeys", r"\b(?:fluxo|jornada|navegacao|passo|flow|journey|navigation)\b"),
        _req("ui_states", "estados de interface (erro, vazio, carregamento)", "UI states (error, empty, loading)", r"\b(?:estado|estados|vazio|erro|carregamento|loading|empty|error state|ui state|ui states|states|skeleton)\b"),
        _req("accessibility", "acessibilidade ou responsividade", "accessibility or responsiveness", r"\b(?:acessibilidade|wcag|contraste|teclado|responsivo|mobile|desktop|accessibility|responsive)\b"),
        _req("components", "componentes ou interacoes", "components or interactions", r"\b(?:componente|tela|interacao|botao|formulario|component|screen|interaction|wireframe)\b"),
    ),
    "architecture": (
        _req("components", "componentes e responsabilidades", "components and responsibilities", r"\b(?:componente|modulo|servico|camada|responsabilidade|component|module|service|layer)\b"),
        _req("contracts", "contratos, interfaces ou modelo de dados", "contracts, interfaces, or data model", r"\b(?:contrato|interface|api|endpoint|schema|modelo de dados|tabela|contract|data model)\b"),
        _req("resilience", "tratamento de erros e resiliencia", "error handling and resilience", r"\b(?:erro|falha|retry|timeout|fallback|resiliencia|observabilidade|error|failure|resilience)\b"),
        _req("security", "seguranca e restricoes", "security and constraints", r"\b(?:seguranca|autenticacao|autorizacao|lgpd|criptografia|restricao|decisao|security|auth|constraint|trade-off|adr)\b"),
    ),
    "epics": (
        _req("business_goal", "objetivo de negocio", "business objective", r"\b(?:objetivo|valor|meta|proposito|objective|business value|goal)\b"),
        _req("scope", "escopo e fora de escopo", "scope and out-of-scope", r"\b(?:escopo|fora de escopo|incluso|excluso|scope|out of scope)\b"),
        _req("acceptance", "criterios de aceite do epico", "epic acceptance criteria", r"\b(?:criterio de aceite|criterios de aceite|acceptance criteria|outcome)\b"),
        _req("stories_deps", "historias ou dependencias", "child stories or dependencies", r"\b(?:historia|story|stories|dependencia|dependency|milestone)\b"),
    ),
    "stories": (
        _req("persona_value", "persona, acao e valor (Como/Quero/Para)", "user role, action, and value", r"\b(?:como|eu como|quero|para que|as a|i want|so that)\b"),
        _req("acceptance", "criterios de aceite testaveis", "testable acceptance criteria", r"\b(?:criterio de aceite|criterios de aceite|dado|quando|entao|acceptance criteria|given|when|then)\b"),
        _req("edge_cases", "cenarios de erro ou borda", "error or edge-case scenarios", r"\b(?:erro|falha|borda|invalido|excecao|error|edge|invalid|failure)\b"),
        _req("dod", "definicao de pronto ou dependencias", "definition of done or dependencies", r"\b(?:pronto|dod|dependencia|estimativa|definition of done|dependency)\b"),
    ),
    "sprints": (
        _req("sprint_goal", "meta da sprint", "sprint goal", r"\b(?:meta da sprint|objetivo da sprint|sprint goal|goal)\b"),
        _req("backlog_items", "itens ou historias comprometidas", "committed backlog items or stories", r"\b(?:historia|historias|item|itens|items|ticket|tarefa|tarefas|backlog|capacidade|story|stories|task|tasks|capacity)\b"),
        _req("dod", "criterios de conclusao (DoD)", "definition of done", r"\b(?:pronto|dod|criterio|definition of done|acceptance)\b"),
        _req("risks_deps", "riscos, impedimentos ou dependencias", "risks, impediments, or dependencies", r"\b(?:risco|impedimento|dependencia|bloqueio|risk|impediment|dependency|blocker)\b"),
    ),
}


_NEGATION_BEFORE_RE = re.compile(
    r"\b(?:no|not|without|never|nao|sem|nunca|nenhum|nenhuma)\s+(?:\w+\s+){0,2}$"
)


def extract_section_headings(clean_text: str) -> list[str]:
    """Headings ATX e rótulos em negrito no início da linha, normalizados sem acentos."""
    headings: list[str] = []
    for line in clean_text.splitlines():
        stripped = line.strip()
        m = re.match(r"^#{1,6}\s+(.+)$", stripped)
        if m:
            headings.append(_normalize_text_for_search(m.group(1).strip().rstrip("#").strip()))
            continue
        m = re.match(r"^\*\*([^*]{2,80})\*\*\s*:?", stripped)
        if m:
            headings.append(_normalize_text_for_search(m.group(1).strip()))
    return headings


def _heading_satisfies(pattern: re.Pattern[str], headings: list[str]) -> bool:
    for heading in headings:
        # Variante singularizada: "Functional Requirements" casa "functional requirement"
        singular = re.sub(r"\b(\w{3,})ies\b", r"\1y", heading)
        singular = re.sub(r"\b(\w{3,})s\b", r"\1", singular)
        for variant in (heading, singular):
            for match in pattern.finditer(variant):
                if _NEGATION_BEFORE_RE.search(variant[:match.start()]):
                    continue
                return True
    return False


def check_phase_omissions(phase: str, text: str, lang: str) -> list[dict[str, Any]]:
    """Omissão = nenhuma seção (heading/rótulo) correspondente no texto limpo.

    Palavra-chave solta no corpo, em frontmatter, código ou comentário NÃO satisfaz;
    negação imediata ("No functional requirements") também não.
    O chamador deve passar texto já limpo (sem frontmatter/código/comentário).
    """
    requirements = PHASE_REQUIREMENTS.get(phase, ())
    if not requirements:
        return []

    headings = extract_section_headings(text)
    violations: list[dict[str, Any]] = []

    body_norm = _normalize_text_for_search(text[:4000])
    for req in requirements:
        if _heading_satisfies(req.pattern, headings):
            continue
        if req.key == "persona_value" and req.pattern.search(body_norm):
            continue
        if lang == "pt-BR":
            msg = f"Omissão na fase '{phase}': seção ou definição de {req.label_pt} não encontrada."
            sug = f"Adicionar seção explícita cobrindo {req.label_pt} no artefato de '{phase}'."
        else:
            msg = f"Omission in phase '{phase}': {req.label_en} is missing."
            sug = f"Add an explicit section covering {req.label_en} to the '{phase}' artifact."

        violations.append({
            "line": 1,
            "context": "phase",
            "rule": "PHASE_OMISSION",
            "severity": "ERROR",
            "token": f"{phase}:{req.key}",
            "message": msg,
            "suggestion": sug,
        })

    return violations
