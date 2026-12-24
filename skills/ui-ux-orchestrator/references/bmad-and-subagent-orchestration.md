# Orquestração Dual BMAD v7.3, Standalone e Subagentes `depth=1`

> Módulo carregado nos **Tiers 2 e 3** ou sempre que a `ui-ux-orchestrator` atuar como Maestra de tarefas paralelas ou sequenciais.

## 1. Matriz Comparativa (Caso 1 vs. Caso 2)

| Dimensão | Caso 1 — BMAD v7.3 Instalado | Caso 2 — Standalone (Sem BMAD) |
| :--- | :--- | :--- |
| **Detecção** | `orchestrator_manifest.py detect-env` detecta `_bmad/config.toml`. | `_bmad/config.toml` ausente no workspace. |
| **Aviso Inicial** | Carrega `resolve_config.py` e `resolve_customization.py`. | Sugere `/bmad setup` em 1 linha sem bloquear o fluxo. |
| **Momento no Planejamento** | Logo após o PRD (`bmad-agent-pm`), antes de Sally e Winston. | Diretamente antes da codificação de interface. |
| **Ideação Criativa** | Consome `ideas.md` ou aciona `/bmad-brainstorming` se aberta. | Executa triagem direta de lacunas em lote único. |
| **Handoff de Planejamento** | Despacha artefatos validados para Sally e Winston. | Entrega artefatos e `EXECUTIVE_SUMMARY.md` ao usuário. |
| **Fase de Codificação** | Idêntica ao Caso 2 com subagentes `depth=1` e testes finais. | Idêntica ao Caso 1 com subagentes `depth=1` e testes finais. |

---

## 2. Coreografia no Planejamento (Caso 1)

1. Execute `orchestrator_manifest.py detect-env --workspace .` para identificar o caso ativo e os artefatos existentes.
2. Inicie o manifesto em disco com `orchestrator_manifest.py init --feature "<nome>" --phase planning --tier <2|3>`.
3. Verifique se `ideas.md` de `/bmad-brainstorming` existe e leia apenas o sumário executivo para evitar estouro de contexto.
4. Gere `UX_PLAN.md`, `DESIGN_SYSTEM.md` Dual-Spec e `UI_SPEC.md` conforme o Tier classificado.
5. Execute `ste_linter.py --strict` em todos os artefatos Markdown gerados até obter `exit 0`.
6. Atualize o manifesto `orchestrator_manifest.py` com status `PASSED` para `ste_linter`, `stride`, `solid` e `wcag`.
7. Escolha o despacho de handoff conforme a dependência entre UX e arquitetura:
   - **Paralelo (`mode=parallel`):** despache `bmad-agent-ux-designer` (Sally) e `bmad-agent-architect` (Winston) juntos quando os contratos de API e tokens não colidirem em arquivos.
   - **Sequencial (`mode=sequential`):** execute Sally primeiro, revalide o `DESIGN_SYSTEM.md` com `ste_linter.py --strict` e acione Winston na sequência.
8. Execute `orchestrator_manifest.py verify-closeout` e `render-summary` para produzir `docs/ui-ux/EXECUTIVE_SUMMARY.md`.

---

## 3. Política de Subagentes e Anti-Estouro de Contexto

1. **Autorização Única por Sessão:** solicite permissão para subagentes `depth=1` antes da primeira onda nos Tiers 2 e 3.
2. **Isolamento de Arquivos:** proíba duas tarefas paralelas com interseção em `target_files`; o script `orchestrator_manifest.py plan-wave` bloqueia colisões com `exit 1`.
3. **Contrato de Retorno Enxuto:** exija que cada subagente devolva no máximo `15` linhas iniciando com `DONE`, `DONE_WITH_CONCERNS`, `NEEDS_CONTEXT` ou `BLOCKED`.
4. **Persistência Viva:** grave cada retorno em `docs/ui-ux/reviews/orchestration-state.json` via `record-task` para sobreviver a `/compact`.

---

## 4. Paridade na Fase de Codificação (Casos 1 e 2)

1. Leia `docs/DESIGN_SYSTEM.md` Dual-Spec e `docs/ui-ux/UI_SPEC.md`. Carregue apenas os playbooks necessários para a fatia ativa.
2. Organize ondas de codificação em fatias disjuntas (ex.: Tokens e CSS, Factory 3D, Componentes React e Testes).
3. Exija `PASSED` em `ui_code_gate.py --strict` para todos os arquivos produzidos.
4. Execute a suíte de testes do repositório (unitários, integração ou E2E) e audite o DOM vivo quando houver servidor ativo.
5. Registre `ui_code_gate` e `project_tests` como `PASSED` em `orchestrator_manifest.py` antes de executar `verify-closeout`.
6. Gere e apresente `docs/ui-ux/EXECUTIVE_SUMMARY.md` com status final e arquivos modificados.
