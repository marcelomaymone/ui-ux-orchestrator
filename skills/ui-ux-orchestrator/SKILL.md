---
name: ui-ux-orchestrator
description: >-
  Orchestrates end-to-end UI design, UX architecture, ASD-STE100 pre-code planning
  and specification artifacts, W3C design tokens, tactile motion, STRIDE/SOLID secure
  frontend coding, and WCAG 2.2 quality gates using progressive disclosure. Use whenever
  planning, specifying, designing, scaffolding, coding, refactoring, polishing, or
  auditing user interfaces, design systems, landing pages, SaaS dashboards, or user flows.
---

# UI/UX Orchestrator

Coordena todo o ciclo de engenharia de interfaces unindo **especificações pré-código livres de ambiguidades e omissões (ASD-STE100)**, **memória única de Design System**, **direção estética por perfil de superfície**, **codificação direta segura (STRIDE + SOLID)**, **motion tátil** e **auditoria determinística WCAG 2.2 / Core Web Vitals**.

## Meta-Regras de Economia de Tokens e Zero-Omission

1. **Contrato Pré-Código (*Spec-First + STE*):** Para novas telas, fluxos, design systems ou refatorações estruturais, gere e valide os artefatos das Fases 1 e 2 com [`scripts/ste_linter.py`](./scripts/ste_linter.py) antes de escrever código. *(Exceção: para micro-ajustes pontuais `< 30` linhas em componente já existente, leia o `DESIGN_SYSTEM.md` local e salte para a Fase 3).*
2. **Clarificação em Lote Único (*Batch Clarification*):** Se restarem lacunas de negócio/UX (`ASK_USER`), liste **todas** em um único turno propondo *Smart Defaults* concretos de mercado.
3. **Revelação Progressiva (*Lazy Loading*):** Carregue apenas os módulos de `references/` exigidos pela fase atual. Ao rodar `ste_linter.py`, leia somente o sumário de `<= 10` linhas no `stdout` — nunca copie o relatório JSON completo para o chat.

---

## Pipeline Orquestrado em 5 Fases

### Fase 1: Planejamento, Triagem & Memória de Design (`UX_PLAN.md` + `DESIGN_SYSTEM.md`)

1. **Inspecione a Memória Existente (SSOT):** Procure `docs/DESIGN_SYSTEM.md`, `DESIGN_SYSTEM.md` ou `DESIGN.md` (além de `components.json` e tokens CSS/Tailwind). Nunca crie arquivos concorrentes como `MASTER.md` ou `.interface-design/system.md`.
2. **Classifique o Perfil de Superfície e Carregue o Playbook:**
   - **Perfil Expressivo** *(Landing Pages, Marketing, Portfólios, E-commerce Vitrine, Editorial)*: leia [creative-direction.md](./references/creative-direction.md).
   - **Perfil Produto Denso** *(SaaS, Dashboards, Data Grids, Formulários, LMS, Workspaces)*: leia [product-density-tokens.md](./references/product-density-tokens.md).
3. **Produza os Artefatos de Planejamento e Tokens:**
   - Leia [ste-artifact-governance.md](./references/ste-artifact-governance.md).
   - Gere `docs/ui-ux/UX_PLAN.md` a partir de [UX_PLAN.template.md](./resources/UX_PLAN.template.md) (JTBD, volume de dados, viewport, marcos, dependências, riscos e *Smart Defaults*).
   - Se o projeto não possuir SSOT visual, instancie `docs/DESIGN_SYSTEM.md` a partir de [DESIGN_SYSTEM.template.md](./resources/DESIGN_SYSTEM.template.md).
4. **Gate 1 (Verificação STE):** Valide cada artefato criado/editado executando:
   ```bash
   python3 <skill_dir>/scripts/ste_linter.py --file <artefato.md> --phase auto --lang auto --strict --report-path docs/ui-ux/reviews/ste-lint-report.json
   ```
   Corrija violações `AUTO_FIX` diretamente (máx. 3 ciclos) e escale `ASK_USER` em lote único.

