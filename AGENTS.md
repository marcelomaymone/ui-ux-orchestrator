# Diretrizes do Repositório (`AGENTS.md`)

Você está trabalhando no repositório oficial da Skill **`ui-ux-orchestrator` v4.0.0**. Siga rigorosamente estas regras ao evoluir qualquer arquivo do projeto:

1. **Orçamento Estrito de Contexto e Escrita em ASD-STE100 Estrito:**
   - O arquivo principal `skills/ui-ux-orchestrator/SKILL.md` deve permanecer **estritamente abaixo de 2.000 tokens** (`< 7.500` bytes).
   - **100% dos arquivos Markdown da Skill** (`SKILL.md`, `references/*.md`, `resources/*.template.md` e `examples/**/*.md`) devem passar em `scripts/ste_linter.py --strict` com **`errors=0` e `warnings=0`**.
   - Utilize frases ativas com até `24` palavras (modo procedural), zero barras `/` ambíguas em prosa, métricas ou normas técnicas para adjetivos e valores padrão explícitos para itens opcionais.

2. **Orquestração Dual (BMAD 7.0.0+ e Standalone), 4 Modos e 3 Tiers:**
   - Suporte obrigatório ao **Caso 1 (BMAD instalado)** com integração pós-PRD e handoffs pré-aprovados para `bmad-agent-ux-designer` (Sally) e `bmad-agent-architect` (Winston), e ao **Caso 2 (Standalone sem BMAD)** com recomendação não-bloqueante de instalação.
   - Fase de codificação idêntica nos Casos 1 e 2 com ondas `depth=1` e verificação final de testes.
   - Preserve os 4 modos no `SKILL.md`: `plan-build`, `refine` (`/polish`, `/distill`, `/bolder`, `/quieter`, `/typeset`), `audit` e `tokens`, além da triagem em 3 Tiers.

3. **Cinco Ferramentas Determinísticas Python 3.10+ Stdlib (Zero `pip`):**
   - `scripts/orchestrator_manifest.py`: detecção BMAD/Standalone, ondas paralelas/sequenciais sem colisão, manifesto vivo, `EXECUTIVE_SUMMARY.md` e instalação idempotente em `_bmad/custom/`.
   - `scripts/design_catalog.py`: bootstrap por domínio sobre `resources/ui-ux-catalog.json` (12 verticais WCAG 2.2 AA `>= 4.5:1`), exportação W3C DTCG, CSS e `DESIGN_SYSTEM.md` Dual-Spec.
   - `scripts/ste_linter.py`: auditoria pré-código ASD-STE100 com dicionário modular bilíngue `dictionaries/ste-ui-ux-dictionary.json` (v2.0.0).
   - `scripts/threejs_forge.py`: pipeline procedural 3D em 8 estágios (`probe`, `init-spec`, `validate --strict`, `codegen` TypeScript com `.dispose()`).
   - `scripts/ui_code_gate.py`: auditoria estática pós-código cobrindo STRIDE, WCAG 2.2 AA, Core Web Vitals, Motion GPU, GSAP, Three.js, tokens W3C DTCG e SOLID.
   - Todos os scripts devem imprimir **no máximo 10 linhas** no `stdout`.

4. **Prevenção de Colisão de Memória Visual (SSOT Dual-Spec):**
   - Toda memória persistente converge para um único `DESIGN_SYSTEM.md` Dual-Spec compatível com W3C DTCG e com o schema `DESIGN.md` da Sally (nunca crie `MASTER.md` ou `.interface-design/system.md`).

5. **Verificação Obrigatória Antes de Commits:**
   - Execute `python3 -m unittest discover -s tests -v`, `ste_linter.py --strict`, `ui_code_gate.py --strict` e validações BMAD antes de concluir qualquer alteração.
