---
id: 1
type: epic
title: Encerramento de Produção da Skill ui-ux-orchestrator v3.1.0
status: done
version: 3.1.0
closed_at: 2026-12-24
owner: Sofia (Product Owner)
---

# Epic — Encerramento de Produção (`ui-ux-orchestrator` v3.1.0)

## Resumo Executivo

A Skill **`ui-ux-orchestrator` v3.1.0** está encerrada, homologada e pronta para produção. Todos os invariantes de engenharia definidos em [AGENTS.md](../../AGENTS.md) permanecem ativos e verificados.

## Escopo Encerrado (Dentro do Escopo)

- **Governança pré-código ASD-STE100:** `SKILL.md` abaixo de 2.000 tokens e 100% dos arquivos Markdown da Skill com `errors=0` e `warnings=0` no `ste_linter.py --strict`.
- **Orquestração Dual BMAD v7.3 e Standalone:** integração pós-PRD com Sally (`bmad-agent-ux-designer`) e Winston (`bmad-agent-architect`), mais modo isolado não-bloqueante.
- **5 ferramentas determinísticas Python 3.10+ stdlib (zero `pip`):** `orchestrator_manifest.py`, `design_catalog.py`, `ste_linter.py`, `threejs_forge.py` e `ui_code_gate.py`.
- **Hardening v3.1.0 e auditoria de checklist (15/15):** scanner balanceado de tags, remoção de comentários preservando linhas, proteção contra symlinks, Circuit Breaker (máx. 2 ciclos de autocorreção), fallback `RUNTIME_AUDIT: SKIPPED_NO_MCP` e fronteira de regex `TOKEN_FILE_RE`.
- **Organização e higiene de repositório:** remoção de `.DS_Store`, caches e `prompt_de_refatora_o_antigravity_ui_ux_orchestrator.md`; renomeação de `docs/research/` para `docs/pesquisa/roteiro_original_sop.md` (`snake_case` em pt-BR).

## Fora do Escopo (Decisões Registradas em 2026-12-24)

- Remoção da pasta `tests/`: **mantida** no `HEAD` para cumprir o gate obrigatório de regressão do `AGENTS.md` (decisão do proprietário).
- Renomeação de `skills/ui-ux-orchestrator/`, `SKILL.md`, `bmod.toml`, `customize.toml` e `help/routing.toml`: **mantidos** por contrato do ecossistema Antigravity/BMAD e symlink global.

## Rastreabilidade Git

| Commit | Marco | Estado |
| :--- | :--- | :--- |
| `527e891` | Início do planejamento | Concluído |
| `d76d62f` | Skill pronta, antes da adaptação BMAD | Concluído |
| `5f284ff` | Pronta para homologação | Concluído |
| `24a8bf1` | Homologado (v3.1.0 + auditoria 15/15) | Concluído |
| `HEAD` | Encerramento de produção e alinhamento BMAD v3.1.0 (tag `v3.1.0`) | Concluído |

## Critérios de Aceite (Done)

- [x] `python3 -m unittest discover -s tests -v` passa 100%.
- [x] `ste_linter.py --file skills/ui-ux-orchestrator/SKILL.md --phase auto --lang auto --strict` retorna `PASSED` (`errors=0`, `warnings=0`).
- [x] `ui_code_gate.py --path skills/ui-ux-orchestrator/examples --strict` retorna `PASSED` (`errors=0`, `warnings=0`).
- [x] Metadados BMAD (`bmod.toml`, `help/routing.toml`, `_bmad/custom/config.toml`, `_bmad/custom/rules.toml`) e `orchestrator_manifest.py` alinhados em `3.1.0`.
- [x] Árvore limpa de temporários, caches e arquivos órfãos.
