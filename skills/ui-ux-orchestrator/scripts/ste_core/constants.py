"""Constantes, stopwords, allowlists e expressões regulares do linter ASD-STE100."""

from __future__ import annotations

import re

# Limites de palavras por idioma e modo conforme ASD-STE100 e adaptação pt-BR
WORD_LIMITS: dict[str, dict[str, int]] = {
    "eng-US": {"procedural": 20, "descriptive": 25},
    "pt-BR": {"procedural": 24, "descriptive": 30},
}

DEFAULT_REPORT_PATH = "_bmad-output/reviews/ste-lint-report.json"
MAX_INPUT_BYTES = 10 * 1024 * 1024

ENG_OMISSION_PATTERNS: tuple[str, ...] = (
    r"\betc\b\.?",
    r"\betcetera\b",
    r"\band so on\b",
    r"\band so forth\b",
    r"\bso on\b",
    r"\bas needed\b",
    r"\bas necessary\b",
    r"\bas required\b",
    r"\bwhen necessary\b",
    r"\bwhen appropriate\b",
    r"\bif necessary\b",
    r"\bappropriately\b",
    r"\bsuitably\b",
    r"\bas applicable\b",
    r"\btbd\b",
    r"(?<!\w)e\.g\.(?!\w)",
    r"(?<!\w)i\.e\.(?!\w)",
)

PT_OMISSION_PATTERNS: tuple[str, ...] = (
    r"\betc\b\.?",
    r"\bdentre outros\b",
    r"\bentre outros\b",
    r"\be assim por diante\b",
    r"\bconforme necess[aá]rio\b",
    r"\bse necess[aá]rio\b",
    r"\bquando necess[aá]rio\b",
    r"\badequadamente\b",
    r"\bapropriadamente\b",
    r"\ba definir\b",
    r"\ba confirmar\b",
    r"\ba validar\b",
    r"\bem aberto\b",
    r"\bpendente\b",
    r"\bse aplic[aá]vel\b",
    r"\btbd\b",
    r"(?-i:\b(?:TODO|FIXME|WIP)\b\s*[:\-])",
)

PT_LANGUAGE_STOPWORDS: frozenset[str] = frozenset({
    "não",
    "nao",
    "para",
    "com",
    "através",
    "atraves",
    "conforme",
    "também",
    "tambem",
    "então",
    "entao",
    "que",
    "uma",
    "uns",
    "umas",
    "dos",
    "das",
    "pelo",
    "pela",
    "como",
    "mais",
    "mas",
    "porque",
    "quando",
    "onde",
    "sobre",
    "entre",
    "isso",
    "esta",
    "este",
    "são",
    "será",
    "deve",
})

# Stopwords exclusivas de inglês para detecção simétrica de idioma em modo pt-BR
EN_EXCLUSIVE_STOPWORDS: frozenset[str] = frozenset({
    "the",
    "with",
    "from",
    "that",
    "this",
    "should",
    "must",
    "when",
    "where",
    "which",
    "not",
    "only",
    "before",
    "after",
})

# Stopwords funcionais em inglês para evitar falsos positivos no gatilho unknown_terms (Tier 2)
COMMON_EN_STOPWORDS: frozenset[str] = frozenset({
    "a", "an", "the", "and", "or", "but", "if", "then", "else", "when", "while",
    "where", "which", "who", "whom", "whose", "what", "that", "this", "these",
    "those", "is", "are", "was", "were", "be", "been", "being", "am", "have",
    "has", "had", "do", "does", "did", "will", "would", "shall", "should",
    "can", "could", "may", "might", "must", "to", "of", "in", "on", "at",
    "by", "for", "with", "from", "into", "onto", "upon", "out", "off", "over",
    "under", "above", "below", "between", "among", "through", "during", "before",
    "after", "until", "unless", "since", "because", "as", "than", "so", "no",
    "not", "nor", "only", "own", "same", "such", "too", "very", "just", "all",
    "any", "both", "each", "few", "more", "most", "other", "some", "no", "none",
    "one", "two", "three", "first", "second", "third", "new", "old", "true",
    "false", "yes", "it", "its", "they", "them", "their", "we", "us", "our",
    "you", "your", "he", "him", "his", "she", "her", "hers", "per", "via",
    "vs", "also", "here", "there", "now", "still", "even", "well", "back",
})

