---
name: ui-ux-orchestrator-sop-reference
status: archived-reference-sop
canonical_skill: skills/ui-ux-orchestrator/SKILL.md
version: 1.0.0
description: Skill orquestradora de alta performance para transformar especificações de UX em interfaces (UI) acessíveis, performáticas e livres de ambiguidades ou omissões.
target_platform: Antigravity
optimization_goals:
  - token_efficiency
  - zero_omission
  - ambiguity_mitigation
  - high_performance_ui
---

# Skill Orquestradora de UI/UX de Alta Performance (Antigravity)

Este documento define o protocolo operacional padrão (SOP) para agentes de IA transformarem demandas e fluxos de **UX (Experiência do Usuário)** em **UI (Interface do Usuário)** de nível de produção. Ele foi projetado para cobrir desde formulários simples até sistemas densos (Data Grids, Dashboards, E-commerce, LMS, Blogs e SaaS), garantindo rigor técnico, economia de tokens e bloqueio de omissões.

---

## 1. Protocolo de Orquestração para Agentes (Meta-Regras)

Antes de executar qualquer fase do workflow, o agente **DEVE** obedecer às seguintes regras de economia de tokens e mitigação de erros:

1. **Regra do Contrato Antes do Código (*Spec-First*):** Nunca gere código de UI sem antes consolidar uma especificação compacta (UI-Spec). Refatorar código por ambiguidade custa mais tokens (multiplicador não medido) do que alinhar uma especificação.
2. **Resolução de Ambiguidade em Lote Único (*Batch Clarification*):** Se faltarem dados críticos na entrada de UX, o agente deve listar **todas** as lacunas de uma só vez, propondo valores padrão (*smart defaults*) baseados no mercado. Se o usuário não responder ou aprovar os padrões, o agente avança sem travar.
3. **Bloqueio de Omissões (*Zero-Omission Gates*):** Nenhuma fase pode avançar para a próxima sem cumprir o respectivo *Gate*. O agente está proibido de entregar apenas o "caminho feliz" (*happy path*).
4. **Comunicação de Alta Densidade:** Em etapas intermediárias (planejamento e arquitetura), utilize tabelas, YAML ou listas estruturadas em vez de prosa longa.

---

## 2. Referencial Teórico e Normativo (Base de Decisão)

Toda decisão visual, estrutural ou de interação tomada pelo agente deve ser rastreável a um destes pilares:

### 2.1. Usabilidade e Psicologia Cognitiva
* **10 Heurísticas de Nielsen:** Visibilidade do status do sistema; Correspondência entre o sistema e o mundo real; Controle e liberdade do usuário; Consistência e padrões; Prevenção de erros; Reconhecimento em vez de memorização; Flexibilidade e eficiência de uso; Estética e design minimalista; Ajuda para reconhecer, diagnosticar e recuperar erros; Ajuda e documentação.
* **Leis de UX:**
  * **Lei de Hick:** O tempo de decisão aumenta com o número e complexidade de escolhas (agrupar opções, usar *progressive disclosure*).
  * **Lei de Fitts:** O tempo para atingir um alvo depende da distância e do tamanho (áreas clicáveis mínimas de `44x44px` em touch e `32x32px` em desktop).
  * **Lei de Miller:** A memória de trabalho retém $7 \pm 2$ blocos de informação (*chunking* visual).
  * **Lei de Jakob:** Usuários passam a maior parte do tempo em outros sites; respeite convenções estabelecidas.
  * **Limiar de Doherty (*Doherty Threshold*):** Interações com resposta $< 400\text{ms}$ mantêm o usuário em estado de fluxo; acima disso, exiba feedback imediato (*skeletons*, *spinners*, *optimistic UI*).
  * **Princípios da Gestalt:** Proximidade, Similaridade, Continuidade, Fechamento, Figura-Fundo e Região Comum.

