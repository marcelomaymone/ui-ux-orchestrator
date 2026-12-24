# Densidade de Produto, Tokens W3C DTCG & Playbooks Utilitários

> Módulo carregado sob demanda para **Perfil Produto Denso** (SaaS B2B, Dashboards, Data Grids, Formulários Complexos, LMS e Workspaces).
> Base conceitual: `Dammyjay93/interface-design`, `plugin87/ux-ui-agent-skills` (W3C DTCG) e `shadcn/ui`.

---

## 1. Escala de Densidade, Geometria e Tokens Semânticos

### 1.1. Escala Padrão de Densidade
Mantenha alturas rigorosamente idênticas entre botões, inputs e selects na mesma linha de ação:

| Modo de Densidade | Altura de Controle | Padding Horizontal | Fonte Base UI | Caso de Uso Ideal |
| :--- | :---: | :---: | :---: | :--- |
| **`compact`** | `28px` – `32px` | `8px` – `10px` | `12px` – `13px` | Data Grids financeiros, IDEs, tabelas de logs, barras de filtro densas. |
| **`comfortable`** *(padrão)* | `36px` | `12px` – `14px` | `14px` | SaaS B2B geral, painéis administrativos, configurações e CRMs. |
| **`spacious`** | `44px` | `16px` | `16px` | Fluxos mobile/touch (Lei de Fitts `>= 44x44px`), onboarding e checkouts. |

### 1.2. Regras Geométricas e Tipográficas Inegociáveis
- **Números Tabulares Obrigatórios:** toda coluna numérica, KPI, preço, contador, cronômetro ou data exige `font-variant-numeric: tabular-nums` para alinhamento vertical perfeito dos dígitos.
- **Raios Concêntricos:** em elementos aninhados, aplique `raio_externo = raio_interno + padding` (ex.: botão interno com `radius: 6px` dentro de barra com `padding: 4px` exige contêiner externo com `radius: 10px`).
- **Camadas por Borda Sutil (Não Sombra Pesada):** em interfaces densas, separe superfícies com bordas de `1px` (`--border-subtle`) e incremento leve de luminosidade entre `--bg-canvas`, `--bg-surface` e `--bg-elevated`.

### 1.3. Hierarquia W3C Design Tokens (DTCG)
1. **Primitivos:** valores brutos sem contexto (`slate-900`, `blue-600`, `space-4`). *Nunca consumidos diretamente pelos componentes.*
2. **Semânticos:** intenção na interface (`--bg-surface`, `--text-secondary`, `--action-primary`, `--status-danger`). *Camada padrão de consumo.*
3. **Componente:** overrides isolados quando indispensável (`--table-header-bg`, `--input-border-focus`).

---

## 2. Playbooks Canônicos por Arquétipo de Produto

### 2.1. Formulários (Simples, Complexos e Multi-Step Wizards)
- **Fluxo Vertical Único:** prefira coluna única para maximizar velocidade de preenchimento; divida linha apenas para pares naturais curtos (ex.: `CEP` + `UF`, `Data Início` + `Data Fim`).
- **Labels Permanentes:** `<label>` sempre visível acima do campo. **Proibido** usar `placeholder` como substituto de rótulo.
- **Validação *Reward Early, Punish Late*:** valide no `onBlur` (ao sair do campo) e revalide no `onChange` **somente após** o campo já ter apresentado erro. Vincule a mensagem ao input com `aria-describedby` e `aria-invalid="true"`.
- **Wizards Multi-Step:** exiba etapa atual e total (`Passo 2 de 4`), permita voltar sem perda de estado e previna envio duplicado travando o botão primário durante submissão sem alterar sua largura.

### 2.2. Data Grids Densos e Tabelas Corporativas
- **Alinhamento Semântico:** texto e identificadores nominais alinhados à **esquerda**; valores monetários, quantidades, percentuais e métricas alinhados à **direita** (`tabular-nums`); badges curtos ou checkboxes centralizados.
- **Escala e Navegação:** cabeçalho fixo (`position: sticky; top: 0`), ordenação explícita (`aria-sort`), busca com `debounce` (`300ms`), facetas combináveis com contador ativo e botão `"Limpar filtros"`.
- **Ações em Massa (*Bulk Actions*):** ao selecionar `>= 1` linha via checkbox (com suporte a estado `indeterminate` no topo), exiba barra de ação contextual indicando `"N itens selecionados"`.
- **Performance & Mobile:** virtualize linhas acima de `100` registros visíveis. Em telas estreitas (`< 768px`), use contêiner com scroll horizontal sinalizado e primeira coluna fixa, ou converta em *cards* estruturados quando comparação colunar não for crítica.

### 2.3. Dashboards Analíticos e Operacionais
- **Pirâmide Invertida:**
  1. **Topo:** 3 a 5 *Stat Cards* com métrica principal, variação relativa (ex.: `+12,4% vs. mês anterior`) e contexto temporal claro.
  2. **Meio:** até 2 ou 3 gráficos primários por dobra (Linha/Área = série temporal; Barra horizontal = ranking categórico; evite pizza com `> 4` fatias).
  3. **Base:** tabela acionável filtrada pelo contexto superior.
- **Acessibilidade de Dados:** nunca diferencie séries apenas pela cor; combine traço, rótulo direto, ícone de tendência (`↑` / `↓`) e tooltip navegável por teclado. Sincronize filtros globais (ex.: *Date Range*) via query string da URL.

### 2.4. Ambientes de Ensino (LMS / EdTech)
- **Modo Foco:** área principal dedicada ao conteúdo/player com controles acessíveis por teclado (velocidade, legendas, capítulos) e grade curricular lateral retrátil exibindo percentual concluído por módulo.
- **Continuidade e Avaliações:** botão evidente de `"Continuar de onde parou"`, salvamento incremental de respostas em quizzes contra queda de rede e feedback explicativo imediato ou ao final da tentativa.

### 2.5. Workspaces Transacionais (Kanban, Editores, Chat, Ferramentas IA)
- **Atalhos e *Command Palette*:** ofereça atalhos documentados e paleta rápida (`Cmd/Ctrl + K`) sem capturar atalhos nativos do navegador ou leitor de tela.
- **URL como Estado & *Optimistic UI*:** reflita aba ativa, item aberto, filtro e ordenação na URL. Aplique atualização otimista imediata em ações frequentes (mover card, favoritar, renomear) com *rollback* determinístico e notificação clara se a API falhar.
