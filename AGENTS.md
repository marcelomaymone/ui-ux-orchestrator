# Diretrizes do Repositório (`AGENTS.md`)

Você está trabalhando no repositório oficial da Skill **`ui-ux-orchestrator`**. Siga rigorosamente estas regras ao evoluir qualquer arquivo do projeto:

1. **Orçamento Estrito de Contexto e Escrita em ASD-STE100 Estrito:**
   - O arquivo principal `skills/ui-ux-orchestrator/SKILL.md` deve permanecer **estritamente abaixo de 2.000 tokens** (`< 7.500` bytes).
   - **100% dos arquivos Markdown da Skill** (`SKILL.md`, `references/*.md`, `resources/*.template.md` e `examples/**/*.md`) devem passar em `scripts/ste_linter.py --strict` com **`errors=0` e `warnings=0`**.
   - Utilize frases ativas com até `24` palavras (modo procedural), zero barras `/` ambíguas em prosa, métricas ou normas técnicas para adjetivos e valores padrão explícitos para itens opcionais.

2. **Roteamento Multimodal (4 Modos) e Pipeline Adaptativo (3 Tiers):**
   - Preserve os 4 modos de entrada no `SKILL.md`: `plan-build`, `refine` (`/polish`, `/distill`, `/bolder`, `/quieter`, `/typeset`), `audit` e `tokens`.
   - No modo `plan-build`, respeite a triagem em 3 Tiers: **Tier 1** (`< 30` linhas sem novo estado ou rota), **Tier 2** (Feature Brownfield com `UI_SPEC.md` híbrido) e **Tier 3** (Greenfield com `design_catalog.py` + `UX_PLAN.md` + `DESIGN_SYSTEM.md` + `UI_SPEC.md`).

3. **Três Ferramentas Determinísticas Python 3.10+ Stdlib (Zero `pip`):**
   - `scripts/design_catalog.py`: bootstrap por domínio sobre `resources/ui-ux-catalog.json` (12 verticais com contraste WCAG 2.2 AA `>= 4.5:1` verificado matematicamente e exportação W3C DTCG / CSS).
   - `scripts/ste_linter.py`: auditoria pré-código ASD-STE100 com dicionário modular bilíngue `dictionaries/ste-ui-ux-dictionary.json`.
   - `scripts/ui_code_gate.py`: auditoria estática pós-código cobrindo STRIDE, WCAG 2.2 AA, Core Web Vitals, Motion GPU, tokens W3C DTCG e SOLID.
   - Os 3 scripts devem imprimir **no máximo 10 linhas** no `stdout` para economia estrita de tokens.

4. **Prevenção de Colisão de Memória Visual:**
   - Toda memória persistente de tokens e direção estética converge para um único `DESIGN_SYSTEM.md` canônico (nunca crie `MASTER.md` ou `.interface-design/system.md`).

5. **Verificação Obrigatória Antes de Commits:**
   - Execute `python3 -m unittest discover -s tests -v` antes de concluir qualquer alteração; todos os testes de linter, contraste WCAG, code gate, orçamento de tokens e links devem passar (`exit 0`).
