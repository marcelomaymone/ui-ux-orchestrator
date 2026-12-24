# Codificação Segura de Interfaces: STRIDE, SOLID e Programação Defensiva

> Módulo obrigatório na **Fase de Codificação Direta** e verificado no **Quality Gate Final**.
> Governa toda geração e refatoração de código frontend (React, Next.js, Vue, Svelte, Web Components, TypeScript, HTML/CSS).

---

## 1. Matriz STRIDE Aplicada à Engenharia de Frontend e UI/UX

Toda tela, formulário, componente interativo ou integração cliente-servidor deve implementar os controles abaixo como padrão inegociável:

### S — Spoofing (Falsificação de Identidade e UI Redressing)
- **Anti-Clickjacking:** garanta compatibilidade com `Content-Security-Policy: frame-ancestors 'none'` (ou `'self'` restrito); nunca embuta fluxos sensíveis (login, checkout, permissões) em frames externos desprotegidos.
- **Anti-Tabnabbing:** todo link externo com `target="_blank"` deve declarar `rel="noopener noreferrer"`.
- **Mensageria Cross-Window (`postMessage`):** ao usar `window.postMessage`, especifique sempre o `targetOrigin` exato (proibido `"*"`) e valide `event.origin` contra uma *allowlist* estrita no listener.
- **Proteção CSRF & Sessão:** mutações autenticadas via cookies exigem cookies `SameSite=Lax` ou `Strict`, `Secure`, `HttpOnly` e cabeçalho/token anti-CSRF sincronizado. Em telas de login/recuperação, exiba mensagens neutras que não revelem se um e-mail/CPF está cadastrado.

### T — Tampering (Adulteração de DOM, Estado e Payloads)
- **Zero `innerHTML` / XSS Sinks:** é estritamente proibido injetar strings dinâmicas em `innerHTML`, `outerHTML`, `document.write`, `dangerouslySetInnerHTML`, `v-html`, `{@html}`, `eval()` ou `new Function()`. Se HTML rico for requisito comprovado de negócio, sanitize previamente com `DOMPurify` (configuração restrita de tags/atributos) e priorize **Trusted Types**.
- **Validação de Schema na Fronteira (*Trust Boundary*):** trate **toda** entrada externa — resposta de API, parâmetros de URL (`searchParams`), `localStorage`, `postMessage` e inputs de formulário — como não confiável. Valide e tipifique na fronteira com schemas determinísticos (ex.: `Zod` / `Valibot` usando `.safeParse()`).
- **Prevenção de Prototype Pollution & DOM Clobbering:** nunca faça *deep merge* recursivo de objetos vindos de JSON/query string sem filtrar chaves `__proto__`, `constructor` e `prototype`; use `Map` ou `Object.create(null)` para dicionários dinâmicos indexados por input do usuário.
- **Subresource Integrity (SRI):** scripts e folhas de estilo carregados de CDNs externas exigem atributos `integrity="sha384-..."` e `crossorigin="anonymous"`.
- **Validação Client-Side ≠ Segurança:** toda regra de preço, desconto, permissão ou validação de formulário na UI existe para **ergonomia (UX)** e deve ser revalidada integralmente no backend.

### R — Repudiation (Irretratabilidade e Rastreabilidade de Ações Críticas)
- **Confirmação Consciente para Ações Destrutivas:** operações irreversíveis (excluir conta, revogar chave, remover lote) exigem diálogo `<dialog>` modal com foco explícito, verbo inequívoco (`"Excluir projeto X"`) ou confirmação digitada (*type-to-confirm*), nunca execução em clique simples sem *undo*.
- **Idempotência de Submissão:** desabilite ou trave logicamente o handler de envio durante requisições em voo (`isSubmitting` + chave `Idempotency-Key` em transações financeiras/críticas) impedindo mutações duplicadas por duplo clique ou `Enter` repetido.
- **Correlação Auditável sem PII:** propague cabeçalhos de correlação (`X-Request-ID` / `traceparent`) em operações críticas para vincular eventos de UI aos logs de auditoria do servidor.

