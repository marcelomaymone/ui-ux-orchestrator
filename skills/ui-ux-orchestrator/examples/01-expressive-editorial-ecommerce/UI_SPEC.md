---
artifact_type: ui-spec
phase: ux-ui
tier: greenfield-or-epic
lang: pt-BR
ste_mode: procedural
version: 2.0.0
feature: pdp-microlote-cafe-especial
surface_profile: Expressivo
archetype: Ecommerce
primary_jtbd: Escolher moagem, validar CEP e reservar microlote com transparencia de preco
target_viewport: Mobile-first (320px-1920px)
data_volume: 1 produto ativo com 4 variantes de moagem
layout_shell: Header + Main (Grid 7/5) + Dialog Modal + Footer
smart_defaults:
  - grind padrao graos e quantity padrao 1 unidade
  - timeout HTTP padrao 8000ms com AbortController
---

# Especificação de Interface — PDP Editorial (`UI_SPEC.md`)

## 1. Arquitetura de Informação e Jornada do Usuário

- **Funcionalidade:** Página de Produto (PDP) do microlote `"Catuaí Vermelho — Mantiqueira"`.
- **Arquétipo Estrutural:** `Ecommerce` expressivo contendo apenas **1 botão CTA primário** (`"Reservar microlote"`).
- **Estrutura de Shell:** Landmarks `<header>`, `<nav>`, `<main>`, `<section>`, `<dialog>` e `<footer>`.

### Passos Monoverbais do Fluxo Principal

1. O usuário abre a página do microlote com imagem dimensionada (`CLS` = 0).
2. O controlador valida o payload na fronteira e renderiza o estado inicial populado.
3. O usuário seleciona a variante de moagem e informa o CEP de entrega (`>= 44px`).
4. O controlador valida o CEP de 8 dígitos no evento `blur` preservando o valor digitado.
5. O usuário aciona o botão primário `"Reservar microlote"`.
6. O sistema trava cliques duplicados, abre o `<dialog>` de recibo e anuncia o sucesso em `aria-live="polite"`.

## 2. Matriz Anti-Omissão dos 9 Estados Obrigatórios

| Estado | Gatilho Técnico | Resposta Determinística da Interface |
| :--- | :--- | :--- |
| **1. Ideal (Populado)** | Payload validado com estoque disponível. | Exibir nota SCA `89.5`, preço em `BRL` tabular e seletor de variantes ativo. |
| **2. Empty (Vazio)** | Lote sazonal encerrado sem itens ativos. | Exibir aviso claro de safra esgotada e botão `"Avise-me da próxima torra"`. |
| **3. Loading (Carregando)** | Requisição em andamento acima de `150ms`. | Exibir blocos `skeleton` com altura reservada (`CLS` = 0) e `aria-busy="true"`. |
| **4. Error (Erro)** | Falha de rede ou CEP inválido. | Exibir mensagem clara com botão `"Tentar novamente"` preservando campos preenchidos. |
| **5. Partial (Parcial)** | Produtor ou altitude ausentes no payload. | Renderizar fallback explícito `"Informação de origem não registrada"`. |
| **6. Overflow (Excesso)** | Notas sensoriais extensas com mais de 180 caracteres. | Truncar com `line-clamp` de 3 linhas e preservar largura sem rolagem lateral. |
| **7. Interactive (Foco)** | Navegação `Tab`, `hover`, `:active` e `disabled`. | Exibir anel `:focus-visible` de `2px` e compressão `scale(0.98)` em `100ms`. |
| **8. Permission (RBAC)** | Lote exclusivo para assinantes do clube (`memberOnly`). | Desabilitar compra avulsa em modo *fail-closed* informando requisito de assinatura. |
| **9. Success (Sucesso)** | Reserva confirmada pelo gateway. | Abrir `<dialog>` modal com código auditável do pedido e foco no botão `"Fechar"`. |

## 3. Decomposição Atômica e Contrato de Componentes (SOLID)

| Componente | Camada | Propriedade | Tipo | Obrigatório | Valor Padrão e Regra |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `createProductController` | Controlador | `gateway` | `ProductGateway` | Sim | Serviço injetado por abstração (DIP) sem `fetch` acoplado ao DOM. |
| `createProductController` | Controlador | `defaultGrind` | `string` | Opcional | Valor padrão `"graos"` aplicado na inicialização. |
| `validateProductPayload` | Adapter | `rawPayload` | `Record<string, unknown>` | Sim | Valida tipos na fronteira STRIDE e aplica fallback determinístico sem `innerHTML`. |
| `OrderReceiptDialog` | Molécula | `orderCode` | `string` | Opcional | Valor padrão `"PENDENTE"` renderizado via `textContent`. |

## 4. Contrato de Acessibilidade (WCAG 2.2 AA) e Performance (CWV)

- **Semântica Nativa:** Botões `<button type="button">`, `<label for>` visível acima de `<select>` e `<input>`, e `<dialog>` nativo fechável com `Escape`.
- **Metas Core Web Vitals:** Imagem hero com `width="640"`, `height="480"`, `fetchpriority="high"`, `LCP` <= `2500ms` e `CLS` <= `0.1` (meta, medir em runtime).

## 5. Matriz Pré-Código de Segurança Frontend (STRIDE)

| Categoria STRIDE | Ameaça na Interface | Controle de Codificação Segura Obrigatório |
| :--- | :--- | :--- |
| **S — Spoofing** | Tabnabbing no link externo do laudo sensorial. | Declarar `target="_blank"` acompanhado de `rel="noopener noreferrer"`. |
| **T — Tampering** | XSS em título ou notas vindas da API. | Renderizar dados exclusivamente com `textContent` (zero `innerHTML`). |
| **R — Repudiation** | Duplo envio acidental da reserva. | Bloquear botão durante envio e gerar `Idempotency-Key` único por tentativa. |
| **I — Info Disclosure** | Persistência indevida de CEP ou token em storage. | Manter dados apenas em memória volátil sem gravar `localStorage`. |
| **D — Denial of Service** | Requisições concorrentes em cliques abaixo de `150ms`. | Cancelar operação anterior via `AbortController` e timeout de `8000ms`. |
| **E — Elevation** | Compra de lote restrito sem escopo de membro. | Avaliar flag `hasClubPermission` em modo *fail-closed* antes de habilitar envio. |
