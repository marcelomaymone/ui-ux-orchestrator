# Diretrizes do Repositório (`AGENTS.md`)

Você está trabalhando no repositório de autoria da Skill **`ui-ux-orchestrator`**. Siga rigorosamente estas regras ao evoluir ou manter os arquivos da Skill:

1. **Orçamento Estrito de Contexto (*Progressive Disclosure*):**
   - O arquivo principal `skills/ui-ux-orchestrator/SKILL.md` deve permanecer enxuto (**meta estrita: < 2.000 tokens**).
   - Ele atua exclusivamente como **roteador de fases**, **classificador de superfície**, **orquestrador de artefatos pré-código STE** e **guardião de codificação segura (STRIDE + SOLID) e acessibilidade**.
   - Playbooks detalhados, matrizes de regras, tabelas de animação e checklists residem em `skills/ui-ux-orchestrator/references/` e são carregados apenas sob demanda.

2. **Governança Pré-Código com ASD-STE100 (`bmad-ste-enforcer`):**
   - Os artefatos gerados nas fases de Planejamento (`docs/ui-ux/UX_PLAN.md`) e Especificação (`docs/DESIGN_SYSTEM.md` e `docs/ui-ux/UI_SPEC.md`) seguem os templates de `skills/ui-ux-orchestrator/resources/` e são validados deterministicamente via `skills/ui-ux-orchestrator/scripts/ste_linter.py` (Python 3.10+ stdlib pura, sem dependências `pip`).
   - Sempre preserve a economia de tokens do linter: relatório completo gravado em JSON no disco e apenas sumário `<= 10` linhas lido no `stdout`. Nunca execute o linter linguístico sobre arquivos de código-fonte.

3. **Prevenção de Colisão de Memória de Design:**
   - Nunca crie múltiplos arquivos concorrentes de Design System (`MASTER.md`, `.interface-design/system.md`). Toda memória persistente de tokens e decisões visuais do projeto-alvo converge para um único `DESIGN_SYSTEM.md` canônico, enquanto `UX_PLAN.md` e `UI_SPEC.md` registram o planejamento e o contrato pré-código da funcionalidade.

4. **Separação Clara entre Perfis de Superfície:**
   - **Modo Expressivo (Marketing / Landing / E-commerce Vitrine / Editorial):** direção estética autoral, pares tipográficos curados e destilação anti-slop (`references/creative-direction.md`).
   - **Modo Produto Denso (SaaS / Dashboards / Data Grids / Formulários / LMS / Workspaces):** densidade controlada, `tabular-nums`, tokens W3C DTCG e cobertura dos 9 estados (`references/product-density-tokens.md`).

5. **Codificação Direta Segura (STRIDE + SOLID + Programação Defensiva):**
   - Toda instrução de geração ou refatoração de código de UI deve obedecer a `references/secure-coding-stride-solid.md` (mitigação STRIDE completa no frontend, princípios SOLID em componentes/hooks/adapters, *Discriminated Unions*, tipagem estrita sem `any` e defaults *fail-closed*).

6. **Integração com Capacidades Nativas Locais:**
   - Sempre que `modern-web-guidance`, `a11y-debugging`, `debug-optimize-lcp` ou `inspect-in-devtools` estiverem disponíveis no ambiente do agente, delegue a consulta de APIs web modernas e a inspeção em navegador real a essas skills em vez de duplicar documentação.