### I — Information Disclosure (Vazamento de Dados Sensíveis)
- **Zero Segredos no Bundle:** nunca exponha chaves privadas de API, tokens de serviço ou segredos em variáveis públicas de build (`NEXT_PUBLIC_*`, `VITE_*`, `PUBLIC_*`, `REACT_APP_*`) nem em código-fonte cliente.
- **Armazenamento Seguro de Credenciais:** proibido persistir tokens de acesso de longa duração, `refresh_token` ou dados sensíveis (cartão, saúde, senhas) em `localStorage`, `sessionStorage` ou `IndexedDB` em texto claro. Prefira sessão via cookies `HttpOnly; Secure` ou tokens efêmeros apenas em memória.
- **Higiene de URL e Histórico:** nunca trafegue tokens, senhas, CPF, chaves de API ou PII em query strings (`?token=...`), pois URLs vazam em cabeçalhos `Referer`, histórico do navegador, logs de proxy e ferramentas de analytics.
- **Erros Sanitizados & Privacidade Visual:** `ErrorBoundary` e mensagens de falha ao usuário jamais exibem *stack traces*, queries SQL, caminhos internos de servidor ou payloads brutos. Em campos sensíveis, configure `type="password"` (com toggle acessível), `autocomplete` apropriado (`new-password`, `one-time-code`, `off` quando exigido) e limpe todo o cache em memória no *logout*.

### D — Denial of Service (Degradação, Race Conditions e Exaustão no Cliente)
- **Controle de Taxa de Eventos:** aplique `debounce` (`250ms`–`400ms`) em buscas reativas/autocompletes e `throttle`/`requestAnimationFrame` em listeners contínuos.
- **Cancelamento e Timeout Determinístico:** toda chamada assíncrona disparada por navegação, filtro ou efeito deve usar `AbortController` para abortar requisições obsoletas (eliminando *race conditions* onde resposta antiga sobrescreve estado novo) e definir timeout explícito (`<= 8000ms`).
- **Virtualização e Limites de Entrada:** listas e Data Grids com `> 100` registros visíveis devem paginar ou virtualizar (*windowing*). Defina `maxLength` em inputs de texto, valide tamanho máximo e MIME/extensão antes de upload de arquivos, e proíba regex com *backtracking* exponencial (prevenção de **ReDoS** na thread principal).
- **Isolamento de Falhas:** envolva widgets complexos (gráficos, editores ricos, mídias de terceiros) em *Error Boundaries* independentes para que uma falha localizada exiba fallback recuperável sem derrubar a página inteira.

### E — Elevation of Privilege (Elevação de Privilégio e Injeção de Navegação)
- **Bloqueio de Protocolos Perigosos em URLs Dinâmicas:** qualquer `href` ou `src` alimentado por dados externos deve ser validado via parser `new URL()` permitindo exclusivamente protocolos seguros (`https:`, `http:`, `mailto:`, `tel:`) ou caminhos relativos — bloqueando `javascript:`, `data:` executável e `vbscript:`.
- **Prevenção de Open Redirect:** parâmetros de redirecionamento pós-login (`?redirect=...` / `returnTo`) devem aceitar **apenas** caminhos relativos internos iniciados por `/` única (`path.startsWith('/') && !path.startsWith('//') && !path.startsWith('/\\')`).
- **RBAC Visual *Fail-Closed*:** enquanto as permissões do usuário estiverem carregando ou em estado de erro, **negue/oculte** controles administrativos por padrão (*fail-closed*). Nunca confie em rotas ocultas ou botões `disabled` como controle único de autorização.
- **Isolamento de Conteúdo Externo & CSP:** `<iframe>` de terceiros exige atributo `sandbox` mínimo (nunca combine `allow-scripts` + `allow-same-origin` em conteúdo não confiável). Escreva código 100% compatível com CSP estrita (zero inline event handlers `onclick="..."` ou estilos inline dinâmicos evitáveis).

---

## 2. Princípios SOLID na Arquitetura de Componentes de UI

