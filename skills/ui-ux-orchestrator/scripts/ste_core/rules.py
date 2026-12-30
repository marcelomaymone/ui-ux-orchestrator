"""Motor de regras determinísticas ASD-STE100 Issue 9."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from ste_core.constants import (
    COMMON_EN_STOPWORDS,
    EN_EXCLUSIVE_STOPWORDS,
    ENG_OMISSION_PATTERNS,
    FALLBACK_RE,
    MULTI_ACTION_RE,
    NOMINALIZATION_RE,
    OPTIONAL_RE,
    PASSIVE_VOICE_RE,
    PT_APPROVED_ADJECTIVES,
    PT_LANGUAGE_STOPWORDS,
    PT_MULTI_ACTION_RE,
    PT_NON_PARTICIPLE_IDO,
    PT_OMISSION_PATTERNS,
    PT_PASSIVE_VOICE_RE,
    URL_RE,
    QUANTIFIER_OR_STANDARD_RE,
    VAGUE_ADJECTIVE_EN_RE,
    VAGUE_ADJECTIVE_PT_RE,
    WORD_LIMITS,
)
from ste_core.dictionary import DictionaryLoadError, load_dictionary_bundle, resolve_dictionary_path
from ste_core.levels import check_artifact_graph, check_phase_schema, check_semantic, is_structured_open_question
from ste_core.language import detect_language
from ste_core.phases import check_phase_omissions, resolve_phase
from ste_core.remediation import classify_violation, summarize_remediation
from ste_core.segments import (
    LintSegment,
    _strip_markdown_links,
    extract_segments,
    mask_allowed_slash_tokens,
    strip_frontmatter_and_code_blocks,
    strip_inline_code,
)


class STELinter:
    """Motor de auditoria determinística ASD-STE100 Issue 9."""

    def __init__(
        self,
        dictionary_path: str | None = None,
        mode: str = "procedural",
        lang: str = "eng-US",
        check_level: str = "fast",
        graph_dir: str | None = None,
    ) -> None:
        self._validate_config(mode, lang)
        if check_level not in ("fast", "gate", "deep"):
            raise ValueError(f"Unsupported check level '{check_level}'. Expected fast, gate, or deep.")
        self.mode = mode
        self.check_level = check_level
        self.graph_dir = graph_dir
        self.requested_lang = lang
        self.lang = lang
        base_lang = "eng-US" if lang == "auto" else lang
        self.max_words = WORD_LIMITS[base_lang][mode]
        self.max_table_words = WORD_LIMITS[base_lang]["procedural"]
        self.dict_path = resolve_dictionary_path(dictionary_path)
        # Fail-closed: --dict explícito inexistente é erro fatal em qualquer idioma;
        # bundle vazio em eng-US é erro fatal (nunca PASSED sem léxico).
        if dictionary_path is not None and not self.dict_path.is_file():
            raise DictionaryLoadError(
                f"Dictionary not found: {dictionary_path} (dictionary_status=MISSING)."
            )
        self.bundle = load_dictionary_bundle(self.dict_path)
        if lang == "eng-US" and self.bundle.status == "MISSING":
            raise DictionaryLoadError(
                f"Dictionary bundle is empty or missing at {self.dict_path} "
                "(dictionary_status=MISSING); refusing to lint eng-US without a lexicon."
            )
        self.omission_patterns = PT_OMISSION_PATTERNS if base_lang == "pt-BR" else ENG_OMISSION_PATTERNS
        self._banned_lookup, self._banned_regex = self._build_banned_matcher()
        self._banned_pt_regex = self._build_banned_pt_matcher()

    @staticmethod
    def _validate_config(mode: str, lang: str) -> None:
        valid_set = set(WORD_LIMITS) | {"auto"}
        if lang not in valid_set:
            valid_langs = ", ".join(sorted(valid_set))
            raise ValueError(f"Unsupported language '{lang}'. Expected one of: {valid_langs}.")
        ref_lang = "eng-US" if lang == "auto" else lang
        if mode not in WORD_LIMITS[ref_lang]:
            valid_modes = ", ".join(sorted(WORD_LIMITS[ref_lang]))
            raise ValueError(f"Unsupported mode '{mode}' for language '{lang}'. Expected one of: {valid_modes}.")

    @staticmethod
    def _generate_inflections(base_term: str) -> list[str]:
        candidates = [
            f"{base_term}s",
            f"{base_term}es",
            f"{base_term}ed",
            f"{base_term}d",
            f"{base_term}ing",
        ]
        if base_term.endswith("e") and len(base_term) > 2:
            candidates.append(f"{base_term[:-1]}ing")
        return candidates

    def _build_banned_matcher(self) -> tuple[dict[str, str], re.Pattern[str] | None]:
        # Pré-compilar uma única regex para termos banidos e suas flexões regulares visando performance O(N)
        lookup: dict[str, str] = {term: term for term in self.bundle.banned_synonyms}
        for base_term in sorted(self.bundle.banned_synonyms):
            if not re.fullmatch(r"[a-z]{2,}", base_term):
                continue
            for inflected in self._generate_inflections(base_term):
                if inflected not in self.bundle.approved_terms and inflected not in lookup:
                    lookup[inflected] = base_term

        if not lookup:
            return lookup, None

        # Ordenar do maior para o menor para garantir match mais longo na alternância regex
        sorted_terms = sorted(lookup.keys(), key=len, reverse=True)
        joined = "|".join(re.escape(term) for term in sorted_terms)
        return lookup, re.compile(rf"\b(?:{joined})\b", re.IGNORECASE)

    def _build_banned_pt_matcher(self) -> re.Pattern[str] | None:
        """Matcher dos sinônimos banidos pt-BR do dicionário UI/UX."""
        if not self.bundle.banned_synonyms_pt:
            return None
        sorted_terms = sorted(self.bundle.banned_synonyms_pt.keys(), key=len, reverse=True)
        joined = "|".join(re.escape(term) for term in sorted_terms)
        return re.compile(rf"\b(?:{joined})\b", re.IGNORECASE)

    @staticmethod
    def count_words(text: str) -> int:
        """Conta palavras lexicais ignorando código inline e URLs de links Markdown."""
        no_code = strip_inline_code(text)
        no_links = _strip_markdown_links(no_code)
        # Hífen e underscore separam palavras para o limite; apóstrofo interno não (don't = 1).
        return len(re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]+(?:'[A-Za-zÀ-ÖØ-öø-ÿ]+)?", no_links))

    @staticmethod
    def _make_violation(
        line: int,
        context: str,
        rule: str,
        severity: str,
        token: str,
        message: str,
        suggestion: str,
    ) -> dict[str, Any]:
        return {
            "line": line,
            "context": context,
            "rule": rule,
            "severity": severity,
            "token": token,
            "message": message,
            "suggestion": suggestion,
        }

    def _check_language_compliance(self, clean_text: str, effective_lang: str) -> list[dict[str, Any]]:
        lexical_text = URL_RE.sub(" ", strip_inline_code(_strip_markdown_links(clean_text)))
        tokens = re.findall(r"\b[A-Za-zÀ-ÖØ-öø-ÿ]+\b", lexical_text.lower())
        if not tokens:
            return []

        if effective_lang == "eng-US":
            pt_hits = sum(1 for tok in tokens if tok in PT_LANGUAGE_STOPWORDS)
            density = pt_hits / len(tokens)
            if density > 0.05:
                return [
                    self._make_violation(
                        line=1,
                        context="prose",
                        rule="NON_COMPLIANT_LANGUAGE",
                        severity="ERROR",
                        token="pt-BR",
                        message=f"Portuguese stopword density ({density:.1%}) exceeds 5% threshold in eng-US mode.",
                        suggestion="Rewrite technical specification strictly in eng-US (ASD-STE100).",
                    )
                ]
        elif effective_lang == "pt-BR":
            en_hits = sum(1 for tok in tokens if tok in EN_EXCLUSIVE_STOPWORDS)
            density = en_hits / len(tokens)
            if density > 0.15:
                return [
                    self._make_violation(
                        line=1,
                        context="prose",
                        rule="NON_COMPLIANT_LANGUAGE",
                        severity="ERROR",
                        token="eng-US",
                        message=f"English stopword density ({density:.1%}) exceeds 15% threshold in pt-BR mode.",
                        suggestion="Rewrite technical specification strictly in pt-BR.",
                    )
                ]
        return []

    @staticmethod
    def _is_known_inflection(word: str, known: set[str] | frozenset[str]) -> bool:
        candidates: list[str] = []
        if word.endswith("s"):
            candidates.append(word[:-1])
        if word.endswith("es"):
            candidates.append(word[:-2])
        if word.endswith("ed"):
            candidates.extend((word[:-2], word[:-1]))
        if word.endswith("ing"):
            candidates.extend((word[:-3], word[:-3] + "e"))
        return any(cand in known for cand in candidates)

    def _collect_unknown_terms(self, clean_text: str, effective_lang: str) -> list[str] | None:
        # None = checagem não executada (pt-BR sem léxico ou bundle ausente), nunca 0 disfarçado.
        if effective_lang == "pt-BR" or not self.bundle.approved_terms:
            return None
        masked = mask_allowed_slash_tokens(strip_inline_code(_strip_markdown_links(clean_text)))
        tokens = re.findall(r"\b[A-Za-z]{3,}\b", masked)
        known = self.bundle.approved_terms | set(self.bundle.banned_synonyms.keys())
        unknown: set[str] = set()

        for tok in tokens:
            low = tok.lower()
            if low in COMMON_EN_STOPWORDS or low in known or self._is_known_inflection(low, known):
                continue
            unknown.add(low)

        return sorted(unknown)

    def _check_sentence_length(self, seg: LintSegment, effective_lang: str) -> list[dict[str, Any]]:
        if seg.is_table_header:
            return []
        max_table = WORD_LIMITS[effective_lang]["procedural"]
        max_prose = WORD_LIMITS[effective_lang][self.mode]
        limit = max_table if seg.context == "table" else max_prose
        wc = self.count_words(seg.text)
        if wc <= limit:
            return []
        return [
            self._make_violation(
                line=seg.line,
                context=seg.context,
                rule="SENTENCE_LENGTH_LIMIT",
                severity="ERROR",
                token=str(wc),
                message=f"Sentence exceeds {limit} words ({wc} words found).",
                suggestion="Split compound text into sequential single-verb steps.",
            )
        ]

    def _check_omission_tokens(self, seg: LintSegment, lexical_text: str, effective_lang: str) -> list[dict[str, Any]]:
        # deep: open_question estruturada (owner/due/blocking) substitui TBD/pendente banido
        if self.check_level == "deep" and is_structured_open_question(seg.text):
            return []
        violations: list[dict[str, Any]] = []
        patterns = PT_OMISSION_PATTERNS if effective_lang == "pt-BR" else ENG_OMISSION_PATTERNS
        for pattern in patterns:
            match = re.search(pattern, lexical_text, re.IGNORECASE)
            if match:
                tok = match.group(0)
                violations.append(
                    self._make_violation(
                        line=seg.line,
                        context=seg.context,
                        rule="BANNED_OMISSION_TOKEN",
                        severity="ERROR",
                        token=tok,
                        message=f"Omission token '{tok}' detected.",
                        suggestion="Specify concrete value, parameter, or finite enumerated list.",
                    )
                )
        return violations

    def _check_banned_synonyms(self, seg: LintSegment, lexical_text: str, effective_lang: str) -> list[dict[str, Any]]:
        if effective_lang == "pt-BR":
            # Sinônimos banidos pt-BR do dicionário UI/UX (extensão da Skill).
            if self._banned_pt_regex is None:
                return []
            pt_violations: list[dict[str, Any]] = []
            for match in self._banned_pt_regex.finditer(lexical_text):
                tok = match.group(0)
                rep = self.bundle.banned_synonyms_pt.get(tok.lower())
                if rep is None:
                    continue
                pt_violations.append(
                    self._make_violation(
                        line=seg.line, context=seg.context,
                        rule="BANNED_DICTIONARY_SYNONYM", severity="WARNING",
                        token=tok,
                        message=f"Termo não aprovado '{tok}' detectado. Utilize '{rep}'.",
                        suggestion=f"Substituir '{tok}' pelo termo canônico '{rep}'.",
                    )
                )
            return pt_violations
        if effective_lang != "eng-US" or self._banned_regex is None:
            return []
        violations: list[dict[str, Any]] = []
        for match in self._banned_regex.finditer(lexical_text):
            tok = match.group(0)
            base_term = self._banned_lookup.get(tok.lower())
            if base_term is None:
                continue
            rep = self.bundle.banned_synonyms[base_term]["approved_replacement"]
            violations.append(
                self._make_violation(
                    line=seg.line,
                    context=seg.context,
                    rule="BANNED_DICTIONARY_SYNONYM",
                    severity="WARNING",  # L0 consultivo: léxico derivado tem ruído de extração; --strict eleva
                    token=tok,
                    message=f"Unapproved term '{tok}' detected. Use '{rep}'.",
                    suggestion=f"Replace '{tok}' with approved term '{rep}'.",
                )
            )
        return violations

    def _check_slash_connectors(self, seg: LintSegment, raw_text: str) -> list[dict[str, Any]]:
        slash_target = mask_allowed_slash_tokens(strip_inline_code(_strip_markdown_links(raw_text.replace("／", "/"))))
        return [
            self._make_violation(
                line=seg.line,
                context=seg.context,
                rule="BANNED_SLASH_CONNECTOR",
                severity="WARNING",
                token=match.group(1),
                message=f"Ambiguous slash connector '{match.group(1)}' detected.",
                suggestion="Replace '/' with explicit conjunction 'and' or 'or'.",
            )
            for match in re.finditer(r"(?=\b([A-Za-zÀ-ÖØ-öø-ÿ]+/[A-Za-zÀ-ÖØ-öø-ÿ]+)\b)", slash_target)
        ]

    def _check_multi_action(self, seg: LintSegment, lexical_text: str, effective_lang: str) -> list[dict[str, Any]]:
        if self.mode != "procedural" or seg.context != "step":
            return []
        pattern = PT_MULTI_ACTION_RE if effective_lang == "pt-BR" else MULTI_ACTION_RE
        m_multi = pattern.search(lexical_text)
        if not m_multi:
            return []
        tok = m_multi.group(0).strip()
        return [
            self._make_violation(
                line=seg.line,
                context="step",
                rule="MULTI_ACTION_STEP",
                severity="ERROR",
                token=tok,
                message=f"Compound action '{tok}' detected in procedural step.",
                suggestion="Split into sequential numbered steps with one verb each.",
            )
        ]

    @staticmethod
    def _deaccent(word: str) -> str:
        decomposed = unicodedata.normalize("NFKD", word.lower())
        return "".join(ch for ch in decomposed if not unicodedata.combining(ch))

    def _check_passive_voice(self, seg: LintSegment, lexical_text: str, effective_lang: str) -> list[dict[str, Any]]:
        violations: list[dict[str, Any]] = []
        if effective_lang == "pt-BR":
            approved = {self._deaccent(w) for w in PT_APPROVED_ADJECTIVES | self.bundle.approved_adjectives_pt}
            for m_pass in PT_PASSIVE_VOICE_RE.finditer(lexical_text):
                word = self._deaccent(m_pass.group(1))
                if not re.search(r"(?:ado|ada|ados|adas|ido|ida|idos|idas)$", word):
                    continue
                if word in PT_NON_PARTICIPLE_IDO or word in approved:
                    continue
                phrase = m_pass.group(0)
                violations.append(
                    self._make_violation(
                        line=seg.line, context=seg.context,
                        rule="PASSIVE_VOICE_SUSPECT", severity="WARNING",
                        token=phrase,
                        message=f"Voz passiva suspeita '{phrase}' detectada.",
                        suggestion="Reescrever a frase na voz ativa com ator explícito.",
                    )
                )
            return violations

        for m_pass in PASSIVE_VOICE_RE.finditer(lexical_text):
            participle = m_pass.group("part").lower()
            aux = m_pass.group("aux").lower()
            strong = (
                bool(m_pass.group("adv"))
                or aux.startswith(("get", "got"))
                or "been" in aux
                or any(aux.startswith(m) for m in ("must", "should", "shall", "will", "would", "can", "could", "may", "might"))
            )
            # Estado adjetivado simples ("is configured") é tolerado; marcador forte
            # (modal+be, get-passive, been, advérbio interposto) sempre sinaliza.
            if not strong and participle in self.bundle.approved_adjectives:
                continue
            phrase = m_pass.group(0)
            violations.append(
                self._make_violation(
                    line=seg.line, context=seg.context,
                    rule="PASSIVE_VOICE_SUSPECT", severity="WARNING",
                    token=phrase,
                    message=f"Passive voice suspect '{phrase}' detected.",
                    suggestion="Rewrite sentence in active voice with explicit actor.",
                )
            )
        return violations

    def _check_nominalizations(self, seg: LintSegment, lexical_text: str, effective_lang: str) -> list[dict[str, Any]]:
        if effective_lang != "eng-US":
            return []
        violations: list[dict[str, Any]] = []
        for m_nom in NOMINALIZATION_RE.finditer(lexical_text):
            word = m_nom.group(1)
            low = word.lower()
            if low in self.bundle.approved_nouns or low.removesuffix("s") in self.bundle.approved_nouns:
                continue
            violations.append(
                self._make_violation(
                    line=seg.line,
                    context=seg.context,
                    rule="NOMINALIZATION_DETECTED",
                    severity="WARNING",
                    token=word,
                    message=f"Nominalization suspect '{word}' detected.",
                    suggestion="Replace nominalization with direct approved action verb.",
                )
            )
        return violations

    def _check_inline_fallback(self, seg: LintSegment, lexical_text: str) -> list[dict[str, Any]]:
        if OPTIONAL_RE.search(lexical_text) and not FALLBACK_RE.search(lexical_text):
            return [
                self._make_violation(
                    line=seg.line,
                    context=seg.context,
                    rule="MISSING_FALLBACK_OR_TYPE",
                    severity="ERROR",
                    token="optional",
                    message="Optional parameter lacks explicit default or fallback value.",
                    suggestion="Declare explicit default or fallback value in the same statement.",
                )
            ]
        return []

    def _check_vague_adjectives(self, seg: LintSegment, lexical_text: str, effective_lang: str) -> list[dict[str, Any]]:
        if seg.is_table_header or QUANTIFIER_OR_STANDARD_RE.search(lexical_text):
            return []
        vague_re = VAGUE_ADJECTIVE_PT_RE if effective_lang == "pt-BR" else VAGUE_ADJECTIVE_EN_RE
        violations: list[dict[str, Any]] = []
        seen: set[str] = set()
        for match in vague_re.finditer(lexical_text):
            tok = match.group(1)
            low = tok.lower()
            if low in seen:
                continue
            seen.add(low)
            if effective_lang == "pt-BR":
                msg = f"Termo subjetivo '{tok}' sem métrica ou critério verificável."
                sug = f"Substituir '{tok}' por métrica objetiva (ex.: latência <= 200 ms, SLA 99.9%)."
            else:
                msg = f"Vague term '{tok}' lacks verifiable metric or standard."
                sug = f"Replace '{tok}' with an objective metric (for example, latency <= 200 ms, SLA 99.9%)."
            violations.append(
                self._make_violation(
                    line=seg.line,
                    context=seg.context,
                    rule="VAGUE_ADJECTIVE_NO_METRIC",
                    severity="WARNING",
                    token=tok,
                    message=msg,
                    suggestion=sug,
                )
            )
        return violations

    def _lint_segment(self, seg: LintSegment, check_fallback_inline: bool, effective_lang: str) -> list[dict[str, Any]]:
        raw_text = seg.text
        lexical_text = strip_inline_code(_strip_markdown_links(raw_text))
        violations: list[dict[str, Any]] = []
        violations.extend(self._check_sentence_length(seg, effective_lang))
        violations.extend(self._check_omission_tokens(seg, lexical_text, effective_lang))
        violations.extend(self._check_banned_synonyms(seg, lexical_text, effective_lang))
        violations.extend(self._check_slash_connectors(seg, raw_text))
        violations.extend(self._check_multi_action(seg, lexical_text, effective_lang))
        violations.extend(self._check_passive_voice(seg, lexical_text, effective_lang))
        violations.extend(self._check_nominalizations(seg, lexical_text, effective_lang))
        violations.extend(self._check_vague_adjectives(seg, lexical_text, effective_lang))
        if check_fallback_inline:
            violations.extend(self._check_inline_fallback(seg, lexical_text))
        return violations

    def _check_table_issues(
        self,
        table_rows: list[tuple[int, str]],
        table_type_issues: list[tuple[int, str]],
    ) -> list[dict[str, Any]]:
        violations: list[dict[str, Any]] = []
        for line_no, token in table_type_issues:
            violations.append(
                self._make_violation(
                    line=line_no,
                    context="table",
                    rule="MISSING_FALLBACK_OR_TYPE",
                    severity="ERROR",
                    token=token,
                    message=f"Table type column has invalid or missing concrete type '{token}'.",
                    suggestion="Declare a concrete data type (for example, string, integer, boolean).",
                )
            )
        for line_no, row_text in table_rows:
            row_lexical = strip_inline_code(_strip_markdown_links(row_text))
            if OPTIONAL_RE.search(row_lexical) and not FALLBACK_RE.search(row_lexical):
                violations.append(
                    self._make_violation(
                        line=line_no,
                        context="table",
                        rule="MISSING_FALLBACK_OR_TYPE",
                        severity="ERROR",
                        token="optional",
                        message="Optional table entry lacks explicit default or fallback value.",
                        suggestion="Declare explicit default or fallback value in the table row.",
                    )
                )
        return violations

    @staticmethod
    def _compute_verdict(errors: int, warnings: int, strict: bool, unknown_count: int = 0) -> tuple[str, int]:
        """Veredito lexical. Compatibilidade: o antigo PASSED virou LEXICAL_PASS
        (payload traz legacy_status="PASSED"); consumidores devem usar exit_code.
        unknown_terms>0: LEXICAL_PASS_WITH_UNKNOWN_TERMS exit 2; em --strict, FAILED exit 1."""
        if errors > 0 or (strict and (warnings > 0 or unknown_count > 0)):
            return "FAILED", 1
        if warnings > 0:
            return "WARNING", 2
        if unknown_count > 0:
            return "LEXICAL_PASS_WITH_UNKNOWN_TERMS", 2
        return "LEXICAL_PASS", 0

    @staticmethod
    def _aggregate_violations(violations: list[dict[str, Any]], cap: int = 200) -> tuple[list[dict[str, Any]], bool]:
        """Agrega violações idênticas (regra+token+severidade) com occurrences e
        linhas de exemplo; teto de grupos no relatório com truncated=True."""
        groups: dict[tuple[str, str, str], dict[str, Any]] = {}
        order: list[tuple[str, str, str]] = []
        for v in violations:
            key = (v["rule"], str(v.get("token", "")), v["severity"])
            if key not in groups:
                entry = dict(v)
                entry["occurrences"] = 0
                entry["lines"] = []
                groups[key] = entry
                order.append(key)
            entry = groups[key]
            entry["occurrences"] += 1
            if len(entry["lines"]) < 5 and v["line"] not in entry["lines"]:
                entry["lines"].append(v["line"])
        aggregated = [groups[k] for k in order]
        truncated = len(aggregated) > cap
        return aggregated[:cap], truncated

    def lint_text(
        self,
        text: str,
        strict: bool = False,
        phase: str = "none",
        file_path: str | None = None,
    ) -> dict[str, Any]:
        """Auditoria completa. Status de sucesso é LEXICAL_PASS (antes PASSED;
        legacy_status preserva o nome antigo). SKIPPED_OUT_OF_SCOPE sai com exit 4,
        fase inválida com exit 3, entrada vazia é erro."""
        text = unicodedata.normalize("NFC", text)
        if not text.strip():
            raise ValueError("Empty input: nothing to lint.")
        resolution = resolve_phase(file_path=file_path, text=text, requested_phase=phase)
        if not resolution.in_scope:
            is_invalid = resolution.scope_status == "INVALID_PHASE"
            return {
                "report_type": "ste-lint-report",
                "schema_version": 2,
                "status": "INVALID_PHASE" if is_invalid else "SKIPPED_OUT_OF_SCOPE",
                "legacy_status": "SKIPPED_OUT_OF_SCOPE",
                "mode": self.mode,
                "check_level": self.check_level,
                "lang": self.requested_lang,
                "detected_lang": self.requested_lang if self.requested_lang != "auto" else "eng-US",
                "dictionary_status": self.bundle.status,
                "phase": None,
                "scope_status": resolution.scope_status,
                "scope_reason": resolution.reason,
                "exit_code": 3 if is_invalid else 4,
                "summary": {"errors": 0, "warnings": 0, "unknown_terms": None},
                "violations": [],
                "violations_total": 0,
                "violations_truncated": False,
                "unknown_terms": None,
                "phase_omissions": [],
                "remediation_summary": {
                    "auto_fix_count": 0,
                    "ask_user_count": 0,
                    "escalation_reasons": [],
                },
            }

        effective_lang = detect_language(text) if self.requested_lang == "auto" else self.requested_lang
        if effective_lang == "eng-US" and self.bundle.status == "MISSING":
            raise DictionaryLoadError(
                f"Dictionary bundle is empty or missing at {self.dict_path} "
                "(dictionary_status=MISSING); refusing to lint eng-US without a lexicon."
            )
        clean_text = strip_frontmatter_and_code_blocks(text)
        segments, table_rows, table_type_issues = extract_segments(text)

        violations: list[dict[str, Any]] = []
        violations.extend(self._check_language_compliance(clean_text, effective_lang))
        for seg in segments:
            violations.extend(
                self._lint_segment(seg, check_fallback_inline=seg.context != "table", effective_lang=effective_lang)
            )
        violations.extend(self._check_table_issues(table_rows, table_type_issues))

        phase_omissions: list[dict[str, Any]] = []
        if resolution.phase is not None:
            phase_omissions = check_phase_omissions(resolution.phase, clean_text, effective_lang)
            violations.extend(phase_omissions)

        if self.check_level in ("gate", "deep"):
            violations.extend(check_phase_schema(resolution.phase, text, effective_lang))
            if self.graph_dir:
                violations.extend(check_artifact_graph(self.graph_dir))
        if self.check_level == "deep":
            violations.extend(check_semantic(text, effective_lang))

        severity_rank = {"ERROR": 0, "WARNING": 1}
        violations.sort(key=lambda v: (severity_rank.get(v["severity"], 2), v["line"], v["rule"], str(v.get("token", ""))))

        errors = sum(1 for v in violations if v["severity"] == "ERROR")
        warnings = sum(1 for v in violations if v["severity"] == "WARNING")
        violations_total = len(violations)
        aggregated, truncated = self._aggregate_violations(violations)
        enriched_violations = [classify_violation(v, effective_lang) for v in aggregated]
        remediation_summary = summarize_remediation(enriched_violations)

        unknown_terms = self._collect_unknown_terms(clean_text, effective_lang)
        unknown_count = len(unknown_terms) if unknown_terms is not None else 0
        status, exit_code = self._compute_verdict(errors, warnings, strict, unknown_count)
        legacy_status = "PASSED" if status.startswith("LEXICAL_PASS") else status

        return {
            "report_type": "ste-lint-report",
            "schema_version": 2,
            "status": status,
            "legacy_status": legacy_status,
            "mode": self.mode,
            "check_level": self.check_level,
            "lang": effective_lang,
            "detected_lang": effective_lang,
            "dictionary_status": self.bundle.status,
            "phase": resolution.phase,
            "scope_status": resolution.scope_status,
            "scope_reason": resolution.reason,
            "exit_code": exit_code,
            "summary": {
                "errors": errors,
                "warnings": warnings,
                "unknown_terms": len(unknown_terms) if unknown_terms is not None else None,
            },
            "violations": enriched_violations,
            "violations_total": violations_total,
            "violations_truncated": truncated,
            "unknown_terms": unknown_terms,
            "phase_omissions": [v["token"] for v in phase_omissions],
            "remediation_summary": remediation_summary,
        }
