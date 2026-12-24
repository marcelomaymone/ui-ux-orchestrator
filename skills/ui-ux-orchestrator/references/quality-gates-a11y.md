# Quality Gates Determinísticos: Acessibilidade (WCAG 2.2), CWV & Segurança

> Módulo carregado obrigatoriamente na **Fase Final de Auditoria (Definition of Done)** antes de declarar qualquer entrega de UI/UX concluída.
> Base conceitual: `vercel-labs/agent-skills@web-design-guidelines`, `jakubkrehel/skills@better-accessibility`, `addyosmani/web-quality-skills` e práticas STRIDE/SOLID.

---

## 1. Checklist Estático Bloqueante (Revisão de Código)

### Gate A — Semântica HTML5, Teclado & Foco (WCAG 2.2 AA)
- [ ] **Elementos Interativos Nativos:** ações disparam `<button type="button">` (ou `type="submit"` em `<form>`); mudanças de rota/URL usam `<a href="...">`. Zero `<div onClick>` ou `<span onClick>`.
- [ ] **Landmarks Estruturais:** página organizada com `<header>`, `<nav>`, `<main>` único, `<section>`/`<article>` rotulados e `<footer>`.
- [ ] **Foco Visível Nítido:** todos os controles exibem `:focus-visible` com espessura `>= 2px` e contraste `>= 3.0:1` contra o fundo adjacente. Nenhum `outline: none` sem substituto equivalente.
- [ ] **Sobreposições Acessíveis:** modais e gavetas usam `<dialog>` nativo (ou primitivo WAI-ARIA equivalente com `role="dialog"`, `aria-modal="true"`), prendem o foco (*focus trap*), fecham com `Escape` e devolvem o foco ao elemento acionador ao fechar.
- [ ] **Alvos de Toque (WCAG 2.5.8 / Lei de Fitts):** controles interativos respeitam área mínima efetiva (`>= 24x24px` estrito WCAG AA; `>= 44x44px` recomendado mobile e `>= 32x32px` desktop).

### Gate B — Formulários, Contraste & Matriz dos 9 Estados
- [ ] **Rótulos e Erros Associados:** todo `<input>`, `<select>` e `<textarea>` possui `<label for="...">` visível (ou `aria-label` em botão puramente icônico + `aria-hidden="true"` no `<svg>`). Erros apontam via `aria-describedby` e `aria-invalid="true"`.
- [ ] **Contraste Validado:** texto normal `>= 4.5:1`; texto grande (`>= 18pt` ou `>= 14pt bold`) e bordas/ícones funcionais `>= 3.0:1` tanto em tema claro quanto escuro. Status nunca depende apenas de cor.
- [ ] **Cobertura dos 9 Estados:** `Ideal`, `Empty` (com CTA), `Loading` (`skeleton` sem CLS), `Error` (com recuperação e preservação de input), `Partial` (sem `undefined`/`NaN`), `Overflow` (truncamento/virtualização), `Interactive`, `Permission` (*fail-closed*) e `Success` (`aria-live`).

### Gate C — Performance Percebida (Core Web Vitals) & Responsividade
- [ ] **Estabilidade de Layout (`CLS <= 0.1`):** imagens, vídeos, ícones e *skeletons* declaram dimensões explícitas (`width`/`height` ou `aspect-ratio`); botões em `loading` preservam largura fixa.
- [ ] **Prioridade de Carregamento (`LCP <= 2.5s`):** mídia principal acima da dobra usa `fetchpriority="high"` sem `loading="lazy"`; mídias abaixo da dobra usam `loading="lazy"`.
- [ ] **Responsividade (`INP <= 200ms` & `320px–1920px+`):** zero rolagem horizontal acidental em `320px`; `tabular-nums` aplicado em números/tabelas; `prefers-reduced-motion` respeitado; listas `> 100` itens paginadas ou virtualizadas.

### Gate D — Codificação Segura (STRIDE) & Arquitetura (SOLID)
- [ ] **Anti-XSS & Anti-Injection (Tampering / Elevation):** zero uso não sanitizado de `innerHTML`/`dangerouslySetInnerHTML`/`v-html`; links externos com `rel="noopener noreferrer"`; URLs dinâmicas e redirects validados contra `javascript:` e Open Redirect.
- [ ] **Zero Vazamento (Info Disclosure):** nenhum segredo no bundle cliente, nenhum token sensível ou PII em query strings ou `localStorage` desprotegido, nenhuma *stack trace* exposta na UI.
- [ ] **Resiliência (DoS & Repudiation):** `AbortController` + timeout em fetches reativos, `debounce` em buscas, bloqueio de duplo clique em submissões e confirmação explícita em ações destrutivas.
- [ ] **Higiene SOLID & Compilação:** componentes visuais desacoplados de chamadas HTTP diretas (SRP/DIP), props enxutas e tipadas sem `any` (ISP), wrappers preservando atributos nativos e `ref` (LSP), limpeza de listeners/timers garantida e zero placeholders `// TODO`.

---

## 2. Protocolo de Verificação em Runtime (Chrome DevTools MCP)

Sempre que a aplicação estiver em execução local (servidor dev ativo) e as skills/ferramentas de navegador do Antigravity estiverem disponíveis no ambiente:

1. **Árvore de Acessibilidade Real (`a11y-debugging`):** inspecione a página renderizada para confirmar nomes acessíveis computados, ausência de falhas de contraste no DOM vivo e ordem real de foco via teclado.
2. **Métricas de Renderização (`debug-optimize-lcp` / `inspect-in-devtools`):** verifique ausência de erros no Console, falhas de rede/CORS, gargalos de LCP e deslocamentos de layout (CLS) em viewport desktop (`1280px`) e mobile (`375px`).
