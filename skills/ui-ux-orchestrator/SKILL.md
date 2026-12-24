---
name: ui-ux-orchestrator
description: >-
  Orchestrates end-to-end UI design, UX architecture, ASD-STE100 pre-code planning
  and specification artifacts, Dual-Spec W3C DTCG and Sally DESIGN.md tokens,
  BMAD v7.3 and standalone subagent coordination, directional refinement, GSAP and
  Motion choreography, procedural Three.js 3D, STRIDE and SOLID secure coding,
  and automated WCAG 2.2 AA and Core Web Vitals quality gates. Use whenever
  planning, specifying, designing, coding, refactoring, polishing, or auditing
  web interfaces, design systems, landing pages, 3D showcases, or SaaS apps.
---

# UI/UX Orchestrator (v3.0.0)

Orquestra engenharia de interfaces nos modos **BMAD (Caso 1)** e **Standalone (Caso 2)** com **ASD-STE100** e **Dual-Spec `DESIGN_SYSTEM.md`**. Garante contratos **STRIDE e SOLID**, **GSAP**, **Motion Choreography**, **Three.js procedural** e **WCAG 2.2 AA**.

## 1. Detecção Dual de Ambiente e Regras de Contexto

1. Execute `python3 <skill_dir>/scripts/orchestrator_manifest.py detect-env --workspace .` na ativação.
2. **Caso 1 (BMAD instalado):** leia `resolve_config.py` e `resolve_customization.py`, atue após o PRD e entregue artefatos aprovados (STE, STRIDE e SOLID) para `/bmad-agent-ux-designer` e `/bmad-agent-architect`.
3. **Caso 2 (Sem BMAD):** recomende `/bmad setup` em 1 linha sem bloquear o fluxo e entregue artefatos e `EXECUTIVE_SUMMARY.md` diretamente ao usuário.
4. **Fonte Única da Verdade:** mantenha toda memória visual em `docs/DESIGN_SYSTEM.md` Dual-Spec (proibido criar `MASTER.md` ou `.interface-design/system.md`).
5. **Economia de Tokens:** leia somente o sumário de `<= 10` linhas de cada script e respostas de `<= 15` linhas por subagente.

## 2. Roteamento Multimodal (4 Modos) e Playbooks Sob Demanda

| Modo | Intenção do Pedido | Referências Principais | Ferramentas Determinísticas |
| :--- | :--- | :--- | :--- |
| **`plan-build`** | Criar ou refatorar tela, fluxo, cena 3D ou componente | Conforme Tier e demanda | `orchestrator_manifest.py`, `design_catalog.py`, `ste_linter.py`, `threejs_forge.py`, `ui_code_gate.py` |
| **`refine`** | Aplicar `/polish`, `/distill`, `/bolder`, `/quieter` ou `/typeset` | [creative-direction.md](./references/creative-direction.md), [gsap-and-motion-direction.md](./references/gsap-and-motion-direction.md) | `ui_code_gate.py --strict` |
| **`audit`** | Revisar PR, diff Git, acessibilidade, performance, WebGL ou STRIDE | [quality-gates-a11y.md](./references/quality-gates-a11y.md) | `ui_code_gate.py --strict` e Chrome DevTools MCP |
| **`tokens`** | Criar ou migrar Design System Dual-Spec (W3C DTCG e Sally) | [product-density-tokens.md](./references/product-density-tokens.md), [ste-artifact-governance.md](./references/ste-artifact-governance.md) | `design_catalog.py --export-design-md`, `ste_linter.py --strict` |

## 3. Triagem em 3 Tiers e Política de Subagentes (`depth=1`)

| Tier | Critério Objetivo | Artefatos e Execução |
| :--- | :--- | :--- |
| **Tier 1 (Hotfix)** | Ajuste `< 30` linhas sem nova rota ou estado | Execução inline sem novo artefato; avance ao Gate 5. |
| **Tier 2 (Feature)** | Nova tela ou fluxo com `DESIGN_SYSTEM.md` existente | `docs/ui-ux/UI_SPEC.md`; subagentes `depth=1` se autorizados. |
| **Tier 3 (Greenfield)** | Novo produto, Design System ou épico multi-tela | `UX_PLAN.md`, `DESIGN_SYSTEM.md` Dual-Spec e `UI_SPEC.md`; Maestra DAG se autorizada. |

Leia [bmad-and-subagent-orchestration.md](./references/bmad-and-subagent-orchestration.md) ao coordenar ondas paralelas, sequenciais ou handoffs BMAD.

## 4. Esteira dos 7 Gates (`plan-build`)

### Gates 0 a 4 — Planejamento, Dual-Spec e Trava Pré-Código

1. No **Caso 1**, consuma `ideas.md` ou acione `/bmad-brainstorming` se a direção UX permanecer aberta.
2. Carregue [creative-direction.md](./references/creative-direction.md) para perfil **Expressivo** ou [product-density-tokens.md](./references/product-density-tokens.md) para **Produto Denso**.
3. No **Tier 3**, consulte `design_catalog.py --query "<dominio>" --export-design-md docs/DESIGN_SYSTEM.md` com contraste WCAG `>= 4.5:1`.
4. Leia [ste-artifact-governance.md](./references/ste-artifact-governance.md) e [ux-heuristics-and-copy.md](./references/ux-heuristics-and-copy.md) e gere [UX_PLAN.template.md](./resources/UX_PLAN.template.md), [DESIGN_SYSTEM.template.md](./resources/DESIGN_SYSTEM.template.md) e [UI_SPEC.template.md](./resources/UI_SPEC.template.md).
5. Valide cada Markdown com `ste_linter.py --file <artefato.md> --phase auto --lang auto --strict` (`exit 0`, até 3 ciclos).
6. Registre `PASSED` em `orchestrator_manifest.py` para STE, STRIDE e SOLID antes do handoff para Sally e Winston (Caso 1) ou entrega ao usuário (Caso 2).

### Gates 5 e 6 — Codificação Segura, Motion, 3D e Testes Finais

1. A fase de codificação opera de forma idêntica nos Casos 1 e 2 e despacha fatias disjuntas para subagentes `depth=1` quando autorizados.
2. Leia [secure-coding-stride-solid.md](./references/secure-coding-stride-solid.md) e aplique defesa STRIDE, tipagem SOLID sem `any` e primitivos `shadcn/ui`.
3. Carregue [gsap-and-motion-direction.md](./references/gsap-and-motion-direction.md) e [motion-and-microinteractions.md](./references/motion-and-microinteractions.md) para coreografia em 3 camadas, `useGSAP`, `ScrollTrigger` e `gsap.matchMedia()`.
4. Carregue [threejs-procedural-3d.md](./references/threejs-procedural-3d.md) e execute `threejs_forge.py` (`probe`, `init-spec`, `validate --strict`, `codegen`) para cenas 3D com `.dispose()`.
5. Execute `ui_code_gate.py --path <alvo> --strict`, os testes do repositório e auditoria DOM viva conforme [quality-gates-a11y.md](./references/quality-gates-a11y.md).
6. Execute `orchestrator_manifest.py verify-closeout` e `render-summary` para gravar `docs/ui-ux/EXECUTIVE_SUMMARY.md` antes de encerrar.
