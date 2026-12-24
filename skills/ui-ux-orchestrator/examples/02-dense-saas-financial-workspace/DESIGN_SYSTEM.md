---
artifact_type: design-system
phase: ux-ui
lang: pt-BR
ste_mode: descriptive
vertical_catalog_id: fintech
color_schemes: light-dark
version: 2.0.0
---

# Design System — Workspace Financeiro B2B (`DESIGN_SYSTEM.md`)

## 1. Perfil de Superfície e Direção Estética

- **Modo Dominante:** `Produto Denso` orientado pela precisão institucional da vertical `fintech`.
- **Arquétipo Primário:** `Workspace` combinando KPIs de `Dashboard`, `DataGrid` virtualizado e `<dialog>` destrutivo.
- **Tese Visual:** Camadas neutras com divisores de `1px`, primitivos `shadcn/ui` e contraste WCAG 2.2 AA >= 4.5:1.
- **Restrições Anti-Slop:** Proibir sombras difusas pesadas, gradientes ornamentais e cores literais fora dos tokens semânticos.

## 2. Tipografia e Escala Modular

| Papel Tipográfico | Tipo | Família e Configuração | Tamanho e Linha |
| :--- | :--- | :--- | :--- |
| **Títulos de Visão** | `string` | `'Plus Jakarta Sans', system-ui, sans-serif` peso `600`. | `20px`, linha `1.25`. |
| **Interface e Rótulos** | `string` | `'Inter', system-ui, sans-serif` peso `500`. | `13px`, linha `1.4`. |
| **Moeda, Datas e IDs** | `string` | `'JetBrains Mono', monospace` com `tabular-nums`. | `13px`, linha `1.4`. |

## 3. Tokens Semânticos de Cor (W3C DTCG + Tailwind/`shadcn`)

Os componentes consomem classes semânticas (`bg-background`, `bg-card`, `text-foreground`, `text-muted-foreground`, `border-border`) mapeadas para tokens CSS.

| Token Semântico | Tipo | Papel na Interface | Requisito de Contraste |
| :--- | :--- | :--- | :--- |
| `--bg-canvas` | `color` | Plano de fundo do shell (`bg-background`). | Contraste >= 15.0:1 com `--text-primary`. |
| `--bg-surface` | `color` | Cartões de KPI e tabela corporativa (`bg-card`). | Borda `1px` nítida (`border-border`). |
| `--bg-elevated` | `color` | Barra contextual de lote e modal `<dialog>`. | Destaque sobre `--bg-surface`. |
| `--text-primary` | `color` | Valores monetários, títulos e identificadores (`text-foreground`). | Contraste WCAG 2.2 AA >= 7.0:1. |
| `--text-secondary` | `color` | Cabeçalhos de coluna e metadados (`text-muted-foreground`). | Contraste WCAG 2.2 AA >= 4.5:1. |
| `--action-primary` | `color` | Único botão CTA primário `"Exportar conciliação CSV"`. | Contraste >= 4.5:1 no rótulo. |
| `--status-danger` | `color` | Confirmação destrutiva `"Estornar selecionadas"`. | Combinado com ícone e confirmação digitada. |
| `--border-focus` | `color` | Anel `:focus-visible` de `2px` em linhas e controles. | Contraste WCAG 2.2 AA >= 3.0:1. |

## 4. Espaçamento, Densidade e Responsividade

- **Modo de Densidade:** `compact` com controles alinhados em `32px` no desktop e `44px` em viewports `< 768px`.
- **Raios Concêntricos:** Painéis externos com `12px`, padding interno de `4px` e botões internos com `8px`.
- **Escala e Responsividade:** Suporte de `320px` até `1920px` com cabeçalho fixo (`sticky`) e virtualização acima de `100` linhas.

## 5. Física de Motion e Micro-interações

- **Curva e Orçamento:** `cubic-bezier(0.16, 1, 0.3, 1)` em `120ms` restrito a `transform` e `opacity`.
- **Acessibilidade Vestibular:** Redução integral de movimento sob `@media (prefers-reduced-motion: reduce)`.

## 6. Padrão de Estados e Navegação

Filtros e ordenação sincronizam com a query string da URL, preservando os 9 estados obrigatórios sem perda de foco.
