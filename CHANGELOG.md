# Changelog

## 4.0.0 — 2026-12-30
- Gates fail-closed: STE com núcleo da bmad-ste-enforcer v2.1.0 (LEXICAL_PASS, fase inválida exit 3, SKIPPED exit 4, dicionário ausente é erro, omissão por seção, anti-ReDoS); ui_code_gate reprova zero arquivos, bypass de sanitizer, handler inline, entidade em URL, supressão não auditável; manifesto exige relatório+hash para PASSED; catálogo NO_MATCH; forge rejeita NaN/Infinity.
- Dicionários derivados da ASD-STE100 removidos do HEAD e do histórico (reescrita); LICENSE/NOTICE adicionados.
- Claims rebaixados para heurísticas estáticas; sem certificação WCAG/CWV/STRIDE por grep.
- Detecção BMAD (bmad_detect.py): BMAD_OK/OUTDATED/ABSENT, integração /bmad-ux ou /bmad-agent-ux-designer, modo host sem BMAD.
- Fontes externas: emilkowalski/skills por consulta pinada sem clone (external_ref.py); GSAP, Impeccable, Anthropic frontend-design e Jakub Krehel incorporados em references/vendor/ com licença e commit. vercel-labs/web-design-guidelines não existe (404) e Motion não tem repo oficial de skills: lacunas registradas, nada inventado.
- Exemplos corrigidos: renderer Three.js completo, virtualização com janela móvel, timeout com erro recuperável, idempotência estável, fronteira que rejeita dado inválido, manifestos e tsconfig (tsc verde nos exemplos 02/03).
- CI GitHub Actions (clone manual SHA-256), evals adversariais, exit codes unificados 0/1/2/3/4, versão única em scripts/_version.py.
