---
artifact_type: design-system
phase: ux-ui
lang: pt-BR
ste_mode: descriptive
vertical_catalog_id: ecommerce-luxury
color_schemes: light-dark
version: 2.0.0
---

# Design System — Torrefação Editorial (`DESIGN_SYSTEM.md`)

## 1. Perfil de Superfície e Direção Estética

- **Modo Dominante:** `Expressivo` calibrado com os verbos `/bolder` na tipografia e `/distill` nas superfícies.
- **Arquétipo Primário:** `Ecommerce` (Página de Produto PDP com confirmação em `<dialog>` modal).
- **Tese Visual:** Fundo marfim quente, divisores de `1px`, grid assimétrico `7/5` e contraste WCAG 2.2 AA >= 4.5:1.
- **Restrições Anti-Slop:** Proibir gradientes roxos, cartões duplamente aninhados e sombras difusas pesadas.

## 2. Tipografia e Escala Modular

| Papel Tipográfico | Tipo | Família e Configuração | Tamanho e Linha |
| :--- | :--- | :--- | :--- |
| **Display Editorial** | `string` | `'Fraunces', Georgia, serif` com `text-wrap: balance`. | `clamp(2rem, 4vw, 3.25rem)`, linha `1.12`. |
| **Corpo Descritivo** | `string` | `'DM Sans', system-ui, sans-serif` com coluna <= `65ch`. | `16px`, linha `1.65`. |
| **Preço e Estoque** | `string` | `'DM Mono', monospace` com `font-variant-numeric: tabular-nums`. | `18px`, linha `1.3`. |
| **Rótulos e Metadados** | `string` | `'DM Sans', system-ui, sans-serif` com peso `600`. | `13px`, linha `1.4`. |

## 3. Tokens Semânticos de Cor (W3C DTCG)

Todos os componentes consomem variáveis CSS de `tokens.css` sem valores hexadecimais literais na marcação HTML.

| Token Semântico | Tipo | Papel na Interface | Requisito de Contraste |
| :--- | :--- | :--- | :--- |
| `--bg-canvas` | `color` | Fundo editorial principal nos temas claro e escuro. | Contraste >= 14.0:1 com `--text-primary`. |
| `--bg-surface` | `color` | Painel de compra e seletor de estados. | Separado por borda de `1px` (`--border-subtle`). |
| `--bg-elevated` | `color` | Modal `<dialog>` de resumo da reserva. | Destaque nítido com captura de foco. |
| `--text-primary` | `color` | Título do microlote, preço e rótulos de formulário. | Contraste WCAG 2.2 AA >= 7.0:1. |
| `--text-secondary` | `color` | Notas sensoriais, altitude e instruções auxiliares. | Contraste WCAG 2.2 AA >= 4.5:1. |
| `--action-primary` | `color` | Único botão CTA primário `"Reservar microlote"`. | Contraste >= 7.0:1 com `--action-primary-fg`. |
| `--status-danger` | `color` | Mensagens de erro de CEP ou falha de reserva. | Combinado com ícone textual e `role="alert"`. |
| `--border-focus` | `color` | Anel `:focus-visible` de `2px` em controles interativos. | Contraste WCAG 2.2 AA >= 3.0:1. |

## 4. Espaçamento, Densidade e Responsividade

- **Grade Espacial:** Múltiplos de `4px` (`8px`, `12px`, `16px`, `24px`, `32px`, `48px`).
- **Densidade de Controles:**Modo `spacious` com altura mínima de `44px` cumprindo a Lei de Fitts em telas touch.
- **Raios Concêntricos:** Contêiner externo com `16px`, padding de `16px` ou controles internos com `8px`.
- **Responsividade:** Coluna única de `320px` a `899px` e grid assimétrico `7fr 5fr` a partir de `900px`.

## 5. Física de Motion e Micro-interações

- **Curva Tátil:** `cubic-bezier(0.22, 1, 0.36, 1)` aplicada exclusivamente em `transform` e `opacity`.
- **Durações:** `100ms` para pressão `:active` (`scale(0.98)`) e `200ms` para abertura do `<dialog>`.
- **Proteção Vestibular:** Durações reduzidas para `0.01ms` sob `@media (prefers-reduced-motion: reduce)`.

## 6. Padrão de Estados e Navegação

A barra de inspeção superior permite testar deterministicamente todos os 9 estados obrigatórios e alternar o tema ativo.
