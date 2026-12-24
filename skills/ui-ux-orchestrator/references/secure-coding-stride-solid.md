# Codificação Direta Segura: STRIDE, SOLID e Programação Defensiva

> Módulo obrigatório no **Gate 5 (Codificação Direta)** e auditado pelo [`ui_code_gate.py`](../scripts/ui_code_gate.py) no **Gate 6**.
> Aplica-se a HTML5, CSS, TypeScript, React, Next.js, Vue, Svelte e Web Components.

---

## 1. Controles STRIDE Obrigatórios no Frontend

| Eixo STRIDE | Ameaça no Cliente | Controle de Engenharia e Regra `ui_code_gate.py` |
| :--- | :--- | :--- |
| **S — Spoofing** | Clickjacking, Tabnabbing, CSRF e `postMessage` aberto | Compatibilizar com CSP `frame-ancestors 'none'`; exigir `rel="noopener noreferrer"` em `target="_blank"` (`STRIDE_TABNABBING`); fixar `targetOrigin` exato (`STRIDE_WILDCARD_POSTMESSAGE`). |
| **T — Tampering** | XSS no DOM, Prototype Pollution e payloads adulterados | Proibir `innerHTML`, `dangerouslySetInnerHTML`, `v-html`, `{@html}` e `eval` sem `DOMPurify.sanitize` (`STRIDE_XSS_SINK`); validar entradas de API, URL e storage com schema (`Zod` ou validador tipado). |
| **R — Repudiation** | Ação destrutiva acidental ou submissão duplicada | Exigir confirmação em `<dialog>` modal para exclusões, travar botão durante requisição em voo e enviar `Idempotency-Key` em mutações críticas. |
| **I — Info Disclosure** | Segredos no bundle, tokens em storage e vazamento em URL | Proibir segredos em `NEXT_PUBLIC_*` ou `VITE_*` (`STRIDE_PUBLIC_SECRET`), proibir tokens ou PII em `localStorage` (`STRIDE_SENSITIVE_STORAGE`) e em query strings; ocultar *stack traces*. |
| **D — Denial of Service** | *Race conditions*, sobrecarga de DOM e ReDoS | Aplicar `debounce` (`300ms`), cancelar chamadas obsoletas via `AbortController` com timeout `<= 8000ms`, virtualizar listas `> 100` itens e isolar widgets em *Error Boundaries*. |
| **E — Elevation** | Protocolo `javascript:`, Open Redirect e bypass visual | Validar URLs dinâmicas bloqueando `javascript:` (`STRIDE_DANGEROUS_URL`), aceitar redirects apenas para caminhos internos `/` únicos e aplicar RBAC visual *fail-closed*. |

---

## 2. Arquitetura SOLID para Componentes de Interface

### S — Single Responsibility Principle (Responsabilidade Única)

Divida toda funcionalidade complexa em três camadas desacopladas:

1. **Componente Apresentacional Puro:** recebe estado tipado e callbacks; renderiza HTML5 semântico, tokens CSS, responsividade e atributos ARIA.
2. **Controlador ou Headless Hook:** coordena máquina dos 9 estados, validação `onBlur`, `debounce`, paginação e `AbortController`.
3. **Gateway ou Adapter de Dados:** executa transporte HTTP, valida schemas na fronteira de confiança e converte DTOs em modelos imutáveis (`Readonly`).

### O — Open/Closed Principle (Extensão por Composição)

- Estenda comportamento por composição (`children`, *slots* nomeados ou *Compound Components*) e mapas declarativos de variantes semânticas.
- Evite acumular múltiplas flags booleanas conflitantes no mesmo componente.

### L — Liskov Substitution Principle (Substituição Nativa Fiel)

- Todo wrapper de elemento nativo (`Button` sobre `<button>`, `Input` sobre `<input>`, `Modal` sobre `<dialog>`) estende os atributos HTML nativos, encaminha `ref` e preserva foco, `disabled` e submissão de formulário.

### I — Interface Segregation Principle (Contratos Enxutos sem `any`)

- Declare apenas as propriedades estritamente consumidas pelo componente (`{ displayName: string; avatarUrl?: string }`, nunca o registro inteiro do banco).
- Proíba `: any`, `as any` e `<any>` (`SOLID_ANY_TYPE`); utilize `unknown` na fronteira com estreitamento verificado.

### D — Dependency Inversion Principle (Inversão de Dependência)

- Nunca invoque `fetch` ou `axios` diretamente dentro de atributos JSX (`SOLID_INLINE_FETCH_JSX`).
- Injete serviços ou callbacks abstratos (`gateway`, `onSubmit`, `onRetry`), permitindo testar todos os 9 estados isoladamente sem rede real.

---

## 3. Programação Defensiva e Ciclo de Vida

1. **Uniões Discriminadas (*Discriminated Unions*):** substitua booleanos soltos (`isLoading`, `isError`) por soma tipada exaustiva (`status: 'loading' | 'empty' | 'error' | 'ready'`).
2. **Limpeza Determinística de Memória:** cancele na desmontagem todos os registros de `addEventListener`, `setTimeout`, `setInterval`, `ResizeObserver`, `IntersectionObserver` ou `URL.createObjectURL`.
3. **Higiene de Upload no Cliente:** valide extensão, MIME e `file.size` antes da leitura; nunca renderize `.svg` ou `.html` externo na mesma origem.
4. **Zero Código Inacabado:** proíba comentários `TODO`, `FIXME` ou handlers vazios na entrega (`CODE_OMISSION_TODO`).
