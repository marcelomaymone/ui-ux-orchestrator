---
artifact_type: ui-spec
phase: ux-ui
tier: standard-feature
lang: pt-BR
ste_mode: procedural
version: 2.0.0
feature: workspace-conciliacao-tesouraria
surface_profile: Produto Denso
archetype: DataGrid
primary_jtbd: Filtrar liquidacoes, auditar KPIs e estornar lotes com seguranca idempotente
target_viewport: Desktop-first (320px-1920px)
data_volume: Ate 5000 liquidacoes com janela virtualizada de 50 linhas visiveis
layout_shell: Header + Section KPIs + DataGrid Sticky + Bulk Bar + Dialog Destrutivo
smart_defaults:
  - debounce padrao 300ms na busca textual
  - windowSize padrao 50 linhas quando total exceder 100 registros
  - timeout HTTP padrao 8000ms com AbortController
---

# Especificação Híbrida — Conciliação de Tesouraria (`UI_SPEC.md`)

## 1. Arquitetura de Informação e Jornada do Usuário

- **Funcionalidade:** Workspace B2B de conciliação financeira com KPIs no topo e Data Grid acionável.
- **Arquétipo Estrutural:** `DataGrid` denso com apenas **1 botão CTA primário** (`"Exportar conciliação CSV"`).
- **Estrutura de Shell:** Landmarks `<header>`, `<main>`, `<section>`, `<table>` semântica e `<dialog>` destrutivo.

### Passos Monoverbais do Fluxo Principal

1. O operador acessa o workspace com parâmetros iniciais lidos da URL.
2. O hook valida permissões RBAC em modo *fail-closed* e carrega registros com `skeleton` estável (`CLS` = 0).
3. O operador filtra liquidações na busca com `debounce` de `300ms` ou ordena colunas (`aria-sort`).
4. O operador seleciona transações via checkbox exibindo a barra contextual de ações em lote.
5. O operador aciona `"Estornar lote"` e digita `"ESTORNAR"` dentro do modal `<dialog>`.
6. O gateway envia a mutação com `Idempotency-Key` e anuncia o resultado em `aria-live="polite"`.

## 2. Matriz Anti-Omissão dos 9 Estados Obrigatórios

| Estado | Gatilho Técnico | Resposta Determinística da Interface |
| :--- | :--- | :--- |
| **1. Ideal (Populado)** | União discriminada `status: 'ready'` com registros. | Exibir 3 Stat Cards `tabular-nums` e Data Grid ordenado. |
| **2. Empty (Vazio)** | Zero registros totais ou filtro sem correspondência. | Diferenciar vazio inicial de busca zero com botão `"Limpar busca"`. |
| **3. Loading (Carregando)** | Estado `status: 'loading'` durante busca inicial. | Exibir 5 linhas `skeleton` com altura fixa de `40px` (`CLS` = 0). |
| **4. Error (Erro)** | Estado `status: 'error'` após falha HTTP ou timeout. | Exibir alerta sanitizado com botão `"Tentar novamente"` preservando filtro. |
| **5. Partial (Parcial)** | Campo opcional `counterpartyName` nulo no payload. | Renderizar fallback explícito `"Contraparte não informada"`. |
| **6. Overflow (Excesso)** | Lista acima de `100` linhas ou descrição > `60` caracteres. | Fatiar janela virtualizada (`50` itens) e aplicar `truncate` com `title`. |
| **7. Interactive (Foco)** | Navegação por teclado, ordenação e checkbox `indeterminate`. | Exibir anel `focus-visible:outline-2` e feedback imediato em `< 100ms`. |
| **8. Permission (RBAC)** | Conjunto `permissions` nulo ou sem `'finance:reverse'`. | Ocultar ação destrutiva de estorno em modo *fail-closed*. |
| **9. Success (Sucesso)** | Estorno confirmado pela API. | Limpar seleção, atualizar lista e anunciar confirmação em `aria-live="polite"`. |

## 3. Decomposição Atômica e Contrato de Componentes (SOLID)

| Componente | Camada | Propriedade | Tipo | Obrigatório | Valor Padrão e Regra |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `TransactionsWorkspace` | Template | `gateway` | `TransactionsGateway` | Sim | Porta HTTP injetada por inversão de dependência (DIP). |
| `TransactionsWorkspace` | Template | `permissions` | `ReadonlySet<string> \| null` | Opcional | Valor padrão `null` tratado em modo *fail-closed*. |
| `TransactionsWorkspace` | Template | `windowSize` | `number` | Opcional | Valor padrão `50` aplicado acima de `100` registros. |
| `KpiStatCard` | Molécula | `formattedValue` | `string` | Sim | String monetária pré-formatada em `tabular-nums` (ISP). |
| `ReverseBatchDialog` | Organismo | `selectedCount` | `number` | Sim | Exige digitação exata de `"ESTORNAR"` para habilitar envio. |

## 4. Contrato de Acessibilidade (WCAG 2.2 AA) e Performance (CWV)

- **Tabelas e Formulários:** `<th>` com `scope="col"` e `aria-sort`, `<label htmlFor>` visível para busca e confirmação, e `<dialog>` fechável com `Escape`.
- **Metas Core Web Vitals:** `LCP` <= `2500ms`, `INP` <= `200ms` via `debounce` e fatiamento virtual, e `CLS` <= `0.1` (meta, medir em runtime).

## 5. Matriz Pré-Código de Segurança Frontend (STRIDE)

| Categoria STRIDE | Ameaça na Interface | Controle de Codificação Segura Obrigatório |
| :--- | :--- | :--- |
| **S — Spoofing** | Exportação ou link externo vulnerável a tabnabbing. | Garantir `rel="noopener noreferrer"` em qualquer documentação externa. |
| **T — Tampering** | Payload JSON corrompido ou com tipos inválidos (`NaN`). | Validar `unknown` via `parseTransactionsPayload` sem `any` nem `innerHTML`. |
| **R — Repudiation** | Estorno financeiro em lote disparado por engano ou duas vezes. | Exigir confirmação digitada `"ESTORNAR"` e cabeçalho `Idempotency-Key`. |
| **I — Info Disclosure** | Exposição de chave bancária ou token na query string. | Sincronizar na URL apenas termo de busca não sensível e coluna de ordenação. |
| **D — Denial of Service** | Rajada de chamadas na digitação ou travamento com 5.000 linhas. | Aplicar `debounce` (`300ms`), `AbortController` (`8000ms`) e janela virtual. |
| **E — Elevation** | Exibição indevida do botão de estorno antes do carregamento RBAC. | Iniciar permissões bloqueadas (*fail-closed*) enquanto `permissions === null`. |
