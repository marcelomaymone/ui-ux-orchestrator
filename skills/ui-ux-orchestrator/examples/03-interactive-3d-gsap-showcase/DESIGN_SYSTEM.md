---
artifact_type: design-system
phase: ux-ui
lang: pt-BR
ste_mode: descriptive
vertical_catalog_id: devtools-ai
color_schemes: light-dark
version: 3.0.0
name: "DevTools, Cloud Infrastructure & AI Agents"
description: "Dual-Spec Design System for DevTools, Cloud Infrastructure & AI Agents (devtools-ai) aligned with W3C DTCG and Sally DESIGN.md."
colors:
  canvas: "#F7F8FA"
  surface: "#FFFFFF"
  elevated: "#FFFFFF"
  text-primary: "#111318"
  text-secondary: "#3F3F46"
  action-primary: "#18181B"
  action-primary-fg: "#FFFFFF"
  status-danger: "#B91C1C"
  status-success: "#15803D"
  border-focus: "#0369A1"
  dark-canvas: "#090A0D"
  dark-surface: "#12141A"
typography:
  display: "Space Grotesk"
  body: "IBM Plex Sans"
  mono: "IBM Plex Mono"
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

# Design System Dual-Spec — DevTools, Cloud Infrastructure & AI Agents (`DESIGN_SYSTEM.md`)

> Documento canônico unificando W3C DTCG e o contrato `DESIGN.md` da Sally. Valide com `ste_linter.py --phase ux-ui --strict`.

## 1. Perfil de Superfície e Direção Estética

- **Modo Dominante:** `Produto Denso`.
- **Arquétipo Primário:** `Workspace`.
- **Densidade Padrão:** `compact`.
- **Direção Visual:** Tecnico Industrial Grafite

## 2. Tipografia e Contraste Verificado

| Papel Tipográfico | Tipo | Família | Métrica |
| :--- | :--- | :--- | :--- |
| **Display** | `string` | `Space Grotesk` | Contraste texto base `17.5:1` (WCAG 2.2 AA). |
| **Corpo** | `string` | `IBM Plex Sans` | Largura entre `60ch` e `75ch`. |
| **Dados** | `string` | `IBM Plex Mono` | `tabular-nums`. |

## 3. Tokens Semânticos de Cor (W3C DTCG)

| Token Semântico | Tipo | Claro | Escuro |
| :--- | :--- | :--- | :--- |
| `--bg-canvas` | `color` | `#F7F8FA` | `#090A0D` |
| `--bg-surface` | `color` | `#FFFFFF` | `#12141A` |
| `--bg-elevated` | `color` | `#FFFFFF` | `#1B1F27` |
| `--text-primary` | `color` | `#111318` | `#F4F4F5` |
| `--text-secondary` | `color` | `#3F3F46` | `#D4D4D8` |
| `--action-primary` | `color` | `#18181B` (17.7:1) | `#38BDF8` |
| `--status-danger` | `color` | `#B91C1C` | `#FCA5A5` |
| `--border-focus` | `color` | `#0369A1` | `#38BDF8` |

## 4. Espaçamento e Motion

- **Grade Espacial:** Unidade base de `4px` com controles em `28px`, `36px` ou `44px`.
- **Física de Motion:** Animar apenas `transform`, `opacity` ou `clip-path` com `cubic-bezier(0.22, 1, 0.36, 1)`.
- **Proteção Vestibular:** Respeitar `@media (prefers-reduced-motion: reduce)` em `0.01ms`.

## 5. Segurança STRIDE e Padrão Global de Estados

- **Foco Prioritário:** Sanitizacao estrita de markdown e output de LLM contra XSS, AbortController em streaming e mascara de API keys.
- **Estados e Fluxos de Navegação:** todo componente interativo implementa estados de carregamento (`skeleton`), vazio, erro e foco por teclado.