# Adjetivos técnicos e particípios adjetivados comuns no domínio de software
DEFAULT_APPROVED_ADJECTIVES: frozenset[str] = frozenset({
    "installed", "configured", "enabled", "disabled", "required", "optional",
    "approved", "banned", "defined", "expected", "valid", "invalid",
    "supported", "deprecated", "encrypted", "authenticated", "authorized",
    "connected", "closed", "open", "locked", "unlocked", "saved", "stored",
    "loaded", "formatted", "parsed", "generated", "updated", "deleted",
    "removed", "created", "modified", "completed", "finished", "failed",
    "passed", "blocked", "rejected", "isolated", "scoped", "normalized",
    "sanitized", "sorted", "filtered", "mapped", "coupled", "integrated",
    "documented", "listed", "specified", "declared", "omitted", "detected",
    "evaluated", "verified", "validated", "restricted", "allowed",
    "prohibited", "limited", "bounded", "dedicated", "shared", "embedded",
    "nested", "fenced", "numbered", "ordered", "structured", "detailed",
    "consolidated", "automated", "deterministic", "unapproved", "unknown",
    "missing", "corrupted", "malformed", "clean", "empty", "active",
    "inactive", "strict", "compact", "explicit", "implicit", "concrete",
    "finite", "enumerated", "sequential", "compound", "technical",
    "procedural", "descriptive", "normative", "semantic", "lexical",
    "syntactic", "dynamic", "static", "local", "global", "external",
    "internal", "original", "target", "primary", "secondary", "default",
    "mandatory", "broken", "written", "given", "known", "shown", "taken",
    "chosen", "driven", "frozen", "hidden", "proven", "spoken", "forbidden",
    "present", "absent", "ready", "clean", "available", "unavailable",
})

ALLOWED_SLASH_PROTOCOLS_RE = re.compile(
    r"\b(?:TCP/IP|CI/CD|I/O|R/W|UI/UX|UX/UI|HTTP/1\.1|HTTP/2|HTTP/3|UTF-8|OS/2|24/7)\b",  # UI/UX: termo do domínio
    re.IGNORECASE,
)
URL_RE = re.compile(r"https?://[^\s)\]>\"']+")
MIME_RE = re.compile(r"\b(?:application|text|image|audio|video|multipart)/[a-z0-9.+-]+\b", re.IGNORECASE)
FRACTION_OR_DATE_RE = re.compile(r"\b\d+/\d+(?:/\d+)?\b")
# Caminhos de sistema exigem prefixo explícito (~, ., .., drive, /) ou >=2 segmentos / extensão para não mascarar 'read/write'
# Só mascara path com prefixo explícito (~/, ./, ../, drive, / inicial) ou extensão de arquivo.
# Sequências alfabéticas puras (read/write/delete) NÃO são path: são conector ambíguo.
FS_PATH_RE = re.compile(
    r"(?:~|\.{1,2}|[A-Za-z]:)(?:/|\\)[\w.\-/\\]+"
    r"|(?<![A-Za-z0-9])/(?:[\w.\-]+/)*[\w.\-]+/?"
    r"|\b[\w.\-]+/[\w.\-]+\.[a-z0-9]{1,6}\b"
)

TABLE_SEPARATOR_RE = re.compile(r"^\s*\|?(?:\s*:?-{3,}:?\s*\|)+\s*:?-{3,}:?\s*\|?\s*$")
NUMBERED_STEP_RE = re.compile(r"^\s*\d+\.\s+")
LIST_PREFIX_RE = re.compile(r"^\s*(?:\d+\.|\-|\*)\s+")
MULTI_ACTION_RE = re.compile(r"\b(?:and then|while|whereas|meanwhile)\b|,\s+and\s+[a-z]+", re.IGNORECASE)
PASSIVE_VOICE_RE = re.compile(
    r"\b(?P<aux>is|are|was|were|be|been|being|gets?|got|"
    r"(?:must|should|shall|will|would|can|could|may|might)\s+be|"
    r"(?:has|have|had)\s+been)\s+"
    r"(?:(?P<adv>[a-z]+ly)\s+)?"
    r"(?P<part>[a-z]{3,}(?:ed|en)|fed|written|given|known|shown|taken|chosen|driven|frozen|hidden|proven|spoken|forbidden|broken|done|made|sent|built|kept|held|found|told|brought|thought|bought|caught|taught|left|lost|paid|said|sold|understood)\b",
    re.IGNORECASE,
)
NOMINALIZATION_RE = re.compile(r"\b([A-Za-z]{5,}(?:tion|ment|ization|ance|ence))\b")
OPTIONAL_RE = re.compile(r"\b(?:optional|opcional)\b", re.IGNORECASE)
FALLBACK_RE = re.compile(r"\b(?:default|fallback|padr[aã]o)\b", re.IGNORECASE)
# Grupos limitados e sem quebra de linha: evita ReDoS quadrático em "[a](b " repetido.
MD_LINK_RE = re.compile(r"\[([^\]\n]{1,200})\]\(([^)\s]{1,500})(?:\s+\"[^\"\n]{0,200}\")?\)")

TYPE_HEADER_NAMES: frozenset[str] = frozenset({"type", "tipo", "data type", "tipo de dado"})
INVALID_TYPE_CELL_VALUES: frozenset[str] = frozenset({"", "-", "tbd", "any", "unknown"})