### 2.2. Engenharia de Interface e Padrões
* **Atomic Design (Brad Frost):** Átomos $\rightarrow$ Moléculas $\rightarrow$ Organismos $\rightarrow$ Templates $\rightarrow$ Páginas.
* **W3C Design Tokens (DTCG):** Separação estrita entre tokens primitivos (ex: `blue-500`), semânticos (ex: `color-action-primary`) e de componente (ex: `button-bg-hover`).
* **Acessibilidade (WCAG 2.2 Nível AA mínimo & WAI-ARIA 1.2):** Contraste mínimo de `4.5:1` para texto normal e `3:1` para texto grande/componentes UI; navegação 100% via teclado; gestão de foco; suporte a leitores de tela.
* **Performance Percebida (Core Web Vitals):**
  * **LCP** (*Largest Contentful Paint*) $\le 2.5\text{s}$
  * **INP** (*Interaction to Next Paint*) $\le 200\text{ms}$
  * **CLS** (*Cumulative Layout Shift*) $\le 0.1$

---

## 3. Workflow Passo a Passo (Pipeline de 7 Fases)

```text
[Fase 0: Intake & Triagem] -> (Gate 0)
  -> [Fase 1: IA & Arquétipo] -> (Gate 1)
    -> [Fase 2: Matriz de Estados] -> (Gate 2)
      -> [Fase 3: Tokens & Sistema] -> (Gate 3)
        -> [Fase 4: Contrato de Componentes] -> (Gate 4)
          -> [Fase 5: Implementação] -> (Gate 5)
            -> [Fase 6: Auditoria DoD] -> [Entrega]
```

### Fase 0: Ingestão de UX e Triagem de Ambiguidade
**Objetivo:** Traduzir a narrativa de UX em requisitos funcionais e técnicos inequívocos.
1. **Extrair o JTBD (*Job to be Done*):** Qual é a tarefa principal que o usuário quer concluir nesta tela?
2. **Mapear Entrada/Saída de Dados:** Quais dados vêm da API/backend e quais o usuário envia?
3. **Identificar Restrições:** Dispositivos prioritários (*Mobile-first* vs *Desktop-first*), stack tecnológica (React, Vue, HTML/Tailwind, etc.), restrições de marca.
4. **Detectar Lacunas:** Se a UX não especificar volume de dados (ex: 10 itens vs 100.000 itens), permissões ou regras de validação, acionar o *Batch Clarification*.

> **GATE 0 (Bloqueio):** O agente possui clareza sobre: (1) Objetivo da tela, (2) Dispositivo principal, (3) Stack alvo e (4) Volume estimado de dados? Se não, assumir *smart defaults* explícitos ou questionar em bloco único.

---

### Fase 1: Arquitetura de Informação (IA) e Seleção de Arquétipo
**Objetivo:** Definir a hierarquia visual e escolher o padrão estrutural correto.
1. **Classificar o Arquétipo:** Identificar na Seção 4 qual arquétipo (ou combinação) rege a interface (Formulário, Data Grid, Dashboard, E-commerce, Blog, LMS, Workspace).
2. **Definir Hierarquia Visual (F-Pattern / Z-Pattern):**
   * **Nível 1 (Primário):** Ação principal (CTA único) ou dado central.
   * **Nível 2 (Secundário):** Navegação, filtros, contexto de apoio.
   * **Nível 3 (Terciário):** Metadados, ações destrutivas, links auxiliares.
3. **Estrutura de Layout (Shell):** Definir *App Shell* (Sidebar, Topbar, Breadcrumbs, Área de Conteúdo, Painéis Laterais/Drawers).

> **GATE 1 (Bloqueio):** A hierarquia de foco está clara? Existe apenas 1 CTA primário por contexto visual? O layout suporta redimensionamento sem quebrar a leitura?

---

### Fase 2: Matriz de Estados e Casos de Borda (*Anti-Omission Matrix*)
**Objetivo:** Eliminar o erro mais comum em UI gerada por IA: desenhar apenas o estado ideal.

O agente **DEVE** mapear explicitamente os **9 Estados Obrigatórios** para cada componente crítico ou tela:

