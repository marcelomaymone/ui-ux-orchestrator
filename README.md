# UI/UX Orchestrator Skill (`ui-ux-orchestrator`)

Repositório oficial da **`ui-ux-orchestrator`**, uma Skill modular de engenharia de interfaces de alta performance que combina:

1. **Planejamento e Especificações Pré-Código com ASD-STE100** *(motor e dicionários clonados e adaptados de [`marcelomaymone/bmad-ste-enforcer`](https://github.com/marcelomaymone/bmad-ste-enforcer))*: geração estruturada de `UX_PLAN.md`, `DESIGN_SYSTEM.md` (SSOT) e `UI_SPEC.md` com mitigação determinística de ambiguidades, bloqueio de omissões (9 estados obrigatórios, tipos concretos, fallbacks explícitos) e alta economia de tokens.
2. **Roteamento por Perfil de Superfície (*Progressive Disclosure*)**: separação limpa entre interfaces **Expressivas** (Marketing, Landing Pages, E-commerce, Editorial) e **Produtos Densos** (SaaS, Dashboards, Data Grids, Formulários Complexos, LMS, Workspaces), mantendo o `SKILL.md` principal enxuto (`< 2.000` tokens).
3. **Codificação Direta Segura (STRIDE + SOLID + Programação Defensiva)**: aplicação sistemática de modelagem de ameaças STRIDE no frontend, arquitetura SOLID desacoplada para componentes/hooks/serviços, *Discriminated Unions* e controles OWASP ASVS.
4. **Motion Tátil & Quality Gates Determinísticos**: curvas físicas aceleradas por GPU, respeito a `prefers-reduced-motion`, acessibilidade **WCAG 2.2 AA**, **Core Web Vitals** (`LCP`, `INP`, `CLS`) e auditoria real via Chrome DevTools MCP.

---

## Estrutura do Repositório

```text
ux_ui_orquestradora/
├── .agents/
│   └── skills.json                                  # Descoberta automática da skill no Google Antigravity
├── AGENTS.md                                        # Regras de engenharia e orçamento de tokens (< 2k) da Skill
├── docs/
│   └── research/
│       └── coletanea_skills_ui_ux.md                # Dossiê comparativo das top 11 Skills de UI/UX do GitHub e skills.sh
└── skills/
    └── ui-ux-orchestrator/
        ├── SKILL.md                                 # Maestro principal: pipeline de 5 fases e gates determinísticos
        ├── dictionaries/                            # Léxicos controlados clonados do bmad-ste-enforcer
        │   ├── ste-official-lexicon.json            # Léxico oficial ASD-STE100 Issue 9
        │   └── ste-project-dictionary.json          # Dicionário de termos técnicos e sinônimos banidos
        ├── scripts/                                 # Verificador determinístico pré-código (Python 3.10+ stdlib pura)
        │   ├── ste_linter.py                        # CLI pós-artefato com sumário compacto (<= 10 linhas)
        │   └── ste_core/                            # Motor modular (phases, rules, remediation, language, segments, etc.)
        ├── resources/                               # Templates de artefatos pré-código compatíveis com STE
        │   ├── UX_PLAN.template.md                  # Fase 1: Planejamento, JTBD, Smart Defaults, Riscos e DoD
        │   ├── DESIGN_SYSTEM.template.md            # Fase 1/2: Fonte Única da Verdade (Tokens W3C DTCG, Tipografia, Densidade)
        │   └── UI_SPEC.template.md                  # Fase 2: Fluxo monoverbal, 9 Estados, Contratos SOLID e Matriz STRIDE
        ├── references/                              # Playbooks carregados sob demanda (Progressive Disclosure)
        │   ├── ste-artifact-governance.md           # Regras ASD-STE100, protocolo AUTO_FIX vs ASK_USER e economia de tokens
        │   ├── creative-direction.md                # Modo Expressivo: arquétipos visuais, E-commerce, Editorial e Anti-Slop
        │   ├── product-density-tokens.md            # Modo Produto Denso: escalas, DTCG, Forms, Grids, Dashboards, LMS, SaaS
        │   ├── ux-heuristics-and-copy.md            # Leis cognitivas de UX, Matriz dos 9 Estados, UX para IA e Microcopy
        │   ├── secure-coding-stride-solid.md        # Codificação Direta: STRIDE frontend, SOLID e programação defensiva
        │   ├── motion-and-microinteractions.md      # Tabela de curvas cubic-bezier, springs, GPU e reduced-motion
        │   └── quality-gates-a11y.md                # DoD final: WCAG 2.2 AA, Core Web Vitals, STRIDE/SOLID e DevTools MCP
        └── examples/                                # Exemplos práticos de aplicação por perfil de interface
```

---

## Verificador Pré-Código ASD-STE100 (`ste_linter.py`)

Nenhuma dependência externa (`pip`) é necessária — requer apenas **Python 3.10+**:

```bash
python3 skills/ui-ux-orchestrator/scripts/ste_linter.py \
  --file skills/ui-ux-orchestrator/resources/UI_SPEC.template.md \
  --phase auto \
  --lang auto \
  --strict \
  --report-path docs/ui-ux/reviews/ste-lint-report.json
```

- **Arquivos pré-código (`UX_PLAN.md`, `DESIGN_SYSTEM.md`, `UI_SPEC.md`):** auditados contra omissões de fase, adjetivos subjetivos sem métrica, itens opcionais sem valor padrão, tipos ausentes em tabelas, passos compostos, voz passiva e limite de palavras ASD-STE100 (`pt-BR` e `eng-US`).
- **Arquivos de código-fonte (`.tsx`, `.ts`, `.css`, `.html`, etc.):** retornam `SKIPPED_OUT_OF_SCOPE` (`exit 0`) instantaneamente para zero desperdício de tokens.

---

## Como Usar Localmente e Distribuir

1. **No Google Antigravity:** defina `/Users/marcelo.maymone/Documents/ux_ui_orquestradora` como Workspace ativo (descoberta automática via `.agents/skills.json`) ou copie `skills/ui-ux-orchestrator` para `~/.gemini/config/skills/ui-ux-orchestrator` para disponibilidade global em qualquer projeto.
2. **Via Ecossistema Agent Skills (`skills.sh`):** estrutura pronta na raiz `skills/ui-ux-orchestrator/SKILL.md` para instalação direta via GitHub:
   ```bash
   npx skills add marcelomaymone/ui-ux-orquestrator
   ```