# Cobertura de passos compostos e voz passiva para artefatos em pt-BR
PT_MULTI_ACTION_RE = re.compile(
    r"\b(?:e ent[aã]o|e depois|enquanto|ao mesmo tempo em que)\b|,\s+e\s+[a-zà-öø-ÿ]+",
    re.IGNORECASE,
)
# Captura qualquer palavra após o auxiliar; a validação do sufixo de particípio é feita
# sobre a forma sem acentos em rules.py (excluído -> excluido casa; rápido é excluído por lista).
PT_PASSIVE_VOICE_RE = re.compile(
    r"\b(?:é|s[aã]o|foi|foram|ser[aá]|ser[aã]o|seja|sejam|deve\s+ser|devem\s+ser|pode\s+ser|podem\s+ser)\s+"
    r"(?:[a-zà-öø-ÿ]+mente\s+)?"
    r"([a-zà-öø-ÿ]+)\b",
    re.IGNORECASE,
)
# Palavras em -ido/-ada que não são particípio (forma sem acentos)
PT_NON_PARTICIPLE_IDO: frozenset[str] = frozenset({
    "rapido", "rapida", "liquido", "liquida", "solido", "solida", "valido", "valida",
    "invalido", "invalida", "timido", "timida", "acido", "acida", "rigido", "rigida",
    "lucido", "lucida", "nitido", "nitida", "placido", "placida", "florido", "florida",
    "comprido", "comprida", "devido", "devida", "sentido", "ouvido", "ruido", "pedido",
    "cuidado", "resultado", "mercado", "estado", "lado", "dado", "grau",
})
# Particípios adjetivados comuns em especificações técnicas pt-BR para evitar falsos positivos de voz passiva
PT_APPROVED_ADJECTIVES: frozenset[str] = frozenset({
    "obrigatório", "obrigatorio", "configurado", "configurada", "habilitado", "habilitada",
    "desabilitado", "desabilitada", "conectado", "conectada", "fechado", "fechada",
    "aberto", "aberta", "válido", "valido", "inválido", "invalido",
    "criptografado", "criptografada", "autenticado", "autenticada", "autorizado", "autorizada",
    "isolado", "isolada", "estruturado", "estruturada", "automatizado", "automatizada",
    "ordenado", "ordenada", "esperado", "esperada", "definido", "definida",
    "aprovado", "aprovada", "permitido", "permitida", "proibido", "proibida",
    "limitado", "limitada", "dedicado", "dedicada", "compartilhado", "compartilhada",
    "documentado", "documentada", "declarado", "declarada", "listado", "listada",
    "mapeado", "mapeada", "integrado", "integrada", "validado", "validada",
    "verificado", "verificada",
})

# Adjetivos subjetivos sem métrica quantificável ou norma técnica associada
VAGUE_ADJECTIVES_EN: tuple[str, ...] = (
    "fast", "quick", "scalable", "user-friendly", "intuitive", "robust",
    "efficient", "optimal", "seamless", "flexible", "performant", "lightweight",
    "responsive", "reliable", "secure", "easy",
)
VAGUE_ADJECTIVES_PT: tuple[str, ...] = (
    "rápido", "rapido", "rápida", "rapida", "escalável", "escalavel",
    "amigável", "amigavel", "intuitivo", "intuitiva", "robusto", "robusta",
    "eficiente", "ótimo", "otimo", "ótima", "otima", "simples", "flexível", "flexivel",
    "leve", "responsivo", "responsiva", "confiável", "confiavel", "seguro", "segura",
    "fácil", "facil",
)
VAGUE_ADJECTIVE_EN_RE = re.compile(
    r"\b(" + "|".join(re.escape(w) for w in VAGUE_ADJECTIVES_EN) + r")\b",
    re.IGNORECASE,
)
VAGUE_ADJECTIVE_PT_RE = re.compile(
    r"\b(" + "|".join(re.escape(w) for w in VAGUE_ADJECTIVES_PT) + r")\b",
    re.IGNORECASE,
)
QUANTIFIER_OR_STANDARD_RE = re.compile(
    r"(?:"
    r"\b\d+(?:[.,]\d+)?\s*(?:ms|s|sec|seconds?|segundos?|minutos?|min|h|hours?|horas?|%|mb|gb|kb|tb|req/s|rps|tps|users?|usu[aá]rios?|itens?|items?|linhas?|lines?|dias?|days?|px|rem|em)\b"
    r"|(?:<=|>=|<|>)\s*\d+"
    r"|\b(?:SLA|SLO|SLI|P95|P99|WCAG|ISO(?:\s*\d+)?|LGPD|GDPR|OWASP|TLS(?:\s*1\.[23])?|HTTPS|OAuth2?|JWT|RBAC|ABAC|AES-?256|SHA-?256|STRIDE|REST|gRPC|ACID)\b"
    r")",
    re.IGNORECASE,
)
