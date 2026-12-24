# Densidade de Produto, Tokens W3C DTCG e Primitivos `shadcn/ui`

> Módulo carregado para **Perfil Produto Denso** (SaaS, Dashboards, Data Grids, Formulários, LMS, Workspaces) e no modo `tokens`.
> Sintetiza `Dammyjay93/interface-design`, `plugin87/ux-ui-agent-skills` (W3C DTCG) e `shadcn-ui/ui`.

---

## 1. Escala de Densidade, Geometria e Hierarquia W3C DTCG

Mantenha botões, campos `<input>` e seletores com altura idêntica na mesma barra horizontal:

| Modo de Densidade | Altura do Controle | Padding Horizontal | Fonte Base | Domínio Recomendado |
| :--- | :---: | :---: | :---: | :--- |
| **`compact`** | `28px` a `32px` | `8px` a `10px` | `12px` a `13px` | Data Grids financeiros, logs, cibersegurança e IDEs. |
| **`comfortable`** | `36px` | `12px` a `14px` | `14px` | Padrão para SaaS B2B, painéis administrativos, CRMs e LMS. |
| **`spacious`** | `44px` | `16px` | `16px` | Interfaces mobile touch (`>= 44px`), saúde, governo e checkouts. |

### Regras Geométricas e Camadas de Tokens

- **Números Tabulares:** aplique `font-variant-numeric: tabular-nums` em KPIs, preços, datas, contadores e colunas numéricas.
- **Raios Concêntricos:** calcule cantos aninhados pela fórmula `raio_externo = raio_interno + padding` (ex.: `6px + 4px = 10px`).
- **Três Camadas W3C DTCG:** isole tokens **Primitivos** (`#0F52BA`), exponha tokens **Semânticos** (`--action-primary`, `--bg-surface`) aos componentes e restrinja tokens de **Componente** a exceções documentadas.

---

## 2. Protocolo de Composição com `shadcn/ui` e `components.json`

Quando o repositório contiver `components.json` (stack React e Tailwind CSS):

1. Leia `components.json` primeiro para respeitar aliases de importação (`@/components/ui`), prefixos CSS e biblioteca de ícones configurada.
2. Componha telas sobre primitivos instalados (`Dialog`, `Sheet`, `Popover`, `Select`, `Table`) sem reescrever gestão manual de foco que o Radix ou Base UI já entrega.
3. Consuma variáveis semânticas do tema (`bg-background`, `bg-card`, `text-foreground`, `text-muted-foreground`, `border-border`) evitando cores hexadecimais literais no JSX.
4. Estenda variantes com `cva` preservando encaminhamento de `ref` e atributos HTML nativos.

---

## 3. Playbooks Canônicos dos 5 Arquétipos Utilitários

### 3.1. Formulários e Wizards Multi-Etapa

- Estruture formulários em coluna única; divida linha somente em pares curtos naturais como `CEP` e `UF`.
- Mantenha `<label>` visível permanente acima de cada controle; nunca use `placeholder` como substituto de rótulo.
- Valide no `onBlur` e revalide no `onChange` apenas após o primeiro erro, vinculando mensagens via `aria-describedby` e `aria-invalid="true"`.
- Em Wizards, mostre progresso numérico (`Etapa 2 de 4`), preserve dados ao voltar e trave envio duplicado mantendo largura fixa no botão.

### 3.2. Data Grids e Tabelas Corporativas

- Alinhe textos à esquerda, números e moedas à direita (`tabular-nums`) e caixas de seleção ao centro.
- Fixe o cabeçalho (`position: sticky; top: 0`), exponha ordenação com `aria-sort` e aplique `debounce` de `300ms` na busca.
- Exiba barra contextual de ações em lote quando `>= 1` linha estiver marcada, suportando checkbox mestre `indeterminate`.
- Paginar ou virtualizar listas acima de `100` linhas visíveis; em viewports `< 768px`, sinalize rolagem horizontal com primeira coluna fixa ou empilhe cartões.

### 3.3. Dashboards Analíticos e Operacionais

- Organize em pirâmide invertida: 3 a 5 *Stat Cards* com variação percentual no topo, até 3 gráficos no meio e tabela filtrável na base.
- Escolha gráficos objetivos: linha para tendência temporal, barra horizontal para ranking categórico e zero gráfico de pizza com `> 4` fatias.
- Diferencie séries combinando padrão de traço, rótulo direto e ícone (`↑` ou `↓`); sincronize filtros de período na URL.

### 3.4. Ambientes de Ensino (LMS e EdTech)

- Priorize área de estudo sem distração com controles de mídia operáveis por teclado e grade curricular lateral retrátil com percentual concluído.
- Destaque ação `"Continuar aula"` e salve respostas de avaliações incrementalmente contra quedas de conexão.

### 3.5. Workspaces Transacionais (Kanban, Editores e Ferramentas IA)

- Ofereça paleta de comandos (`Cmd/Ctrl + K`) sem capturar atalhos nativos do navegador ou leitores de tela.
- Reflita aba, item ativo e filtro na URL e aplique atualização otimista com `rollback` determinístico e alerta claro em caso de erro HTTP.
