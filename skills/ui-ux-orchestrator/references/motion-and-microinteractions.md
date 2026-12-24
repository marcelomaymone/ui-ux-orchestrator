# Motion Engineering & Micro-interações Táteis

> Módulo carregado sob demanda na **Fase de Motion Engineering & Polimento**.
> Base conceitual: `emilkowalski/skills` e `jakubkrehel/skills@better-motion`.

---

## 1. Lei da Frequência vs. Propósito Espacial

- **Alta Frequência (`> 20x` por sessão):** troca de abas, abertura de *Command Palette* (`Cmd/Ctrl + K`), menus de contexto e navegação por teclado em tabelas devem ser **instantâneos ou ultra-rápidos (`80ms–140ms`)**. Animações lentas em ferramentas de uso diário geram sensação de lentidão.
- **Média/Baixa Frequência:** modais `<dialog>`, *drawers* laterais, acordeões e transições de onboarding usam movimento curto (`180ms–260ms`) estritamente para comunicar **origem espacial, hierarquia de camadas ou confirmação física**.
- **Assimetria Entrada vs. Saída:** a **saída** de um elemento deve ser ~`25%` mais rápida que sua **entrada** (ex.: abre em `200ms`, fecha em `150ms`), liberando imediatamente o foco visual para a tarefa do usuário.

---

## 2. Tabela Canônica de Curvas, Tempos e Springs por Componente

Proibido usar `linear` para deslocamento espacial (exceto barras de progresso contínuas ou spinners rotativos). Utilize exclusivamente propriedades aceleradas na GPU (`transform`, `opacity`, `clip-path`):

| Componente / Interação | Duração Entrada / Saída | Curva CSS (`cubic-bezier`) | Equivalente Spring (Framer / Web) | Transformação Recomendada |
| :--- | :---: | :--- | :--- | :--- |
| **Pressão Tátil (Botão / Card clicável)** | `100ms` / `120ms` | `cubic-bezier(0.22, 1, 0.36, 1)` | `stiffness: 500, damping: 32` | `scale(0.98)` no `:active` / `pointerdown` |
| **Tooltip / Menu Contextual / Popover** | `120ms` / `90ms` | `cubic-bezier(0.16, 1, 0.3, 1)` | `stiffness: 460, damping: 34` | `opacity: 0 -> 1` + `scale(0.96 -> 1)` com `transform-origin` ancorado ao gatilho |
| **Command Palette (`Cmd+K`)** | `130ms` / `90ms` | `cubic-bezier(0.16, 1, 0.3, 1)` | `stiffness: 480, damping: 36` | `opacity: 0 -> 1` + `scale(0.98 -> 1)` |
| **Modal `<dialog>` Central** | `200ms` / `150ms` | `cubic-bezier(0.22, 1, 0.36, 1)` | `stiffness: 380, damping: 30` | `opacity: 0 -> 1` + `translateY(6px -> 0) scale(0.97 -> 1)` |
| **Drawer / Sheet Lateral ou Mobile** | `240ms` / `180ms` | `cubic-bezier(0.32, 0.72, 0, 1)` | `stiffness: 340, damping: 32` | `translate3d(100%, 0, 0) -> translate3d(0, 0, 0)` |
| **Toast / Notificação** | `220ms` / `160ms` | `cubic-bezier(0.22, 1, 0.36, 1)` | `stiffness: 360, damping: 28` | `opacity: 0 -> 1` + `translateY(12px -> 0)` |
| **Skeleton Shimmer / Pulso Suave** | `1600ms` (loop) | `ease-in-out` | — | Pulso sutil de `opacity` (`0.55 <-> 1`) sem repintura pesada |

> **Nota sobre Tooltips Consecutivos:** quando um usuário já abriu um tooltip e move o cursor imediatamente para o botão vizinho, o segundo tooltip deve abrir com **`0ms` de delay e `0ms` de transição** para leitura contínua fluida.

---

## 3. Performance de Renderização, Cancelabilidade e Acessibilidade

1. **Zero Layout Thrashing:** nunca anime `width`, `height`, `top`, `left`, `margin` ou `padding` quadro a quadro. Para expansões de layout, utilize técnica **FLIP**, `grid-template-rows: 0fr -> 1fr` (com cautela em listas pequenas) ou a **View Transitions API** (`document.startViewTransition`).
2. **Interrupções Limpas:** transições CSS e animações JS nunca devem bloquear eventos de ponteiro ou teclado durante sua execução; se o usuário clicar para fechar no meio da abertura, reverta imediatamente a partir da posição atual.
3. **Respeito Obrigatório a `prefers-reduced-motion`:**
   Incorpore sempre na folha de tokens globais ou utilitários de animação:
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
