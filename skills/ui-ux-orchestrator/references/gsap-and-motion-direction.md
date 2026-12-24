# Direção de Motion e Engenharia GSAP Idiomática

> Módulo carregado no **Gate 6**, no modo `refine` e em fluxos com timelines, ScrollTrigger, Flip ou Lottie.
> Sintetiza `LottieFiles/motion-design-skill` e `greensock/gsap-skills`.

## 1. Direção Coreográfica Antes do Código (`LottieFiles/motion-design-skill`)

Defina a intenção do movimento antes de escolher a biblioteca:

1. **Coreografia em 3 Camadas:** organize toda entrada relevante em camada `Hero` (foco principal), `Secondary` (controles auxiliares) e `Ambient` (contra-movimento discreto de `20%` a `30%`).
2. **Peso e Escala:** elementos leves respondem entre `120ms` e `200ms`; superfícies maiores animam entre `220ms` e `380ms`.
3. **Proibição de `linear` Espacial:** aplique `power2.out`, `expo.out`, `cubic-bezier(0.22, 1, 0.36, 1)` ou física `spring` em deslocamentos espaciais (`MOTION_LINEAR_SPATIAL`).
4. **Proibição de Mudança Apenas em `opacity`:** combine fade com deslocamento sutil (`4px` a `12px`) ou escala (`0.97` até `1.0`).
5. **Princípios Disney para UI:** use antecipação curta (`<= 60ms`), *follow-through* nos elementos secundários e arcos sutis em transições guiadas.
6. **Ativos Vetoriais Lottie:** prefira arquivos `.lottie` compactos (`dotLottie`) e pause reproduções contínuas fora da viewport.

---

## 2. Padrões Oficiais GSAP (`greensock/gsap-skills`)

| Área GSAP | Regra Determinística | Regra do `ui_code_gate.py` |
| :--- | :--- | :--- |
| **`gsap-core`** | Prefira aliases GPU (`x`, `y`, `xPercent`, `yPercent`, `scale`, `rotation`) e `autoAlpha`. | `MOTION_LAYOUT_THRASHING` |
| **`gsap-timeline`** | Coordene sequências com rótulos nomeados, `defaults` compartilhados e posições (`"<"`, `"-=0.12"`). | Revisão técnica |
| **`gsap-scrolltrigger`** | Chame `gsap.registerPlugin(ScrollTrigger)` uma única vez antes de criar triggers. | `GSAP_MISSING_REGISTER_PLUGIN` |
| **`gsap-react`** | Encapsule tweens e timelines em `useGSAP(() => { ... }, { scope })` para limpeza no StrictMode. | `GSAP_REACT_NO_CONTEXT` |
| **`gsap-plugins`** | Registre `Flip`, `Draggable`, `ScrollSmoother` ou `MotionPathPlugin` explicitamente antes do uso. | `GSAP_MISSING_REGISTER_PLUGIN` |
| **`gsap-performance`** | Use `overwrite: "auto"`, evite `filter` pesado e execute `ScrollTrigger.refresh()` após mudanças de DOM. | `MOTION_LAYOUT_THRASHING` |

---

## 3. Acessibilidade Vestibular Obrigatória (`gsap.matchMedia()`)

Todo componente React com animações GSAP protege o movimento com `gsap.matchMedia()` e respeita `prefers-reduced-motion: reduce` (`MOTION_NO_REDUCED_GUARD_JS`):

```tsx
useGSAP(() => {
  const mm = gsap.matchMedia();
  mm.add("(prefers-reduced-motion: no-preference)", () => {
    gsap.from(".hero-primary", { y: 12, autoAlpha: 0, duration: 0.45, ease: "power2.out" });
  });
  return () => mm.revert();
}, { scope: containerRef });
```
