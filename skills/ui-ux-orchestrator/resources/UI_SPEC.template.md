---
artifact_type: ui-spec
phase: ux-ui
lang: pt-BR
ste_mode: procedural
version: 1.0.0
---

# Especificação Compacta de Interface (`UI_SPEC.md`)

> Contrato determinístico pré-código. Elimina omissões de estados, define tipos concretos e mapeia mitigações STRIDE antes da implementação SOLID.

## 1. Arquitetura de Informação e Jornada do Usuário

- **Funcionalidade:** Nome objetivo da tela ou fluxo especificado.
- **Arquétipo Estrutural:** Selecionar arquétipo de `DESIGN_SYSTEM.md` com apenas 1 botão CTA primário por visão.
- **Estrutura de Shell:** Definir contêiner semântico (`<header>`, `<nav>`, `<main>`, `<aside>`, `<footer>`).

### Passos Monoverbais do Fluxo Principal

1. O usuário acessa a rota principal da funcionalidade.
2. O sistema valida a sessão ativa e carrega os dados iniciais com `skeleton` estável (`CLS` <= 0.1).
3. O usuário preenche ou filtra os controles utilizando mouse, toque (`>= 44px`) ou teclado (`Tab`).
4. O componente valida entradas no evento `onBlur` e preserva dados digitados em caso de falha.
5. O usuário aciona o botão primário de confirmação.
6. O sistema bloqueia submissão duplicada, processa a resposta e anuncia o resultado via `aria-live="polite"`.

## 2. Matriz Anti-Omissão dos 9 Estados Obrigatórios

| Estado | Gatilho Técnico | Resposta Determinística da Interface |
| :--- | :--- | :--- |
| **1. Ideal (Populado)** | Resposta HTTP 200 com registros válidos. | Renderizar hierarquia completa respeitando tokens de `DESIGN_SYSTEM.md`. |
| **2. Empty (Vazio)** | Lista com 0 itens ou filtro sem retorno. | Exibir ícone, causa objetiva e botão CTA para criar item ou limpar filtro. |
| **3. Loading (Carregando)** | Latência de rede acima de `150ms`. | Exibir `skeleton` com dimensões idênticas ao conteúdo final (`CLS` = 0). |
| **4. Error (Erro)** | Falha de rede, timeout de `8000ms` ou erro de validação. | Exibir mensagem acionável junto ao campo ou banner com botão de nova tentativa. |
| **5. Partial (Parcial)** | Campos opcionais ausentes no payload. | Renderizar fallback visual explícito, como avatar com iniciais ou traço `—`. |
| **6. Overflow (Excesso)** | Texto acima de 80 caracteres ou lista > 100 linhas. | Aplicar `text-overflow: ellipsis` com tooltip acessível e virtualizar linhas. |
| **7. Interactive (Foco)** | Eventos `hover`, `:focus-visible`, `active` e `disabled`. | Exibir anel de foco >= `2px` com contraste WCAG >= 3.0:1. |
| **8. Permission (RBAC)** | Escopo de usuário sem permissão para a ação. | Ocultar controle restrito ou desabilitar botão com explicação textual clara. |
| **9. Success (Sucesso)** | Operação confirmada pela API. | Atualizar estado da interface e exibir notificação não intrusiva por `4000ms`. |

## 3. Decomposição Atômica e Contrato de Componentes (SOLID)

Projete interfaces segregadas (ISP) e inversão de dependência (DIP). Todo parâmetro opcional declara valor padrão explícito.

| Componente | Camada | Propriedade | Tipo | Obrigatório | Valor Padrão e Regra |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `FeatureView` | Template | `initialFilter` | `string` | Opcional | Valor padrão `""` sincronizado com query string da URL. |
| `DataSection` | Organismo | `items` | `Array<ItemDTO>` | Sim | Lista validada na fronteira de dados sem mutação direta. |
| `DataSection` | Organismo | `pageSize` | `number` | Opcional | Valor padrão `25` com limite máximo de `100` registros. |
| `ActionForm` | Molécula | `onSubmit` | `(data: FormInput) => Promise<void>` | Sim | Callback injetado por abstração (DIP) com bloqueio de duplo clique. |
| `PrimaryButton` | Átomo | `isLoading` | `boolean` | Opcional | Valor padrão `false`; preserva largura fixa durante submissão. |

## 4. Contrato de Acessibilidade (WCAG 2.2 AA) e Performance (CWV)

- **Semântica Nativa:** Utilizar `<button type="button">` para ações, `<a href>` para rotas e `<dialog>` para modais com captura de foco e tecla `Escape`.
- **Formulários Acessíveis:** Associar cada `<input>`, `<select>` e `<textarea>` a um `<label>` visível e vincular mensagens de erro via `aria-describedby`.
- **Metas Core Web Vitals:** Manter `LCP` <= `2500ms`, `INP` <= `200ms` e `CLS` <= `0.1` em todas as transições.

## 5. Matriz Pré-Código de Segurança Frontend (STRIDE)

| Categoria STRIDE | Ameaça na Interface | Controle de Codificação Segura Obrigatório |
| :--- | :--- | :--- |
| **S — Spoofing** | Clickjacking ou abertura insegura de links externos. | Exigir `frame-ancestors 'none'` via CSP e `rel="noopener noreferrer"` em links externos. |
| **T — Tampering** | Injeção de HTML ou script (XSS) em dados dinâmicos. | Proibir `innerHTML` cru; aplicar codificação nativa ou sanitização estrita com `DOMPurify`. |
| **R — Repudiation** | Execução acidental ou duplicada de ação destrutiva. | Exigir modal de confirmação explícita e chave de idempotência na submissão. |
| **I — Info Disclosure** | Vazamento de tokens, PII ou stack traces na tela. | Nunca gravar segredos em `localStorage` ou URLs; exibir mensagens de erro sanitizadas. |
| **D — Denial of Service** | Sobrecarga de renderização ou tempestade de requisições. | Aplicar `debounce` de `300ms`, `AbortController` e virtualização acima de 100 itens. |
| **E — Elevation** | Manipulação de rotas ou controles administrativos no cliente. | Validar destinos contra Open Redirect e tratar RBAC visual apenas como camada complementar. |