### S — Single Responsibility Principle (Responsabilidade Única)
Separe estritamente três preocupações em módulos distintos:
1. **Camada Visual Pura (*Presentational Components*):** recebe dados prontos e callbacks via props; cuida apenas de semântica HTML, tokens visuais, responsividade e ARIA.
2. **Camada Comportamental (*Headless Hooks / State Machines*):** gerencia estado local, validação, paginação, teclado complexo, `AbortController` e transições entre os 9 estados.
3. **Camada de Dados e Domínio (*Adapters / Services*):** executa chamadas HTTP, valida schemas (Zod) e transforma DTOs da API em ViewModels limpos.

### O — Open/Closed Principle (Aberto para Extensão, Fechado para Modificação)
- Estenda componentes por **composição** (`children`, slots nomeados, padrão *Compound Components* como `<Card><Card.Header /><Card.Body /></Card>`) e **variantes declarativas tipadas** (ex.: `cva` / mapas de tokens semânticos).
- Evite acumular props booleanas conflitantes (`isCompactAdminCheckoutModalWithBanner`); crie variantes ortogonais ou componha subcomponentes especializados.

### L — Liskov Substitution Principle (Substituição de Liskov)
- Todo componente base que encapsula um elemento HTML nativo (`Button` -> `<button>`, `Input` -> `<input>`, `Dialog` -> `<dialog>`) **deve** estender os atributos nativos do elemento (`ComponentPropsWithRef<'button'>`), encaminhar `ref`, preservar `disabled`/`type`/`aria-*` e jamais quebrar o comportamento padrão de formulários, foco ou leitores de tela.

### I — Interface Segregation Principle (Segregação de Interface)
- Projete contratos de `Props` mínimos e focados. Um componente `UserBadge` deve exigir `{ displayName: string; avatarUrl?: string }`, **nunca** `{ user: CompleteBackendAccountRecord }`.
- Evite passar objetos gigantes que causam acoplamento estrutural com o backend e re-renderizações desnecessárias.

### D — Dependency Inversion Principle (Inversão de Dependência)
- Componentes de interface não devem instanciar clientes de infraestrutura diretamente (`axios.post(...)`, `fetch('/api/...')` hardcoded dentro do JSX, ou `localStorage.getItem` direto no corpo de renderização).
- Injeta-se a dependência via callbacks tipados (`onSubmit`, `onRetry`), hooks adaptadores ou `Context` de serviço, permitindo testar isoladamente todos os **9 Estados Obrigatórios** (Ideal, Empty, Loading, Error, Partial, Overflow, Interactive, Permission, Success) sem servidor real.

---

## 3. Programação Defensiva e Outros Métodos de Codificação Segura

1. **Modelagem de Estados com *Discriminated Unions* (Zero Estados Impossíveis):**
   Substitua flags booleanas soltas (`isLoading`, `isError`, `data`) por uniões discriminadas tipadas com checagem exaustiva (`never`):
   ```ts
   type AsyncViewState<T> =
     | { status: 'loading' }
     | { status: 'empty'; reason: string }
     | { status: 'error'; message: string; retryable: boolean }
     | { status: 'ready'; data: Readonly<T> };
   ```
2. **Tipagem Estrita (Zero `any` / Zero Non-Null Assertion `!` Cega):**
   Proíba `any`, `@ts-ignore` e *type casts* inseguros (`as SomeType` direto de `res.json()`). Use `unknown` na fronteira e estreitamento (*type narrowing*) validado.
3. **Higiene de Ciclo de Vida e Memória:**
   Todo efeito que registra `addEventListener`, `setInterval`, `setTimeout`, `ResizeObserver`, `IntersectionObserver`, `WebSocket` ou `URL.createObjectURL` deve registrar sua função determinística de limpeza (*cleanup*) na desmontagem.
4. **Segurança de Upload e Mídia no Cliente:**
   Ao implementar upload, restrinja `accept`, confira `file.size` contra teto explícito antes da leitura em memória e nunca renderize `.svg` ou `.html` enviado por usuário diretamente no mesmo domínio/origem da aplicação.
