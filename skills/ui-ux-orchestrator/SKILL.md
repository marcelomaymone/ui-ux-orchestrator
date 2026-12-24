---
name: ui-ux-orchestrator
description: >-
  Orchestrates end-to-end UI design, UX architecture, ASD-STE100 pre-code planning
  and specification artifacts, W3C DTCG design tokens, directional refinement
  (polish, distill, bolder, quieter, typeset), tactile GPU motion, STRIDE and SOLID
  secure frontend coding, and automated WCAG 2.2 AA and Core Web Vitals quality
  gates. Use whenever planning, specifying, designing, coding, refactoring,
  polishing, or auditing web interfaces, design systems, landing pages, or SaaS apps.
---

# UI/UX Orchestrator

Orquestra engenharia de interfaces com **especificações pré-código ASD-STE100**, **tokens W3C DTCG**, **codificação STRIDE e SOLID**, **motion GPU** e **auditoria WCAG 2.2 AA**.

## 1. Meta-Regras de Economia de Tokens e Zero-Omission

1. **Fonte Única da Verdade:** concentre toda memória visual em um único `docs/DESIGN_SYSTEM.md` (proibido criar `MASTER.md` ou `.interface-design/system.md`).
2. **Clarificação em Lote Único:** consolide todas as lacunas de negócio (`ASK_USER`) em um único turno com valores padrão explícitos.
3. **Leitura Enxuta de Scripts:** execute os scripts de `scripts/` e leia somente o sumário de `<= 10` linhas no `stdout`.
4. **Revelação Progressiva:** carregue exclusivamente o playbook de `references/` exigido pelo modo e pela fase ativa.

## 2. Roteamento Multimodal por Intenção (4 Modos)

| Modo | Intenção do Pedido | Referências Carregadas | Ferramentas Determinísticas |
| :--- | :--- | :--- | :--- |
| **`plan-build`** | Criar ou refatorar tela, fluxo ou componente | Conforme Tier (Seção 3) | `design_catalog.py`, `ste_linter.py`, `ui_code_gate.py` |
| **`refine`** | Aplicar `/polish`, `/distill`, `/bolder`, `/quieter` ou `/typeset` | [creative-direction.md](./references/creative-direction.md) e [motion-and-microinteractions.md](./references/motion-and-microinteractions.md) | `ui_code_gate.py --strict` |
| **`audit`** | Revisar PR, diff Git, acessibilidade, performance ou STRIDE | [quality-gates-a11y.md](./references/quality-gates-a11y.md) | `ui_code_gate.py --strict` e Chrome DevTools MCP |
| **`tokens`** | Criar ou migrar Design System para padrão W3C DTCG | [product-density-tokens.md](./references/product-density-tokens.md) e [ste-artifact-governance.md](./references/ste-artifact-governance.md) | `design_catalog.py` e `ste_linter.py --strict` |

## 3. Triagem de Porte em 3 Tiers (Gate 0 do Modo `plan-build`)

| Tier | Critério Objetivo de Escopo | Artefatos Pré-Código Exigidos |
| :--- | :--- | :--- |
| **Tier 1 (Hotfix)** | Ajuste `< 30` linhas em componente existente sem nova rota ou estado | Nenhum novo artefato; leia o `DESIGN_SYSTEM.md` local e avance ao Gate 5. |
| **Tier 2 (Feature)** | Nova tela ou fluxo em projeto com `DESIGN_SYSTEM.md` homologado | Gere e valide `docs/ui-ux/UI_SPEC.md` híbrido (Gates 1 a 4 unificados). |
| **Tier 3 (Greenfield)** | Novo produto, novo Design System ou épico multi-tela | Consulte `design_catalog.py` e valide `UX_PLAN.md`, `DESIGN_SYSTEM.md` e `UI_SPEC.md`. |

## 4. Esteira Determinística dos 7 Gates (`plan-build`)

### Gates 0 a 3 — Planejamento, Arquétipo e Tokens (`UX_PLAN.md` + `DESIGN_SYSTEM.md`)

