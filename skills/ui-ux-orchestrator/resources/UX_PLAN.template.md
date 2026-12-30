---
artifact_type: ux-plan
phase: planning
tier: greenfield-or-epic
lang: pt-BR
ste_mode: procedural
vertical_catalog_id: saas-b2b
upstream_prd: "docs/PRD.md"
upstream_brainstorming_ideas: "none"
bmad_handoff_targets:
  - bmad-agent-ux-designer
  - bmad-agent-architect
version: 4.0.0
---

# Plano de UX e Triagem de Ambiguidade (`UX_PLAN.md`)

> Artefato pré-código do Tier 3 (Greenfield ou Épico). Redija frases ativas com até 24 palavras e valide com `ste_linter.py --phase planning --strict`.

## 1. Escopo, Objetivo e Marcos de Entrega

| Item | Definição Objetiva | Métrica ou Critério |
| :--- | :--- | :--- |
| **Objetivo Principal (JTBD)** | Definir a tarefa primária que o usuário conclui no fluxo. | Taxa de conclusão >= 95% no fluxo principal. |
| **Perfil de Superfície** | Classificar entre `Expressivo`, `Produto Denso` ou `Híbrido`. | Arquétipo único registrado em `DESIGN_SYSTEM.md`. |
| **Viewport e Dispositivo** | Priorizar `Mobile-first` (`320px` a `768px`) ou `Desktop-first` (`1024px` a `1920px`). | Zero rolagem horizontal entre `320px` e `1920px`. |
| **Volume de Dados** | Estimar cardinalidade máxima de registros renderizados por tela. | Paginar ou virtualizar listas acima de 100 itens. |
| **Rastreabilidade BMAD** | Registrar `upstream_prd` e `upstream_brainstorming_ideas` quando aplicável. | Handoff validado para Sally e Winston. |
| **Marco 1 (Planejamento)** | Consolidar este plano e resolver lacunas em lote único. | Relatório `ste_linter.py` com 0 erros. |
| **Marco 2 (Especificação)** | Homologar `DESIGN_SYSTEM.md` Dual-Spec e `UI_SPEC.md` com `design_catalog.py`. | Cobertura dos 9 estados e matriz STRIDE. |
| **Marco 3 (Codificação)** | Implementar componentes segundo princípios SOLID, STRIDE e WCAG 2.2. | Gate `ui_code_gate.py --strict` com 0 erros. |

## 2. Triagem de Ambiguidade e Padrões Assumidos

Registre todas as premissas assumidas em lote único para evitar ciclos extras. Todo parâmetro opcional exige valor padrão explícito.

| Lacuna Detectada | Padrão Assumido (Fallback Explícito) | Status de Validação |
| :--- | :--- | :--- |
| Paginação da listagem (opcional) | Adotar paginação no servidor com padrão de 25 itens por página. | Valor padrão adotado; confirmar com o usuário no handoff. |
| Tema secundário (opcional) | Manter tema claro como padrão com tokens prontos para modo escuro. | Valor padrão adotado; confirmar com o usuário no handoff. |
| Timeout de requisição | Cancelar requisição com `AbortController` após limite de 8000 ms. | Valor padrão adotado; confirmar com o usuário no handoff. |

## 3. Dependências e Pré-Requisitos Técnicos

1. Verificar a existência de `DESIGN_SYSTEM.md` e `components.json` no repositório alvo.
2. Detectar o ambiente BMAD com `orchestrator_manifest.py detect-env` para definir o modo operacional.
3. Consultar vertical de domínio com `design_catalog.py` quando o projeto não possuir tokens.
4. Mapear contratos de entrada e saída das APIs consumidas pela interface.
5. Identificar políticas de autenticação, autorização RBAC e cabeçalhos CSP vigentes.

## 4. Riscos e Mitigações Pré-Código

| Risco Identificado | Impacto | Mitigação Determinística |
| :--- | :--- | :--- |
| Ausência de dados reais da API | Quebra de layout com textos longos ou traduções (`+35%`). | Testar estado de excesso com strings de 120 caracteres. |
| Latência de rede acima de 400 ms | Perda de percepção de fluidez pelo usuário. | Renderizar `skeleton` com dimensões fixas e `CLS` <= 0.1. |
| Entrada externa do usuário (fronteira STRIDE) | Execução de scripts maliciosos no DOM (XSS). | Aplicar codificação contextual e sanitização com `DOMPurify` (OWASP). |

## 5. Critérios de Saída (Definition of Done do Planejamento)

- Todos os marcos, dependências e riscos possuem métricas ou padrões técnicos explícitos.
- Nenhuma seção contém termos vagos, conectores ambíguos ou lacunas sem padrão definido.
- O verificador `ste_linter.py` retorna status `PASSED` com `errors=0` e `warnings=0`.
