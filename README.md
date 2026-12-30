# UI/UX Orchestrator Skill (`ui-ux-orchestrator` v4.0.0)

Repositório oficial da **`ui-ux-orchestrator`**, uma Skill modular, determinística e econômica em tokens para engenharia de interfaces web de alta performance com **Orquestração Dual (BMAD 7.0.0+ e Standalone)**, **GSAP**, **Motion Choreography** e **Three.js Procedural**:

1. **Escrita e Governança Pré-Código em ASD-STE100 Estrito**: motor clonado e evoluído de [`marcelomaymone/bmad-ste-enforcer`](https://github.com/marcelomaymone/bmad-ste-enforcer) com léxico modular bilíngue (`dictionaries/ste-ui-ux-dictionary.json`). Tanto a própria Skill quanto os artefatos pré-código (`UX_PLAN.md`, `DESIGN_SYSTEM.md`, `UI_SPEC.md`) passam com `0` erros e `0` avisos no `ste_linter.py --strict`.
2. **Roteamento Multimodal (4 Modos) e Pipeline Adaptativo (3 Tiers)**:
   - `plan-build`: **Tier 1** (Hotfix `< 30` linhas direto ao código), **Tier 2** (Feature Brownfield com `UI_SPEC.md` híbrido) e **Tier 3** (Greenfield com bootstrap de catálogo + 3 artefatos STE).
   - `refine`: verbos direcionais determinísticos (`/polish`, `/distill`, `/bolder`, `/quieter`, `/typeset`).
   - `audit`: revisão estática pós-código (`ui_code_gate.py`), revisão ranqueada de diffs Git (`interface-review`) e inspeção viva no Chrome DevTools MCP.
   - `tokens`: descoberta por domínio e exportação W3C DTCG / CSS Custom Properties (`design_catalog.py`).
3. **Catálogo Empírico W3C DTCG sem Bloat (`< 45 KB`)**: 12 verticais de mercado (`fintech`, `saas-b2b`, `devtools-ai`, `healthcare`, `ecommerce-luxury`, `ecommerce-marketplace`, `edtech-lms`, `editorial-media`, `cybersecurity`, `gov-civic`, `analytics-bi`, `productivity-workspace`) com **264 pares de contraste WCAG 2.2 AA (`>= 4.5:1`)** verificados matematicamente.
4. **Orquestração Dual (Caso 1: BMAD 7.0.0+ / Caso 2: Standalone)**: módulo Single-Skill híbrido (`bmod.toml`, `customize.toml`, `help/routing.toml` e hooks em `_bmad/custom/`) que se integra logo após o PRD (antes de Sally e Winston) quando o BMAD está presente, ou atua isoladamente recomendando `/bmad setup`.
5. **Codificação Direta Segura (STRIDE + SOLID + WCAG 2.2 AA + GSAP + Motion + Three.js)**: auditada automaticamente pelo `ui_code_gate.py` e demonstrada em **3 Exemplos Executável** (HTML5/CSS Moderno Vanilla, React/TypeScript/Tailwind/`shadcn` e Vitrine Interativa 3D Procedural + GSAP).

---

## Estrutura do Repositório

```text
ui-ux-orchestrator/
├── .agents/
│   └── skills.json                                       # Descoberta automática no Google Antigravity
├── _bmad/
│   └── custom/
│       ├── config.toml                                   # Registro do design_system Dual-Spec no BMAD 7.0.0+
│       └── rules.toml                                    # Regras [[rules]] para PM, UX (Sally) e Arquiteto (Winston)
├── AGENTS.md                                             # Regras de engenharia, STE estrito e teto < 2k tokens
├── docs/
│   └── pesquisa/
│       ├── coletanea_skills_ui_ux.md                     # Dossiê comparativo das top 14 Skills de UI/UX
│       └── roteiro_original_sop.md                       # Roteiro SOP original (7 Fases, 9 Estados, 7 Arquétipos)
├── skills/
│   └── ui-ux-orchestrator/
│       ├── SKILL.md                                      # Maestro (< 2.000 tokens, 4 Modos, 3 Tiers, 7 Gates)
│       ├── bmod.toml                                     # Manifesto do módulo BMAD 7.0.0+ (code = "uiux")
│       ├── customize.toml                                # Fatos persistentes do workflow da Skill
│       ├── help/
│       │   └── routing.toml                              # Slot pós-PRD e rotas BMAD 7.0.0+
│       ├── dictionaries/
│       │   ├── ste-official-lexicon.json                 # Léxico oficial ASD-STE100 Issue 9
│       │   ├── ste-project-dictionary.json               # Dicionário base herdado do bmad-ste-enforcer
│       │   └── ste-ui-ux-dictionary.json                 # Extensão modular bilíngue UI/UX, STRIDE e SOLID
│       ├── scripts/                                      # Ferramentas determinísticas Python 3.10+ stdlib (<= 10 linhas stdout)
│       │   ├── orchestrator_manifest.py                  # Detecção BMAD/Standalone, ondas sem colisão e resumo executivo
│       │   ├── design_catalog.py                         # Busca de domínio, cálculo WCAG 2.2 e exportação W3C DTCG/CSS/MD
│       │   ├── ste_linter.py                             # Verificador pré-código ASD-STE100
│       │   ├── threejs_forge.py                          # Pipeline procedural 3D em 8 estágios com codegen TypeScript
│       │   ├── ui_code_gate.py                           # Fast-gate estático pós-código (STRIDE, WCAG, CWV, GSAP, Three.js, DTCG, SOLID)
│       │   └── ste_core/                                 # Núcleo modular do linter STE
│       ├── resources/
│       │   ├── ui-ux-catalog.json                        # 12 verticais curadas com tokens light/dark WCAG 2.2 AA
│       │   ├── UX_PLAN.template.md                       # Template pré-código de planejamento (Tier 3)
│       │   ├── DESIGN_SYSTEM.template.md                 # Fonte Única da Verdade (SSOT Dual-Spec W3C DTCG + DESIGN.md)
│       │   └── UI_SPEC.template.md                       # Contrato híbrido YAML + 9 Estados + SOLID + STRIDE
│       ├── references/                                   # Playbooks sob demanda 100% compatíveis com STE
│       │   ├── bmad-and-subagent-orchestration.md        # Orquestração Dual BMAD/Standalone e ondas depth=1
│       │   ├── ste-artifact-governance.md                # Governança dos 3 Tiers e scripts stdlib
│       │   ├── creative-direction.md                     # Perfil Expressivo, 5 verbos de refino e Anti-Slop
│       │   ├── product-density-tokens.md                 # Perfil Denso, DTCG, shadcn/ui e 5 arquétipos utilitários
│       │   ├── ux-heuristics-and-copy.md                 # 10 Heurísticas de Nielsen, Leis de UX, 9 Estados, IA e i18n
│       │   ├── secure-coding-stride-solid.md             # Controles STRIDE, arquitetura SOLID e uniões discriminadas
│       │   ├── motion-and-microinteractions.md           # Curvas GPU cubic-bezier, springs, review-animations e reduced-motion
│       │   ├── gsap-and-motion-direction.md              # Direção de coreografia GSAP e ScrollTrigger
│       │   ├── threejs-procedural-3d.md                  # Modelagem procedural Three.js e descarte de recursos GPU
│       │   └── quality-gates-a11y.md                     # Gates A-D, revisão de diffs Git e Chrome DevTools MCP
│       └── examples/
│           ├── 01-expressive-editorial-ecommerce/        # Executável HTML5 + CSS Moderno Vanilla DTCG + JS SRP/DIP
│           ├── 02-dense-saas-financial-workspace/        # Executável React + TypeScript + Tailwind/shadcn + STRIDE/SOLID
│           └── 03-interactive-3d-gsap-showcase/          # Executável Vitrine 3D Procedural Three.js + GSAP
└── tests/                                                # Suíte unittest stdlib completa
    ├── test_design_catalog.py
    ├── test_orchestrator_manifest.py
    ├── test_skill_integrity.py
    ├── test_ste_linter_ui_ux.py
    ├── test_threejs_forge.py
    └── test_ui_code_gate.py
```

> **Nota sobre o slug do repositório remoto:** o identificador canônico da Skill e da documentação é `ui-ux-orchestrator`; o remoto GitHub atual permanece em `marcelomaymone/ui-ux-orchestrator`.

---

## Ferramentas Determinísticas (Zero Dependências `pip` — Python 3.10+)

```bash
# 1. Bootstrap de Design System e exportação W3C DTCG / CSS com contraste WCAG 2.2 AA verificado
python3 skills/ui-ux-orchestrator/scripts/design_catalog.py \
  --query "fintech tesouraria" --archetype DataGrid \
  --export-dtcg docs/ui-ux/tokens.dtcg.json

# 2. Auditoria pré-código ASD-STE100 em artefatos Markdown (UX_PLAN.md, DESIGN_SYSTEM.md, UI_SPEC.md)
python3 skills/ui-ux-orchestrator/scripts/ste_linter.py \
  --file skills/ui-ux-orchestrator/resources/UI_SPEC.template.md \
  --phase auto --lang auto --strict

# 3. Quality Gate estático pós-código (STRIDE, WCAG 2.2 AA, CWV, Motion GPU, DTCG e SOLID)
python3 skills/ui-ux-orchestrator/scripts/ui_code_gate.py \
  --path skills/ui-ux-orchestrator/examples --strict

# 4. Suíte completa de testes automatizados do repositório
python3 -m unittest discover -s tests -v
```

---

## Instalação e Ativação

1. **Global no Google Antigravity (*Zero-Drift Symlink*):**
   ```bash
   mkdir -p ~/.gemini/config/skills
   ln -sfn "$(pwd)/skills/ui-ux-orchestrator" \
     ~/.gemini/config/skills/ui-ux-orchestrator
   ```
2. **Por Workspace no Antigravity:** descoberta automática via `.agents/skills.json`.
3. **Via Ecossistema Agent Skills (`skills.sh`):**
   ```bash
   npx skills add marcelomaymone/ui-ux-orchestrator
   ```
