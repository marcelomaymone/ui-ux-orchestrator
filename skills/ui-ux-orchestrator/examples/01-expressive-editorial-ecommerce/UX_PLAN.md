---
artifact_type: ux-plan
phase: planning
tier: greenfield-or-epic
lang: pt-BR
ste_mode: procedural
vertical_catalog_id: ecommerce-luxury
version: 2.0.0
---

# Plano de UX — Vitrine Editorial de Café Especial (`UX_PLAN.md`)

## 1. Escopo, Objetivo e Marcos de Entrega

| Item | Definição Objetiva | Métrica ou Critério |
| :--- | :--- | :--- |
| **Objetivo Principal (JTBD)** | Selecionar torra, calcular frete e confirmar reserva do lote especial. | Conclusão do pedido em <= 3 cliques com `INP` <= 200 ms. |
| **Perfil de Superfície** | `Expressivo` com direção `Editorial Suíço Quente`. | Contraste WCAG 2.2 AA >= 4.5:1 nos temas claro e escuro. |
| **Viewport e Dispositivo** | `Mobile-first` (`320px` até `1920px`) com grid assimétrico `7/5` em desktop. | Zero rolagem horizontal entre `320px` e `1920px`. |
| **Volume de Dados** | Até 12 lotes sazonais e 4 variantes de moagem por produto. | Renderização imediata sem virtualização (abaixo de 100 itens). |
| **Marco 1 (Planejamento)** | Validar `UX_PLAN.md` e `DESIGN_SYSTEM.md` no `ste_linter.py`. | Status `PASSED` com `errors=0` e `warnings=0`. |
| **Marco 2 (Especificação)** | Homologar `UI_SPEC.md` com os 9 estados e matriz STRIDE. | Status `PASSED` no `ste_linter.py --strict`. |
| **Marco 3 (Codificação)** | Implementar HTML5, `tokens.css` e `product-controller.js` sem dependências. | Status `PASSED` no `ui_code_gate.py --strict`. |

## 2. Triagem de Ambiguidade e Padrões Assumidos

| Lacuna Detectada | Padrão Assumido (Fallback Explícito) | Status de Validação |
| :--- | :--- | :--- |
| Moagem selecionada (opcional) | Iniciar com valor padrão `graos` ( Café em Grãos ). | Valor padrão adotado; confirmar com o usuário no handoff. |
| Quantidade inicial (opcional) | Iniciar com valor padrão `1` pacote de `250g` (máximo `10`). | Valor padrão adotado; confirmar com o usuário no handoff. |
| Timeout de reserva | Cancelar requisição com `AbortController` após limite de `8000ms`. | Valor padrão adotado; confirmar com o usuário no handoff. |

## 3. Dependências e Pré-Requisitos Técnicos

1. Exportar tokens semânticos da vertical `ecommerce-luxury` com `design_catalog.py`.
2. Garantir suporte nativo aos elementos HTML5 `<dialog>`, `<main>` e `<output>`.
3. Validar payloads JSON do catálogo na fronteira do controlador JavaScript.

## 4. Riscos e Mitigações Pré-Código

| Risco Identificado | Impacto | Mitigação Determinística |
| :--- | :--- | :--- |
| Notas sensoriais longas ou traduzidas | Estouro horizontal do cartão de produto. | Aplicar `min-width: 0` e truncamento com `line-clamp` acima de 120 caracteres. |
| Duplo clique no botão de reserva | Cobrança ou reserva duplicada do microlote. | Travar handler com flag `isSubmitting` e enviar cabeçalho `Idempotency-Key`. |
| Manipulação de preço no DOM (STRIDE) | Tentativa de compra com valor adulterado no cliente. | Enviar apenas `skuId` e `quantity` para recálculo integral no servidor. |

## 5. Critérios de Saída (Definition of Done do Planejamento)

- Todos os marcos, dependências e riscos declaram métricas quantificáveis e normas técnicas.
- O verificador `ste_linter.py --phase planning --strict` retorna `PASSED` com `0` erros.
