# Motion Engineering, Física Tátil e Auditoria de Animações

> Módulo carregado no **Gate 6** e nos modos `refine` e `audit`.
> Sintetiza `emilkowalski/skills` (`emil-design-eng`, `animate`, `review-animations`) e `jakubkrehel/skills@better-motion`.
> Para timelines complexas, `ScrollTrigger`, `useGSAP`, coreografia em 3 camadas e `dotLottie`, carregue também [gsap-and-motion-direction.md](./gsap-and-motion-direction.md).

---

## 1. Lei da Frequência de Uso vs. Orçamento Temporal

- **Alta Frequência (`> 20x` por sessão):** abas, menus de contexto, *Command Palette* (`Cmd/Ctrl + K`) e foco em tabelas respondem entre `80ms` e `140ms`.
- **Média ou Baixa Frequência:** modais `<dialog>`, gavetas laterais e acordeões animam entre `180ms` e `240ms` para indicar origem espacial.
- **Assimetria de Saída:** configure a animação de fechamento cerca de `25%` abaixo da duração de abertura (ex.: entra em `200ms` e sai em `150ms`).
- **Tooltips Consecutivos:** após o primeiro tooltip aberto, exiba tooltips vizinhos seguintes com `0ms` de atraso e `0ms` de transição.

---

## 2. Tabela Canônica de Curvas `cubic-bezier` e Springs GPU

Anime exclusivamente `transform`, `opacity` ou `clip-path`. Proíba `linear` em deslocamentos espaciais:

| Componente ou Micro-interação | Entrada e Saída | Curva CSS (`cubic-bezier`) | Spring Equivalente | Propriedade GPU |
| :--- | :---: | :--- | :--- | :--- |
| **Pressão Tátil (`:active`)** | `100ms` / `120ms` | `cubic-bezier(0.22, 1, 0.36, 1)` | `stiffness: 500, damping: 32` | `transform: scale(0.98)` |
| **Tooltip, Menu ou Popover** | `120ms` / `90ms` | `cubic-bezier(0.16, 1, 0.3, 1)` | `stiffness: 460, damping: 34` | `opacity` + `scale(0.96 -> 1)` ancorado ao gatilho |
| **Command Palette (`Cmd+K`)** | `130ms` / `90ms` | `cubic-bezier(0.16, 1, 0.3, 1)` | `stiffness: 480, damping: 36` | `opacity` + `scale(0.98 -> 1)` |
| **Modal `<dialog>` Central** | `200ms` / `150ms` | `cubic-bezier(0.22, 1, 0.36, 1)` | `stiffness: 380, damping: 30` | `opacity` + `translateY(6px -> 0) scale(0.97 -> 1)` |
| **Drawer ou Sheet Lateral** | `240ms` / `180ms` | `cubic-bezier(0.32, 0.72, 0, 1)` | `stiffness: 340, damping: 32` | `transform: translate3d(100%, 0, 0) -> translate3d(0, 0, 0)` |
| **Toast de Status** | `220ms` / `160ms` | `cubic-bezier(0.22, 1, 0.36, 1)` | `stiffness: 360, damping: 28` | `opacity` + `translateY(12px -> 0)` |
| **Pulso de `skeleton`** | `1600ms` contínuo | `ease-in-out` | `stiffness: 120, damping: 20` | `opacity` entre `0.55` e `1.0` |

---

## 3. Protocolo `review-animations` e Acessibilidade Vestibular

1. **Bloqueio de *Layout Thrashing* (`MOTION_LAYOUT_THRASHING`):** nunca utilize `transition: all`, `transition-all` nem anime `width`, `height`, `top`, `left`, `margin` ou `padding`; prefira técnica **FLIP** ou **View Transitions API**.
2. **Interrupção Imediata:** mantenha controles responsivos durante a transição (`INP` <= `200ms`), revertendo o movimento do ponto atual se o usuário fechar antes do fim.
3. **Proteção Vestibular Obrigatória (`MOTION_NO_REDUCED_QUERY`):** toda folha CSS com transições ou `@keyframes` inclui o bloco abaixo:

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```