1. Inspecione `docs/DESIGN_SYSTEM.md`, `DESIGN.md`, `components.json` ou folhas de tokens CSS no repositório alvo.
2. Classifique a superfície e carregue apenas um playbook visual:
   - **Perfil Expressivo** *(Landing, Marketing, E-commerce Vitrine, Editorial)*: leia [creative-direction.md](./references/creative-direction.md).
   - **Perfil Produto Denso** *(SaaS, Dashboard, DataGrid, Formulário, LMS, Workspace)*: leia [product-density-tokens.md](./references/product-density-tokens.md).
3. No **Tier 3**, consulte a vertical de mercado com contraste WCAG 2.2 AA pré-validado (`>= 4.5:1`):
   ```bash
   python3 <skill_dir>/scripts/design_catalog.py --query "<dominio>" --archetype "<Arquetipo>"
   ```
4. No **Tier 3**, leia [ste-artifact-governance.md](./references/ste-artifact-governance.md) e gere `UX_PLAN.md` ([UX_PLAN.template.md](./resources/UX_PLAN.template.md)) e `DESIGN_SYSTEM.md` ([DESIGN_SYSTEM.template.md](./resources/DESIGN_SYSTEM.template.md)).

### Gate 4 — Especificação dos 9 Estados, Contratos SOLID e STRIDE (`UI_SPEC.md`)

1. Nos **Tiers 2 e 3**, leia [ux-heuristics-and-copy.md](./references/ux-heuristics-and-copy.md) e instancie `docs/ui-ux/UI_SPEC.md` a partir de [UI_SPEC.template.md](./resources/UI_SPEC.template.md).
2. Especifique os **9 Estados Obrigatórios** (`Ideal`, `Empty`, `Loading`, `Error`, `Partial`, `Overflow`, `Interactive`, `Permission`, `Success`), tipos concretos com valor padrão explícito e matriz STRIDE.
3. Valide todos os artefatos Markdown gerados até obter `PASSED` (`exit 0`, máximo de 3 ciclos `AUTO_FIX`):
   ```bash
   python3 <skill_dir>/scripts/ste_linter.py --file <artefato.md> --phase auto --lang auto --strict
   ```

### Gate 5 — Codificação Direta Segura (STRIDE + SOLID + Web Moderna)

1. Leia [secure-coding-stride-solid.md](./references/secure-coding-stride-solid.md) antes de criar ou editar código.
2. Acione `modern-web-guidance` quando disponível para APIs modernas (`<dialog>`, `popover`, Container Queries, View Transitions) ou `generative_ui` para widgets demonstrativos.
3. Em repositórios com `components.json`, componha sobre primitivos `shadcn/ui` preservando foco nativo e tokens semânticos.
4. Aplique defesa STRIDE (zero `innerHTML` sem `DOMPurify`, validação de schema na fronteira, `AbortController` com timeout `<= 8000ms`, `debounce`, virtualização `> 100` itens e RBAC *fail-closed*).
5. Estruture código SOLID (SRP/DIP separando UI pura, hooks e gateways; OCP por composição; LSP preservando `ref` e atributos nativos; ISP sem `any`; *Discriminated Unions*).

### Gate 6 — Motion Tátil, Destilação e Quality Gate Final

1. Leia [motion-and-microinteractions.md](./references/motion-and-microinteractions.md) e anime apenas `transform`, `opacity` ou `clip-path` respeitando `prefers-reduced-motion`.
2. Execute o verificador estático pós-código e corrija violações até obter `PASSED` (`exit 0`):
   ```bash
   python3 <skill_dir>/scripts/ui_code_gate.py --path <arquivo_ou_pasta> --strict
   ```
3. Conclua o checklist de [quality-gates-a11y.md](./references/quality-gates-a11y.md) e, com servidor ativo, audite o DOM vivo via `a11y-debugging`, `debug-optimize-lcp` e `inspect-in-devtools`.