| Estado | Descrição | Estratégia Padrão de UI |
| :--- | :--- | :--- |
| **1. Ideal (Populated)** | Dados normais carregados. | Layout padrão com hierarquia completa. |
| **2. Empty (Vazio)** | Sem dados cadastrados ou busca sem retorno. | Ilustração/ícone + mensagem explicativa + CTA para criar/limpar filtros. |
| **3. Loading (Carregando)** | Aguardando resposta da rede. | *Skeleton screens* com as mesmas dimensões do conteúdo (evita CLS). |
| **4. Error (Erro)** | Falha de API, validação ou permissão. | Mensagem clara do que houve + ação de recuperação (*Retry* ou foco no campo inválido). |
| **5. Partial (Parcial)** | Apenas parte dos dados carregou ou existe. | Renderização progressiva + *fallbacks* elegantes (ex: avatar com iniciais). |
| **6. Overflow (Excesso)** | Textos longos, números gigantes, listas imensas. | `text-overflow: ellipsis` + tooltip, *line-clamp*, paginação ou virtualização. |
| **7. Interactive (Microestados)** | Hover, Focus-visible, Active, Disabled, Selected. | Contraste claro de foco (`outline` visível), feedback tátil/visual imediato. |
| **8. Permission (Restrito)** | Usuário sem permissão de visualização/edição. | Ocultar ação ou exibir estado *disabled* com tooltip explicando o motivo. |
| **9. Success (Feedback)** | Ação concluída com sucesso. | *Toast* não intrusivo, atualização otimista ou estado de confirmação. |

> **GATE 2 (Bloqueio):** Todos os 9 estados aplicáveis foram especificados antes de escrever código?

---

### Fase 3: Sistema de Design e Tokenização
**Objetivo:** Garantir consistência visual e facilidade de manutenção sem *magic numbers*.
1. **Escala Espacial:** Adotar grid base de `4px` ou `8px` (ex: 4, 8, 12, 16, 24, 32, 48, 64).
2. **Tipografia:** Definir escala modular (Display, H1-H4, Body, Small, Caption/Overline), *line-height* adequado (`1.5` para corpo, `1.1–1.25` para títulos) e largura máxima de leitura (`60ch–75ch`).
3. **Cores Semânticas:**
   * Superfícies: `bg-canvas`, `bg-surface`, `bg-elevated`.
   * Texto: `text-primary`, `text-secondary`, `text-muted`, `text-inverse`.
   * Ação e Status: `action-primary`, `status-success`, `status-warning`, `status-danger`, `status-info`.
   * Bordas: `border-subtle`, `border-default`, `border-focus`.
4. **Responsividade:** Definir comportamento nos breakpoints padrão (`sm: 640px`, `md: 768px`, `lg: 1024px`, `xl: 1280px`) e usar *Container Queries* para componentes reutilizáveis.

> **GATE 3 (Bloqueio):** Os contrastes atendem WCAG AA? Todos os valores usam tokens/variáveis em vez de valores arbitrários?

---

### Fase 4: Decomposição Atômica e Contrato de Componentes
**Objetivo:** Estruturar a arquitetura de código antes da implementação para maximizar reuso e legibilidade.
1. **Árvore de Componentes:** Listar Átomos (Button, Input, Badge), Moléculas (SearchField, StatCard), Organismos (DataTable, CheckoutForm) e Templates.
2. **Contrato de Interface (Props & Eventos):** Definir tipagem estrita de entrada, callbacks e slots.
3. **Contrato de Acessibilidade (A11y):**
   * Quais elementos usam tags semânticas (`<main>`, `<nav>`, `<section>`, `<button>`, `<dialog>`)?
   * Qual a ordem de tabulação (`Tab` / `Shift+Tab`)?
   * Modais/Drawers possuem *Focus Trap* e fechamento via `Esc`?
   * Regiões dinâmicas usam `aria-live="polite"` ou `"assertive"`?

> **GATE 4 (Bloqueio):** A árvore de componentes evita acoplamento excessivo? A semântica HTML e navegação por teclado estão definidas?

---

### Fase 5: Implementação de Alta Performance
**Objetivo:** Escrever código limpo, resiliente, acessível e rápido.
1. **HTML Semântico Primeiro:** Nunca usar `<div>` ou `<span>` clicáveis no lugar de `<button>` ou `<a>`.
2. **CSS Moderno e Previsível:**
   * Usar `CSS Grid` para layouts bidimensionais e `Flexbox` para fluxos unidimensionais.
   * Usar propriedades lógicas (`margin-inline`, `padding-block`) quando houver suporte a internacionalização (RTL).
   * Reservar espaço de imagens/mídias (`aspect-ratio`, `width`/`height`) para mirar `CLS <= 0.1` medido em runtime.
