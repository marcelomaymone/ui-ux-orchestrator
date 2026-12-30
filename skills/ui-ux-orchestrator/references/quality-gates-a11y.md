# Quality Gates Finais: WCAG 2.2 AA, Core Web Vitals, Diff Review e Runtime

> Módulo obrigatório no **Gate 6** e no modo `audit`.
> Sintetiza `vercel-labs/web-design-guidelines`, `addyosmani/web-quality-skills`, `jakubkrehel/skills` (`better-accessibility`, `interface-review`, `explain-interface`) e [`ui_code_gate.py`](../scripts/ui_code_gate.py).

---

## 1. Automação Estática Obrigatória (`ui_code_gate.py`)

Antes de encerrar qualquer implementação, refino ou auditoria, execute:

```bash
python3 <skill_dir>/scripts/ui_code_gate.py --path <arquivo_ou_pasta> --strict
```

Leia apenas o sumário de `<= 10` linhas no `stdout`. A entrega exige veredito `PASSED` (`exit 0`, `errors=0`, `warnings=0`). Exceções legítimas exigem comentário justificado `ui-gate-ignore: REGRA -- motivo técnico auditável`.

---

## 2. Checklist Binário dos 4 Gates de Engenharia

### Gate A — Semântica HTML5, Teclado e Foco (WCAG 2.2 AA)

- Ações utilizam `<button type="button">` ou `type="submit"`; mudanças de rota usam `<a href>` (`A11Y_NON_SEMANTIC_CLICK`).
- Estrutura emprega landmarks `<header>`, `<nav>`, `<main>` único, `<section>` rotulada e `<footer>`.
- Todos os controles exibem `:focus-visible` `>= 2px` com contraste `>= 3.0:1` (`A11Y_OUTLINE_REMOVED`).
- Sobreposições utilizam `<dialog>` modal com captura de foco, fechamento via `Escape` e devolução de foco ao gatilho.
- Áreas clicáveis respeitam `>= 44x44px` em mobile touch e `>= 32x32px` em desktop (`>= 24x24px` mínimo WCAG 2.5.8).

### Gate B — Formulários, Contraste e Matriz dos 9 Estados

- Todo `<input>`, `<select>` e `<textarea>` possui `<label>` visível associado ou `aria-label` em controle icônico (`A11Y_INPUT_NO_LABEL`).
- Contraste cumpre `>= 4.5:1` em texto normal e `>= 3.0:1` em texto grande, foco e borda de controle (`border_focus`); divisor decorativo (`border_subtle`) é medido e impresso como informativo, sem gate de 3.0 (WCAG 1.4.11 cobre componentes e gráficos essenciais, não divisores decorativos) — decisão registrada no catálogo nos temas `light` e `dark` (verificável com `design_catalog.py --pair`).
- Todos os **9 Estados Obrigatórios** estão implementados e verificados sem expor `undefined`, `null` ou `NaN`.

### Gate C — Core Web Vitals, Motion e Tokens W3C DTCG

- Imagens e `skeletons` reservam dimensões explícitas (`width` e `height` ou `aspect-ratio`) mantendo `CLS` <= `0.1` (`CWV_IMG_NO_DIMENSIONS` e `A11Y_IMG_MISSING_ALT`).
- Mídia principal acima da dobra declara `fetchpriority="high"` sem `loading="lazy"` (`LCP` <= `2500ms`); mídias inferiores usam `loading="lazy"`.
- Zero rolagem horizontal entre `320px` e `1920px`, `INP` <= `200ms`, `prefers-reduced-motion` ativo e zero cor hexadecimal literal fora da camada de tokens (`DTCG_HARDCODED_COLOR`).
- Fluxos GSAP em React usam `useGSAP` (`GSAP_REACT_NO_CONTEXT`), registram plugins (`GSAP_MISSING_REGISTER_PLUGIN`), evitam `linear` espacial (`MOTION_LINEAR_SPATIAL`) e protegem animações JS e WebGL (`MOTION_NO_REDUCED_GUARD_JS`).
- Cenas Three.js implementam descarte recursivo `.dispose()` de geometrias, materiais e renderer (`THREE_NO_DISPOSE`) e declaram `role="img"` com `aria-label`.

### Gate D — Segurança STRIDE e Arquitetura SOLID

- Zero `innerHTML` não sanitizado, zero `javascript:`, `rel="noopener noreferrer"` em links externos e zero token ou PII em `localStorage` ou URL.
- Componentes visuais desacoplados de transporte HTTP (`SOLID_INLINE_FETCH_JSX`), tipagem sem `any` (`SOLID_ANY_TYPE`), limpeza de listeners garantida e zero `TODO` (`CODE_OMISSION_TODO`).

---

## 3. Protocolo `interface-review` (Diffs Git) e `explain-interface`

No modo `audit` sobre PRs ou commits existentes:

1. Inspecione o diff (`git diff`) junto ao relatório de `ui_code_gate.py --strict`.
2. Ordene achados por severidade: **Bloqueante** (STRIDE, teclado, `CLS` > `0.1`), **Alto** (estado omitido, contraste `< 4.5:1`, SOLID) e **Médio** (microcopy, tokens).
3. Na ação `explain-interface` ou `/critique`, documente hierarquia visual, leis cognitivas atendidas, fluxo de foco e fronteiras STRIDE.

---

## 4. Auditoria em Runtime (Chrome DevTools MCP)

Com servidor local ativo e skills de navegador disponíveis no ambiente:

1. Acione `a11y-debugging` para validar árvore de acessibilidade viva, nomes computados e contraste real no DOM renderizado.
2. Acione `debug-optimize-lcp` e `inspect-in-devtools` para aferir `LCP`, `CLS`, ausência de erros no Console e responsividade em `375px` e `1280px`.
