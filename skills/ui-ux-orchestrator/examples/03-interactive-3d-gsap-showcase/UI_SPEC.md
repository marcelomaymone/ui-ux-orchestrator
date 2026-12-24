---
artifact_type: ui-spec
phase: ux-ui
tier: greenfield-or-epic
lang: pt-BR
ste_mode: descriptive
vertical_catalog_id: devtools-ai
version: 3.0.0
---

# Especificação Técnica de Interface (`UI_SPEC.md`) — Vitrine 3D Procedural e GSAP

> Exemplo canônico 03 combinando Three.js procedural, GSAP (`useGSAP` e `ScrollTrigger`), coreografia em 3 camadas e handoff BMAD. Valide com `ste_linter.py --phase ux-ui --strict`.

## 1. Matriz dos 9 Estados Obrigatórios

| Estado | Gatilho | Comportamento Visível | Acessibilidade |
| :--- | :--- | :--- | :--- |
| **`Ideal`** | Cena WebGL inicializada com sucesso | Canvas 3D renderiza o artefato central com rotação suave e controles ativos. | `<canvas role="img" aria-label="...">` ativo. |
| **`Empty`** | Fallback de asset indisponível | Renderiza cartão estático com descrição técnica e botão de recarregar. | Foco preservado no botão principal. |
| **`Loading`** | Inicialização do contexto WebGL | Exibe `skeleton` com altura reservada (`360px`) evitando salto de layout (`CLS <= 0.1`). | `aria-busy="true"` no contêiner. |
| **`Error`** | Falha de criação do contexto WebGL | Exibe mensagem acionável e fallback SVG estático com botão tentar novamente. | `role="alert"` com contraste >= 4.5:1. |
| **`Partial`** | Movimento reduzido ativado pelo usuário | Congela a rotação da cena 3D na pose de repouso mantendo leitura total. | `prefers-reduced-motion: reduce` respeitado. |
| **`Overflow`** | Título com 120 caracteres ou viewport `320px` | Aplica quebra fluida com `text-wrap: balance` e zero rolagem horizontal. | Sem truncamento oculto em ações críticas. |
| **`Interactive`** | Scroll ou foco por teclado na vitrine | Coreografia em 3 camadas (`Hero`, `Secondary` e `Ambient`) com `ScrollTrigger`. | `:focus-visible` >= 2px em botões. |
| **`Permission`** | Ambiente com política CSP restritiva | Bloqueia ativos externos e renderiza exclusivamente geometria procedural local. | Fail-closed sem erros de console. |
| **`Success`** | Conclusão da inspeção interativa | Atualiza badge de status com confirmação discreta e CTA primário. | `aria-live="polite"` para leitor de tela. |

## 2. Contratos TypeScript SOLID e Fronteira STRIDE

| Contrato ou Interface | Tipo | Responsabilidade (SRP e ISP) | Valor Padrão |
| :--- | :--- | :--- | :--- |
| `ProceduralModelHandle` | `interface` | Expor `group`, `ariaLabel`, `tick` e `dispose` sem `any`. | Pose estática inicial. |
| `HeroShowcaseProps` | `interface` | Receber `title`, `subtitle` e `ctaLabel` imutáveis (`readonly`). | Texto em `pt-BR`. |
| `WebGLBudget` | `object` | Limitar `lights <= 4`, `radialSegments <= 64` e `pixelRatio <= 2`. | `pixelRatio = 1.5`. |

### Controles STRIDE

- **Spoofing e Tampering:** rejeitar URLs externas não autorizadas e renderizar apenas texto escapado pelo React.
- **Information Disclosure:** não persistir credenciais ou telemetria em `localStorage`.
- **Denial of Service:** pausar o loop de animação quando o componente sair da viewport e executar `.dispose()` ao desmontar.

## 3. Fluxos de Navegação, Orçamento de Motion e Performance

- **Fluxo Principal do Usuário:** abrir a vitrine, inspecionar o artefato 3D via scroll ou teclado e acionar o CTA primário.
- **Coreografia GSAP:** usar `useGSAP` com escopo local, `ScrollTrigger` registrado e `gsap.matchMedia()`.
- **Durações:** `Hero` em `450ms`, `Secondary` em `320ms` e `Ambient` com contra-movimento de `25%`.
- **Core Web Vitals:** `LCP <= 2500ms`, `CLS <= 0.1` e `INP <= 200ms`.