3. **Gestão de Estado UI vs. Servidor:**
   * Manter estado de filtro/paginação/abas na **URL** (*URL as State*) sempre que fizer sentido compartilhar ou recarregar a página.
   * Aplicar *debounce* (250–400ms) em campos de busca em tempo real.
   * Aplicar *virtualização* (windowing) em listas ou tabelas com $> 100$ linhas visíveis.
4. **Otimização de Renderização:** Evitar re-renders desnecessários em formulários grandes e grids densos.

> **GATE 5 (Bloqueio):** O código compila/roda sem erros, sem *warnings* de acessibilidade e sem *placeholders* incompletos (`// TODO`)?

---

### Fase 6: Auditoria e Definition of Done (DoD)
**Objetivo:** Validação final rigorosa antes de entregar a resposta ao usuário.
* [ ] **Funcional:** Atende 100% do fluxo de UX solicitado.
* [ ] **Estados:** Empty, Loading, Error e Overflow tratados.
* [ ] **Responsivo:** Funciona de `320px` a `1920px+` sem scroll horizontal indesejado.
* [ ] **Acessível:** Navegável por teclado, labels associados a inputs, contraste validado, `aria-*` corretos.
* [ ] **Performático:** Sem layout shift (CLS), imagens otimizadas, listas longas paginadas/virtualizadas.

---

## 4. Matriz de Arquétipos de Interface (Playbooks Específicos)

Ao identificar o arquétipo na **Fase 1**, o agente deve aplicar obrigatoriamente as diretrizes específicas abaixo:

### 4.1. Formulários (Simples a Complexos / Multi-step)
* **Layout:** Coluna única sempre que possível (aumenta taxa de conclusão). Campos relacionados (ex: Cidade + UF) podem dividir linha.
* **Labels:** Sempre visíveis acima do campo. **Nunca** usar `placeholder` como substituto de `label`.
* **Validação:** Validar *onBlur* (ao sair do campo) e revalidar *onChange* apenas após o primeiro erro (*reward early, punish late*). Exibir mensagem de erro logo abaixo do campo com ícone e `aria-describedby`.
* **Multi-step (Wizards):** Exibir indicador de progresso claro, permitir voltar sem perder dados e salvar rascunho automaticamente.
* **Ações:** Botão primário alinhado ao fluxo de leitura; desabilitar apenas durante submissão (com estado de *loading*) para evitar duplo envio.

### 4.2. Data Grids Densos e Tabelas Corporativas
* **Densidade:** Oferecer controle de densidade (*Compact*, *Standard*, *Comfortable*).
* **Alinhamento:** Textos alinhados à esquerda; números, datas e valores monetários alinhados à direita com `font-variant-numeric: tabular-nums`.
* **Navegação e Escala:** Cabeçalho fixo (*sticky header*), primeira coluna fixa em scroll horizontal (se aplicável), ordenação clara, filtros combináveis (*facets*) e busca global.
* **Ações em Massa:** Checkbox de seleção com barra flutuante (*bulk action bar*) exibindo contagem de selecionados.
* **Responsividade:** Em telas pequenas, usar scroll horizontal controlado com indicador visual OU transformar linhas em *stacked cards* (dependendo da necessidade de comparação).

### 4.3. Dashboards Analíticos e Operacionais
* **Hierarquia (Pirâmide Invertida):**
  1. Topo: KPIs principais (*Stat Cards* com valor atual, variação percentual/delta e período de comparação).
  2. Meio: Tendências e gráficos principais (máximo de 2 a 3 gráficos por dobra).
  3. Base: Tabelas detalhadas e logs acionáveis.
* **Visualização de Dados:** Escolher o gráfico certo (Linha = tendência temporal; Barra = comparação categórica; Evitar gráficos de pizza com $> 4$ fatias). Nunca depender apenas de cor para diferenciar séries (usar padrões, rótulos diretos e tooltips interativos).
* **Filtros Globais:** Seletor de período (*Date Range Picker*) e filtros de contexto fixos no topo, afetando todos os widgets de forma sincronizada.