### Fase 2: Especificação Determinística, 9 Estados & Ameaças (`UI_SPEC.md`)

1. Leia [ux-heuristics-and-copy.md](./references/ux-heuristics-and-copy.md) (Leis de Hick, Fitts, Miller, Jakob, Doherty e UX Writing).
2. Gere `docs/ui-ux/UI_SPEC.md` baseado em [UI_SPEC.template.md](./resources/UI_SPEC.template.md) contendo obrigatoriamente:
   - Jornada principal em passos monoverbais ativos e hierarquia com **1 único CTA primário** por contexto.
   - **Matriz Anti-Omissão dos 9 Estados:** `Ideal`, `Empty`, `Loading`, `Error`, `Partial`, `Overflow`, `Interactive`, `Permission` e `Success`.
   - Decomposição atômica e contratos de `Props` com **tipos concretos** e **valores padrão explícitos** para todo item opcional.
   - Contrato de acessibilidade (WCAG 2.2 AA), metas Core Web Vitals e **Matriz Pré-Código STRIDE**.
3. **Gate 2 (Verificação STE):** Execute `ste_linter.py --file docs/ui-ux/UI_SPEC.md --phase ux-ui --lang auto --strict` até obter `PASSED` (`exit 0`).

### Fase 3: Codificação Direta Segura (STRIDE + SOLID + Web Moderna)

1. Leia obrigatoriamente [secure-coding-stride-solid.md](./references/secure-coding-stride-solid.md).
2. Se a skill `modern-web-guidance` estiver disponível no ambiente, acione-a antes de codificar HTML/CSS/JS moderno (`<dialog>`, `popover`, Container Queries, View Transitions, Anchor Positioning). Em projetos com `shadcn/ui`, componha sobre os primitivos locais preservando semântica e foco nativos.
3. Implemente o código cumprindo integralmente `UI_SPEC.md` e `DESIGN_SYSTEM.md`:
   - **STRIDE & Defesa em Profundidade:** proíba `innerHTML`/XSS não sanitizado; valide schemas na fronteira de rede/URL/storage; exija `rel="noopener noreferrer"` e validação contra `javascript:`/Open Redirect; nunca exponha segredos no bundle nem tokens sensíveis/PII em `localStorage` ou URLs; aplique `AbortController`, timeout, `debounce`, virtualização (`> 100` itens), confirmação em ações destrutivas, bloqueio de duplo clique e RBAC visual *fail-closed*.
   - **SOLID & Programação Defensiva:** separe UI apresentacional pura, hooks de estado e adapters de API (SRP/DIP); estenda por composição e variantes tipadas (OCP); preserve atributos HTML nativos e `ref` (LSP); mantenha `Props` segregadas sem `any` (ISP); modele os 9 estados com *Discriminated Unions* e limpe listeners/timers na desmontagem.

### Fase 4: Motion Engineering & Destilação Anti-Slop

1. Leia [motion-and-microinteractions.md](./references/motion-and-microinteractions.md): anime exclusivamente `transform`, `opacity` ou `clip-path`, calibre duração pela frequência de uso e respeite `@media (prefers-reduced-motion: reduce)`.
2. Execute destilação visual removendo cartões duplamente aninhados, badges supérfluos, sombras pesadas e *magic numbers* fora dos tokens semânticos.

### Fase 5: Quality Gate Final (Código & Runtime)

1. Valide toda a entrega contra o checklist bloqueante de [quality-gates-a11y.md](./references/quality-gates-a11y.md) (semântica HTML5, teclado/`Escape`, `:focus-visible`, contraste WCAG 2.2 AA, 9 estados, `CLS <= 0.1`, responsividade `320px–1920px+`, STRIDE e SOLID).
2. Se houver aplicação rodando localmente e skills Chrome DevTools disponíveis (`a11y-debugging`, `debug-optimize-lcp`, `inspect-in-devtools`), inspecione a árvore de acessibilidade e métricas reais no navegador antes de encerrar.
