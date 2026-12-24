# Coletânea das Melhores Skills de UI & UX no GitHub (Dossiê para Orquestração)

Este documento reúne e analisa as **Skills de Agentes (`SKILL.md`) mais bem avaliadas do ecossistema aberto** ([skills.sh](https://skills.sh/) e GitHub) voltadas para **UI Design, UX Research/Heuristics, Design Systems, Motion Engineering e Acessibilidade**. O objetivo da análise é servir de base arquitetural para a construção de uma **Skill Orquestradora de UI/UX**, combinando o que cada pacote faz de melhor sem sofrer com explosão de contexto (*token bloat*) ou instruções conflitantes.

> [!IMPORTANT]
> **Por que uma Orquestradora é superior a instalar tudo de uma vez?**
> Ativar múltiplas skills monolíticas de UI simultaneamente degrada a qualidade do código: elas disputam a janela de contexto (chegando a consumir +30.000 tokens antes mesmo de ler seu projeto), gravam arquivos de memória concorrentes (`MASTER.md`, `DESIGN.md`, `.interface-design/system.md`) e dão ordens estéticas contraditórias (ex.: minimalismo denso de SaaS vs. tipografia editorial ousada de landing page).

---

## 1. Matriz Comparativa Geral (Top 14 Repositórios)

| Repositório GitHub | Adoção (GitHub / `skills.sh`) | Peso em Contexto | Foco Principal | Papel Ideal na Orquestração |
| :--- | :--- | :--- | :--- | :--- |
| [`anthropics/skills`](https://github.com/anthropics/skills) (`frontend-design`) | ~200k+ stars / 100k+ installs | **Baixo** (~2,3k tokens) | Direção criativa autoral e combate imediato ao *AI slop* | **Geração Greenfield (Landing Pages & Marketing)** |
| [`nextlevelbuilder/ui-ux-pro-max-skill`](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | ~166k+ stars / Top Leaderboard | **Alto** (~3,6 MB + script BM25 Python) | Banco de dados offline de estilos, paletas por indústria e pares de fontes | **Motor de Descoberta & Bootstrap de Design System** |
| [`pbakaus/impeccable`](https://github.com/pbakaus/impeccable) | ~130k+ stars | **Médio** (Lazy-load por comando) | Vocabulário de direção de arte, refino visual (`/polish`, `/distill`) e anti-slop | **Camada de Crítica Visual & Refinamento Iterativo** |
| [`shadcn-ui/ui`](https://github.com/shadcn-ui/ui) (`shadcn`) | ~130k+ stars / ~356k+ installs | **Baixo–Médio** | Composição fiel de primitivos, `components.json` e variantes Tailwind | **Execução de Componentes React/Tailwind** |
| [`emilkowalski/skills`](https://github.com/emilkowalski/skills) | ~67k+ stars | **Baixo–Médio** | Design engineering tátil, física de molas, curvas de easing e micro-interações | **Especialista em Motion & Micro-interações** |
| [`vercel-labs/agent-skills`](https://github.com/vercel-labs/agent-skills) (`web-design-guidelines`) | ~35k+ stars / 100k+ installs | **Médio** (100+ regras) | Auditoria rigorosa de semântica HTML, estados de foco, UX e layout | **Gate de Revisão de Engenharia de Interface** |
| [`jakubkrehel/skills`](https://github.com/jakubkrehel/skills) (`better-*`) | ~14,5k+ stars | **Modular** (Micro-skills sob demanda) | Suíte atômica: tipografia, cores, motion, copywriting, layout e WCAG 2.2 | **Sub-agentes / Módulos Atômicos Especializados** |
| [`Dammyjay93/interface-design`](https://github.com/Dammyjay93/interface-design) | ~6,1k+ stars | **Médio** + memória local | Interfaces densas de produto (SaaS, dashboards, admin) e consistência entre sessões | **Geração de Produtos SaaS & Memória de Tokens** |
| [`plugin87/ux-ui-agent-skills`](https://github.com/plugin87/ux-ui-agent-skills) (XIAS) | ~3,3k+ stars | **Alto** (26 skills + browser gates) | Padrão W3C DTCG Tokens e +50 *quality gates* automatizados em navegador | **Validação Hard-Gate de Design Tokens & Estados** |
| [`addyosmani/web-quality-skills`](https://github.com/addyosmani/web-quality-skills) | ~3,3k+ stars / ~29k+ installs | **Médio** | Auditoria orientada a métricas: Core Web Vitals, Lighthouse, WCAG e performance | **Auditoria Pré-Deploy de Performance & A11y** |
| [`uxuiprinciples/agent-skills`](https://github.com/uxuiprinciples/agent-skills) | Nicho acadêmico | **Baixo** (Markdown puro) | Heurísticas cognitivas e científicas (Lei de Fitts, Lei de Hick, *UX smells*) | **Consultor Conceitual de Fluxos & Usabilidade** |
| [`greensock/gsap-skills`](https://github.com/greensock/gsap-skills) | Oficial GreenSock | **Baixo** (Modular por plugin) | Padrões oficiais GSAP (`useGSAP`, `ScrollTrigger`, `Flip`, `gsap.matchMedia()`) | **Engenharia de Timelines e Scroll Choreography** |
| [`LottieFiles/motion-design-skill`](https://github.com/LottieFiles/motion-design-skill) | Oficial LottieFiles | **Baixo** (Markdown declarativo) | 12 princípios Disney para UI, coreografia em 3 camadas, proibição de `linear` espacial | **Direção Coreográfica de Movimento e `dotLottie`** |
| [`img2threejs/img2threejs`](https://github.com/img2threejs/img2threejs) | Comunidade 3D Web | **Médio** (Pipeline 8 estágios) | Conversão procedural imagem para `THREE.Group` com PBR, pivôs e limpeza `.dispose()` | **Síntese Procedural 3D e WebGL Responsivo** |

---

## 2. Análise Detalhada por Camada Funcional

### Camada A — Direção Criativa & Bootstrap de Design

#### 1. `anthropics/skills` → `frontend-design`
* **Como funciona:** Prompt enxuto e altamente calibrado pela Anthropic que obriga o agente a definir uma tese estética explícita (tipografia expressiva, hierarquia assimétrica, paleta intencional e textura/atmosfera) antes de escrever JSX/CSS.
* **Vantagens:**
  * **Custo mínimo de contexto (~2.300 tokens):** zero dependências externas, scripts Python ou bancos locais.
  * **Excelente salto estético imediato:** elimina gradientes roxos clichês, fontes genéricas (`Inter`/`Arial`) e grids previsíveis de 3 cartões.
  * **Fonte oficial e auditada:** baixíssimo risco de segurança (*supply-chain*).
* **Desvantagens:**
  * **Deriva em sessões longas (*style drift*):** por não persistir decisões em um arquivo de estado, o modelo tende a regredir para padrões genéricos após várias iterações.
  * **Viés editorial:** pode exagerar na criatividade visual quando o objetivo é uma tela utilitária ou tabela financeira densa.
* **Instalação:**
  ```bash
  npx skills add anthropics/skills@frontend-design
  ```

#### 2. `nextlevelbuilder/ui-ux-pro-max-skill` → `ui-ux-pro-max`
* **Como funciona:** Funciona como um motor RAG local (~3,6 MB distribuídos em dezenas de CSVs) consultado via script Python padrão com busca **BM25**. Mapeia ~80 estilos visuais, +190 paletas por vertical de mercado, 74 combinações tipográficas, 119 diretrizes de UX, 25 padrões de gráficos e 22 stacks (React, Next.js, Vue, Svelte, SwiftUI, Flutter etc.), gerando um arquivo mestre `MASTER.md`.
* **Vantagens:**
  * **Riqueza empírica incomparável:** em vez de depender da "memória" do LLM, injeta dados estruturados específicos para o domínio do produto (ex.: Fintech, Healthcare, E-commerce, DevTools).
  * **Multi-plataforma real:** cobre mobile nativo (SwiftUI, Jetpack Compose, Flutter) além da web.
  * **Geração automática de `MASTER.md`:** cria uma especificação completa antes da codificação.
* **Desvantagens:**
  * **Alto overhead de execução e tokens:** exige Python 3 e permissão de execução de shell local para consultar os CSVs; injeta blocos grandes no contexto.
  * **Risco de engessamento (*over-engineering*):** pode impor templates rígidos que entram em atrito com um Design System já existente no repositório.
* **Instalação:**
  ```bash
  npx skills add nextlevelbuilder/ui-ux-pro-max-skill
  ```

---

### Camada B — Consistência de Produto SaaS & Componentes

#### 3. `Dammyjay93/interface-design` → `interface-design`
* **Como funciona:** Focada exclusivamente em **interfaces funcionais de alta densidade** (dashboards, CRMs, painéis administrativos, ferramentas B2B). Grava as decisões estruturais (alturas de botões, raios de borda, elevação de superfície, espaçamento base) em `.interface-design/system.md` para manter memória entre chats.
* **Vantagens:**
  * **Resolve a amnésia entre sessões:** novos turnos e subagentes leem o `system.md` e respeitam exatamente a mesma régua óptica.
  * **Domínio de densidade informacional:** excelente para tabelas complexas, filtros, sidebars e formulários multi-etapa sem "cara de template de marketing".
* **Desvantagens:**
  * **Escopo propositalmente restrito:** resulta em páginas visualmente contidas/secas se usada para landing pages promocionais ou sites institucionais criativos.
* **Instalação:**
  ```bash
  npx skills add Dammyjay93/interface-design --skill interface-design
  ```

#### 4. `shadcn-ui/ui` → `shadcn`
* **Como funciona:** Skill oficial mantida no monorepo do `shadcn/ui`. Ensina o agente a inspecionar `components.json`, respeitar aliases do projeto, usar variáveis semânticas Tailwind (`bg-background`, `text-muted-foreground`) e compor blocos complexos sem reinventar primitivos Radix/Base UI.
* **Vantagens:**
  * **Adoção massiva (+356k instalações no `skills.sh`):** elimina erros clássicos de agentes tentando editar incorretamente primitivos internos ou instalando pacotes obsoletos.
  * **Composição idiomática:** garante acessibilidade herdada dos primitivos (Dialog, Popover, Combobox, Sidebar).
* **Desvantagens:**
  * **Acoplada à stack React + Tailwind + shadcn:** irrelevante para projetos Vue, Svelte, Angular ou CSS puro.
* **Instalação:**
  ```bash
  npx skills add shadcn-ui/ui@shadcn
  ```

---

### Camada C — Crítica Estética, Vocabulário de Design & Refino

#### 5. `pbakaus/impeccable` → `impeccable`
* **Como funciona:** Criada por Paul Bakaus, funciona como uma camada de direção de arte e crítica determinística contra *AI slop*. Opera com carregamento preguiçoso (*lazy-loading*) de playbooks ativados por verbos de direção: `/polish` (alinhamento óptico e micro-espaçamento), `/distill` (remoção de ruído visual), `/bolder` (mais personalidade), `/quieter` (mais sobriedade), `/typeset` (tipografia), `/critique` (avaliação heurística) e `/audit`.
* **Vantagens:**
  * **Arquitetura exemplar para orquestração:** só carrega os playbooks necessários para o comando ativo, economizando contexto.
  * **Regras anti-slop determinísticas:** detecta e remove vícios típicos de LLMs (cards dentro de cards, excesso de badges, sombras sujas, falta de hierarquia).
  * **Controle direcional fino:** permite ajustar o "volume" estético (`bolder` vs. `quieter`) sem reescrever a estrutura.
* **Desvantagens:**
  * **Exige disciplina de invocação:** funciona muito melhor quando acionada explicitamente em etapas de revisão do que como instrução passiva de fundo.
  * **Opiniões estéticas fortes:** pode conflitar com identidades visuais propositalmente maximalistas ou excêntricas.
* **Instalação:**
  ```bash
  npx skills add pbakaus/impeccable
  ```

---

### Camada D — Design Engineering Atômico (Motion, Tipografia, Cor, Copy)

#### 6. `emilkowalski/skills` (`emil-design-eng`, `animate`, `review-animations`)
* **Como funciona:** Codifica a filosofia de Design Engineering de Emil Kowalski (criador do Sonner e Vaul, ex-Linear/Vercel). Impõe regras estritas sobre *quando* animar (frequência de uso vs. latência percebida), física de molas (*spring physics*), curvas `cubic-bezier` customizadas, resposta imediata ao toque/clique e restrição a propriedades aceleradas por GPU (`transform`, `opacity`, `clip-path`).
* **Vantagens:**
  * **Sensação tátil de software premium (nível Linear/Apple):** corrige o maior ponto fraco dos LLMs em frontend — animações lentas, lineares ou que causam *layout thrashing*.
  * **Inclui sub-skills de auditoria (`review-animations`):** revisa PRs existentes buscando regressões de fluidez.
* **Desvantagens:**
  * **Hiper-especializada:** cobre motion e sensação tátil de componentes, mas não resolve arquitetura da informação, fluxos de UX ou sistemas de cores.
* **Instalação:**
  ```bash
  npx skills add emilkowalski/skills
  ```

#### 7. `jakubkrehel/skills` (Suíte `better-*`)
* **Como funciona:** Coleção modular de 10 micro-skills independentes: `better-interface` (relatório consolidado ranqueado), `better-ui`, `better-motion`, `better-typography`, `better-colors`, `better-accessibility` (WCAG 2.2), `better-layout`, `better-writing` (UX writing para labels, erros e *empty states*), `interface-review` (revisão de diffs Git) e `explain-interface`.
* **Vantagens:**
  * **Granularidade perfeita para uma Orquestradora:** você pode rotear apenas `better-writing` para revisar microcopy ou apenas `better-typography` para corrigir escala modular, truncamento e *line-height*.
  * **Cobre UX Writing e Internacionalização (quebra de texto multi-idioma):** áreas raramente tratadas pelas outras skills.
* **Desvantagens:**
  * **Sobreposição parcial se instalar o pacote inteiro:** `better-motion` sobrepõe-se a `emilkowalski/skills`, e `better-interface` sobrepõe-se parcialmente ao `web-design-guidelines` da Vercel.
* **Instalação:**
  ```bash
  npx skills add jakubkrehel/skills
  ```

---

### Camada E — Governança, Heurísticas de UX & Quality Gates

#### 8. `vercel-labs/agent-skills` → `web-design-guidelines`
* **Como funciona:** Checklist engenheirado pela Vercel com **+100 regras objetivas** de interface web: estados de foco visíveis (`:focus-visible`), navegação por teclado, prevenção de *layout shift* em skeletons, URLs refletindo estado, tratamento de *hit targets*, formulários sem becos sem saída e semântica HTML.
* **Vantagens:**
  * **Altíssima precisão técnica e zero subjetividade:** regras binárias fáceis de auditar automaticamente em code review.
  * **Mantida pela Vercel Engineering:** atualizada continuamente conforme padrões modernos da web evoluem.
* **Desvantagens:**
  * **Não ensina estética:** uma interface pode passar em 100% das regras da Vercel e ainda parecer visualmente sem graça se não for combinada com uma skill criativa.
* **Instalação:**
  ```bash
  npx skills add vercel-labs/agent-skills@web-design-guidelines
  ```

#### 9. `plugin87/ux-ui-agent-skills` (XIAS)
* **Como funciona:** Kit pesado de engenharia de Design Systems com 26 skills modulares (`design-tokens`, `design-component`, `design-code`, `design-review`, `a11y-audit`), suporte nativo à especificação **W3C DTCG (Design Tokens Community Group)** e mais de **50 gates automatizados** (incluindo verificação em navegador real de contraste, overflow e estados `loading`/`empty`/`error`/`disabled`).
* **Vantagens:**
  * **Verificação programática real:** não confia apenas no julgamento textual do LLM; falha o gate se o HTML renderizado quebrar contraste ou provocar overflow horizontal.
  * **Padrão enterprise de Design Tokens (DTCG):** excelente para times com governança rígida entre Figma e código.
* **Desvantagens:**
  * **Pesada e burocrática para prototipação rápida:** o rigor dos 26 módulos e dos gates de compilação gera atrito em MVPs ou experimentos ágeis.
* **Instalação:**
  ```bash
  npx skills add plugin87/ux-ui-agent-skills
  ```

#### 10. `uxuiprinciples/agent-skills` & `addyosmani/web-quality-skills`
* **`uxuiprinciples/agent-skills`:**
  * **Vantagens:** Baseada em leis empíricas da psicologia cognitiva (Lei de Fitts, Lei de Hick, Efeito Von Restorff, carga cognitiva) e taxonomia de *UX smells*, incluindo revisão de padrões modernos de interfaces com IA (*AI-interface reviewer*). Leve (Markdown puro).
  * **Desvantagens:** Puramente consultiva (não gera tokens nem valida código); comunidade menor no GitHub.
* **`addyosmani/web-quality-skills`:**
  * **Vantagens:** Abordagem *measurement-first* criada por Addy Osmani (Google Chrome), unindo Core Web Vitals (LCP, INP, CLS), Lighthouse e acessibilidade técnica.
  * **Desvantagens:** Foco no pós-renderização e performance técnica, atuando no final da esteira.
  * **Instalação:** `npx skills add addyosmani/web-quality-skills`

> [!TIP]
> **Sinergia com Skills Locais do Antigravity:**
> O ambiente Antigravity conta com skills nativas e plugins que complementam a Camada E e de Runtime via Chrome DevTools MCP:
> * `modern-web-guidance` (APIs modernas de HTML/CSS/JS como View Transitions, Anchor Positioning, Container Queries e `<dialog>`/`popover`)
> * `a11y-debugging` (auditoria real da árvore de acessibilidade no Chrome DevTools)
> * `debug-optimize-lcp` e `inspect-in-devtools`
> * `generative_ui` (prototipação interativa rápida de widgets)
>
> A **Skill Orquestradora** deve delegar a verificação runtime a essas capacidades quando disponíveis, evitando duplicar instruções.

---

## 3. Arquitetura Recomendada para a Skill Orquestradora

Para construir um arcabouço robusto sem explodir o consumo de tokens, utiliza-se o padrão **Router + Single Source of Truth + Progressive Disclosure** (revelação progressiva por fase).

### Fluxo de Roteamento Inteligente da Orquestradora

```mermaid
flowchart TD
    Req["Requisicao de UI ou UX do Usuario"] --> Router["SKILL.md Orquestradora ( ~1.5k tokens )"]
    
    Router --> CheckMem{"Existe DESIGN_SYSTEM.md no projeto?"}
    
    CheckMem -- "Nao (Greenfield)" --> ContextType{"Perfil da Interface?"}
    ContextType -- "Marketing / Landing / Editorial" --> BootCreative["Fase 1A: frontend-design + consulta pontual ui-ux-pro-max"]
    ContextType -- "SaaS / Dashboard / App Denso" --> BootProduct["Fase 1B: interface-design + tokens DTCG"]
    
    BootCreative --> SaveSSOT["Grava Fonte Unica da Verdade (DESIGN_SYSTEM.md)"]
    BootProduct --> SaveSSOT
    CheckMem -- "Sim (Brownfield)" --> SaveSSOT
    
    SaveSSOT --> UXCheck["Fase 2: Validacao de Fluxo & Microcopy (uxuiprinciples + better-writing)"]
    UXCheck --> Build["Fase 3: Implementacao Moderna (modern-web-guidance + shadcn)"]
    Build --> Polish["Fase 4: Motion & Polimento Visual (emilkowalski/skills + impeccable /polish)"]
    Polish --> Gate["Fase 5: Quality Gate Final (web-design-guidelines + a11y-debugging no Chrome)"]
```

### As 4 Regras de Ouro para Implementar a Orquestradora

1. **Unifique a Memória em um Único Arquivo (`DESIGN_SYSTEM.md`):**
   Não deixe `ui-ux-pro-max` criar `MASTER.md`, `impeccable` exigir `DESIGN.md` e `interface-design` gravar `.interface-design/system.md` separadamente. Defina um único artefato canônico no repositório (ex.: `docs/DESIGN_SYSTEM.md` ou `DESIGN.md`) contendo tokens semânticos, escala tipográfica, grid, regras de densidade e estados obrigatórios (`loading`, `empty`, `error`, `disabled`).
2. **Roteamento Condicional por Perfil de Superfície (Marketing vs. Produto):**
   * **Modo Expressivo (Landing Pages, Portfólios, Hero Sections):** acione os princípios do `frontend-design` + `/bolder` do `impeccable`.
   * **Modo Utilitário Denso (Dashboards, Tabelas, Configurações, B2B):** bloqueie exageros editoriais e acione as regras do `interface-design` + `/distill` do `impeccable`.
3. **Carregamento Preguiçoso (*Lazy Loading* de Referências):**
   Mantenha o `SKILL.md` principal enxuto (máximo de **1.500 a 2.500 tokens**) atuando apenas como **maestro e árvore de decisão**. Coloque checklists extensos em `references/` e instrua o agente a ler **apenas** o arquivo correspondente à fase atual.
4. **Feche o Ciclo com Auditoria Determinística (Não Apenas Visual):**
   Toda entrega da Orquestradora deve terminar passando pelo checklist objetivo do `web-design-guidelines` (semântica, foco, teclado, responsividade) e, quando houver servidor local rodando, inspeção real via `a11y-debugging` / `inspect-in-devtools`.

---

## 4. "Pacote Ouro" Recomendado para Download e Estudo

```bash
# 1. Direção criativa enxuta (Anthropic)
npx skills add anthropics/skills@frontend-design

# 2. Memória e precisão para SaaS/Dashboards densos
npx skills add Dammyjay93/interface-design --skill interface-design

# 3. Vocabulário anti-slop, crítica e refinamento visual (Paul Bakaus)
npx skills add pbakaus/impeccable

# 4. Física de motion e micro-interações de alto nível (Emil Kowalski)
npx skills add emilkowalski/skills

# 5. Micro-skills modulares (especialmente better-typography, better-colors, better-writing, better-accessibility)
npx skills add jakubkrehel/skills

# 6. Gate objetivo de engenharia de interface (+100 regras da Vercel)
npx skills add vercel-labs/agent-skills@web-design-guidelines

# (Opcional - apenas se quiser o motor BM25 de paletas/fontes por indústria)
npx skills add nextlevelbuilder/ui-ux-pro-max-skill
```

> [!WARNING]
> **Higiene e Segurança ao Instalar Skills Comunitárias:**
> Antes de executar skills que contêm scripts locais (`scripts/*.py` ou `scripts/*.sh`, como no `ui-ux-pro-max` ou `plugin87`), revise os scripts baixados e prefira repositórios com autoria reconhecida e alto volume de estrelas/auditoria comunitária. Skills puramente declarativas em Markdown (`frontend-design`, `impeccable`, `emilkowalski/skills`, `jakubkrehel/skills`, `web-design-guidelines`) não executam binários arbitrários e oferecem superfície de risco muito menor.

---

## 5. Expansão v3.0.0 — Motion Choreography, GSAP e Three.js Procedural

#### 12. `greensock/gsap-skills`
* **Vantagens:** Cobre de forma oficial `gsap-core`, `gsap-timeline`, `gsap-scrolltrigger`, `gsap-plugins`, `gsap-react` (`useGSAP`), `gsap-performance` e `gsap.matchMedia()` para acessibilidade vestibular.
* **Desvantagens:** Foco exclusivo em GSAP; requer integração explícita com tokens e regras WCAG do projeto.
* **Incorporação na `ui-ux-orchestrator`:** Playbook `references/gsap-and-motion-direction.md` e regras `GSAP_REACT_NO_CONTEXT` / `GSAP_MISSING_REGISTER_PLUGIN` em `ui_code_gate.py`.

#### 13. `LottieFiles/motion-design-skill`
* **Vantagens:** Define direção de movimento antes da implementação (12 princípios Disney adaptados à UI, coreografia em 3 camadas `Hero` + `Secondary` + `Ambient` com contra-movimento de `20%` a `30%`, proibição de `linear` espacial e de fade-only).
* **Desvantagens:** Declarativa; não executa auditoria estática de código por si só.
* **Incorporação na `ui-ux-orchestrator`:** Playbook `references/gsap-and-motion-direction.md` e avisos `MOTION_LINEAR_SPATIAL` / `MOTION_NO_REDUCED_GUARD_JS` em `ui_code_gate.py`.

#### 14. `img2threejs/img2threejs`
* **Vantagens:** Estrutura geração 3D procedural em 8 estágios (`Blockout`, `Structural`, `Form`, `Material`, `Surface`, `Lighting`, `Interaction`, `Optimization`) produzindo `THREE.Group` limpo sem assets externos pesados.
* **Desvantagens:** Pipeline original exige setup amplo quando usado isolado.
* **Incorporação na `ui-ux-orchestrator`:** Motor stdlib `scripts/threejs_forge.py` (`probe`, `init-spec`, `validate --strict`, `codegen`), playbook `references/threejs-procedural-3d.md` e regra `THREE_NO_DISPOSE` em `ui_code_gate.py`.