### 4.4. E-commerce / Lojas Virtuais
* **PLP (Listagem de Produtos):** Filtros em *sidebar* (desktop) ou *drawer* (mobile), ordenação visível, cards com imagem limpa, título, preço (destaque para desconto/parcelamento), avaliações e ação rápida.
* **PDP (Página de Produto):** Galeria de imagens com zoom, seletor claro de variantes (cor/tamanho com indicação de estoque esgotado), CTA "Comprar/Adicionar" de altíssimo contraste acima da dobra, cálculo de frete transparente e prova social (reviews).
* **Carrinho e Checkout:** Resumo persistente do pedido, zero distrações no checkout (remover menu principal), preenchimento automático de endereço via CEP, transparência total de taxas e selos de segurança.

### 4.5. Blogs, Portais e Plataformas Editoriais
* **Tipografia e Legibilidade:** Prioridade máxima. Largura de coluna entre `60ch` e `75ch`, tamanho de fonte base $\ge 16\text{px}$–`18px`, `line-height` entre `1.6` e `1.8`.
* **Escaneabilidade:** Sumário (*Table of Contents*) fixo para artigos longos, uso generoso de subtítulos (H2/H3), *callouts*, citações e tempo estimado de leitura.
* **Mídia:** *Lazy loading* em imagens abaixo da dobra, legendas descritivas e código formatado com botão de copiar (se técnico).

### 4.6. Ensino a Distância (LMS / EdTech)
* **Ambiente de Estudo (Player):** Layout focado (modo teatro/distração zero), player de vídeo com controles acessíveis (velocidade, legendas, capítulos) + barra lateral retrátil com grade curricular e progresso.
* **Progresso e Motivação:** Barras de progresso claras por módulo e curso, marcação de aula concluída, próximos passos evidentes.
* **Avaliações e Quizzes:** Feedback imediato ou consolidado claro, temporizador discreto (se houver) e proteção contra perda de respostas em caso de queda de conexão.

### 4.7. Workspaces / SaaS Transacionais (Kanban, Editores, Chat)
* **Eficiência (Power Users):** Suporte a atalhos de teclado e *Command Palette* (`Cmd/Ctrl + K`).
* **Optimistic UI:** Ações como mover card, enviar mensagem ou marcar tarefa devem refletir instantaneamente na UI, com *rollback* suave em caso de erro de rede.
* **Gestão de Espaço:** Painéis redimensionáveis/recolhíveis para maximizar a área de trabalho útil.

---

## 5. Template de Especificação Compacta (UI-Spec)

Para economizar tokens entre as Fases 0 a 4, o agente deve gerar este artefato enxuto antes de iniciar a codificação (Fase 5):

```yaml
ui_spec:
  feature: "<Nome da Tela/Funcionalidade>"
  archetype: "<Formulário | DataGrid | Dashboard | Ecommerce | Blog | LMS | Workspace>"
  primary_jtbd: "<Objetivo principal do usuário>"
  target_viewport: "<Mobile-first | Desktop-first | Responsive>"
  assumptions:
    - "<Smart default assumido para mitigar ambiguidade>"
  layout_shell: "<Sidebar + Topbar | Single Column | Split View>"
  states_matrix:
    empty: "<Comportamento>"
    loading: "<Skeleton / Spinner>"
    error: "<Inline / Banner / Toast + Retry>"
    overflow: "<Ellipsis / Pagination / Virtualization>"
  components_tree:
    - name: "<Organismo/Template>"
      children: ["<Molécula 1>", "<Átomo 1>"]
      a11y: "<Semântica, teclado, ARIA>"
  dod_checks:
    - "WCAG AA Contrast & Keyboard Nav"
    - "Zero CLS & Responsive 320px-1920px"
```

---

## 6. Anti-Padrões Bloqueados (Proibições Expressas)

O agente **NUNCA** deve:
1. Criar botões ou links sem estado visual de `:focus-visible`.
2. Usar apenas cor para comunicar erro ou status (sempre combinar com ícone ou texto).
3. Entregar telas com dados *hardcoded* que quebram quando o texto tem 3x o tamanho esperado.
4. Omitir estados de carregamento (*loading*) e vazio (*empty*) em componentes assíncronos.
5. Usar `<div>` com `onClick` onde deveria haver `<button type="button">` ou `<a href="...">`.
6. Perguntar coisas triviais ao usuário em múltiplos turnos quando um *smart default* de mercado resolve com segurança.