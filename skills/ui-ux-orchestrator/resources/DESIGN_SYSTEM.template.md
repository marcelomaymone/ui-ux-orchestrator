---
artifact_type: design-system
phase: ux-ui
lang: pt-BR
ste_mode: descriptive
vertical_catalog_id: saas-b2b
color_schemes: light-dark
version: 4.0.0
name: "Design System Dual-Spec"
description: "Fonte única da verdade compatível com W3C DTCG e com o schema DESIGN.md da Sally."
colors:
  canvas: "#F8FAFC"
  surface: "#FFFFFF"
  elevated: "#F1F5F9"
  text-primary: "#0F172A"
  text-secondary: "#475569"
  action-primary: "#1D4ED8"
  action-primary-fg: "#FFFFFF"
  status-danger: "#B91C1C"
  status-success: "#15803D"
  border-focus: "#2563EB"
typography:
  display: "Plus Jakarta Sans"
  body: "Inter"
  mono: "JetBrains Mono"
rounded:
  control: "6px"
  card: "12px"
  dialog: "16px"
spacing:
  unit: "4px"
  compact: "28px"
  comfortable: "36px"
  spacious: "44px"
components:
  button-primary:
    background: "{colors.action-primary}"
    color: "{colors.action-primary-fg}"
    radius: "{rounded.control}"
  surface-card:
    background: "{colors.surface}"
    radius: "{rounded.card}"
---

# Design System — Fonte Única da Verdade (`DESIGN_SYSTEM.md`)

> Documento canônico Dual-Spec que unifica tokens W3C DTCG e o contrato `DESIGN.md` da Sally. Valide alterações com `ste_linter.py --phase ux-ui --strict`.

## 1. Perfil de Superfície e Direção Estética

- **Modo Dominante:** `Produto Denso` (alternativas permitidas: `Expressivo` ou `Híbrido`).
- **Arquétipo Primário:** `Dashboard` (opções: `Formulario`, `DataGrid`, `Ecommerce`, `Editorial`, `LMS`, `Workspace`).
- **Tese Visual:** Superfícies neutras em camadas com bordas de `1px` e contraste WCAG 2.2 AA >= 4.5:1.
- **Restrições Anti-Slop:** Proibir gradientes decorativos sem função semântica, cartões duplamente aninhados e sombras difusas pesadas.

## 2. Tipografia e Escala Modular

| Papel Tipográfico | Tipo | Família e Configuração | Tamanho e Linha |
| :--- | :--- | :--- | :--- |
| **Display e Títulos** | `string` | Fonte primária com `letter-spacing: -0.02em` e `text-wrap: balance`. | `24px` a `36px`, linha `1.2`. |
| **Corpo de Leitura** | `string` | Fonte de interface com largura máxima entre `60ch` e `75ch`. | `16px`, linha `1.5`. |
| **Dados e Métricas** | `string` | Fonte monoespaçada ou `font-variant-numeric: tabular-nums`. | `14px`, linha `1.4`. |
| **Rótulos e Legendas** | `string` | Fonte de interface com peso `500`. | `12px`, linha `1.35`. |

## 3. Tokens Semânticos de Cor (Padrão W3C DTCG)

Configure `color-scheme: light dark` na raiz CSS. Nunca codifique valores hexadecimais literais fora da camada de tokens.

| Token Semântico | Tipo | Papel na Interface | Requisito de Contraste |
| :--- | :--- | :--- | :--- |
| `--bg-canvas` | `color` | Plano de fundo principal da tela nos temas claro e escuro. | Base neutra para contraste >= 4.5:1. |
| `--bg-surface` | `color` | Cartões, painéis, tabelas e barras laterais. | Diferenciação perceptível com borda de `1px`. |
| `--bg-elevated` | `color` | Modais `<dialog>`, menus `popover` e gavetas. | Destaque sobre `--bg-surface` com foco visível. |
| `--text-primary` | `color` | Títulos, valores principais e rótulos de formulário. | Contraste WCAG 2.2 AA >= 7.0:1 recomendado. |
| `--text-secondary` | `color` | Metadados, descrições auxiliares e cabeçalhos de coluna. | Contraste WCAG 2.2 AA >= 4.5:1 obrigatório. |
| `--action-primary` | `color` | Botão de ação principal (máximo 1 CTA por contexto). | Contraste >= 4.5:1 no texto e >= 3.0:1 na borda. |
| `--status-danger` | `color` | Mensagens de erro e confirmações destrutivas. | Sempre acompanhado por ícone e texto explícito. |
| `--border-focus` | `color` | Anel `:focus-visible` para navegação por teclado. | Espessura >= `2px` e contraste >= 3.0:1. |

## 4. Espaçamento, Densidade e Responsividade

- **Grade Espacial:** Unidade base de `4px` (`4px`, `8px`, `12px`, `16px`, `24px`, `32px`, `48px`, `64px`).
- **Escala de Densidade:** Controles alinhados em `28px` (compacto), `36px` (padrão) ou `44px` (toque mobile).
- **Raios Concêntricos:** Calcular raio externo pela fórmula `raio_externo = raio_interno + padding`.
- **Breakpoints Responsivos:** Suportar viewports de `320px` até `1920px` com CSS Grid, Flexbox, propriedades lógicas e Container Queries.

## 5. Física de Motion e Micro-interações

- **Curva de Entrada e Saída:** Utilizar `cubic-bezier(0.22, 1, 0.36, 1)` apenas em `transform`, `opacity` ou `clip-path`.
- **Orçamento Temporal:** Limitar micro-interações a `120ms` e transições de modais ou gavetas a `220ms`.
- **Acessibilidade Vestibular:** Reduzir durações sob `@media (prefers-reduced-motion: reduce)` para <= `0.01ms`.

## 6. Padrão Global de Estados e Fluxos de Navegação

Todo componente interativo ou fluxo assíncrono implementa estados de carregamento (`skeleton`), vazio (com CTA), erro (com recuperação) e foco por teclado.
