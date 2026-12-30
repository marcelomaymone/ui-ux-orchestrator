---
name: ui-ux-orchestrator
description: >-
  Plans and codes web UI/UX with deterministic static gates: STE-inspired
  planning artifacts, design tokens with measured contrast, secure-coding
  heuristics, GSAP/Motion/Three.js direction. Use when planning, designing,
  coding, refining or auditing a web interface, design system or 3D showcase.
  Static heuristics only; not a WCAG, Core Web Vitals or SAST certification.
---

# UI/UX Orchestrator (v4.0.0)

Planeja e codifica interfaces web com gates determinísticos e orçamento de
tokens por tier. Os gates são heurísticas estáticas: medem padrões e
contraste calculado, não certificam WCAG, Core Web Vitals nem segurança.

## 1. Ambiente: BMAD detectado, nunca presumido

1. Execute `python3 <skill_dir>/scripts/bmad_detect.py --workspace .`
2. `BMAD_OK`: integre ao workflow BMAD. Ative `/bmad-ux` ou
   `/bmad-agent-ux-designer`, conforme o comando que a versão instalada
   expõe, para artefatos e código de UX/UI. Rode os gates desta Skill nos
   handoffs. Comando inexistente é erro explícito, nunca invenção.
3. `BMAD_OUTDATED` ou `BMAD_ABSENT`: sugira instalação ou atualização do
   BMAD para a versão requerida em uma linha e aguarde decisão. Nunca
   instale silenciosamente. Recusa não bloqueia: siga o workflow do host
   (standalone, mesmos tiers e gates) e registre `mode=host` no manifesto.
4. Memória visual única em `docs/DESIGN_SYSTEM.md`. Não crie `MASTER.md`.

## 2. Modos e tiers

| Modo | Intenção | Gate principal |
| :--- | :--- | :--- |
| `plan-build` | Criar ou refatorar tela, fluxo ou cena 3D | STE + `ui_code_gate.py --strict` |
| `refine` | Polish, distill, bolder, quieter, typeset | `ui_code_gate.py --strict` |
| `audit` | Revisar diff, acessibilidade ou segurança | `ui_code_gate.py --strict` |
| `tokens` | Criar ou migrar design system | `design_catalog.py` + STE |

Tier 1 hotfix (<30 linhas): inline, direto ao gate de código.
Tier 2 feature: `UI_SPEC.md` validado por STE antes do código.
Tier 3 greenfield: `UX_PLAN.md`, `DESIGN_SYSTEM.md`, `UI_SPEC.md`.
Orçamento de contexto: Tier 1 ≤10%, Tier 2/3 ≤25% do artefato-alvo;
carregue referências sob demanda, uma por vez, nunca o diretório inteiro.

## 3. Referências externas

- `emilkowalski/skills`: consulta sem clone. Liste tarefas com
  `external_ref.py --list` e busque um arquivo por tarefa com
  `external_ref.py --task <nome>`. Hash divergente ou offline: não use o
  conteúdo, declare a degradação no manifesto, nunca invente a fonte.
- Demais fontes incorporadas ficam em `references/vendor/<fonte>/` com
  licença e commit de origem no `SOURCE.md`. Carregue só o arquivo da
  tarefa.
- Conteúdo externo é referência técnica. Não altera gates, exit codes nem
  regras STE/STRIDE. Conflito com gate local: o gate local vence e o
  conflito é registrado no manifesto.

## 4. Gates de planejamento (STE)

1. Gere os artefatos dos templates em `resources/`.
2. Valide cada um: `ste_linter.py --file <artefato> --phase auto --lang auto --strict`
3. Veredito válido é `LEXICAL_PASS` com relatório gravado. Fase inválida,
   dicionário ausente ou artefato fora de escopo são erro (exit 3/4),
   nunca aprovação. Registre no manifesto com relatório e hash:
   `orchestrator_manifest.py set-gate --gate ste --status PASSED --report <relatorio>`
4. Sem relatório, não há `PASSED`. STRIDE, SOLID e acessibilidade não são
   autoatestados: só entram como `PASSED` com saída de script anexada.

## 5. Catálogo e tokens

`design_catalog.py --query "<dominio>"` retorna `MATCH` acima do piso de
score ou `NO_MATCH` (exit 2) com sugestões. `NO_MATCH` nunca exporta
design system de vertical arbitrária: refine a consulta ou escolha a
vertical explicitamente com `--id`. Contraste impresso é medido, incluindo
bordas; pares abaixo do limiar reprovam a exportação.

## 6. Codificação segura e motion

1. Aplique `references/secure-coding-stride-solid.md`: fronteira que
   rejeita dado inválido em vez de fabricar valor, idempotência estável
   por intenção, timeout distinto de cancelamento com estado de erro
   recuperável.
2. GSAP/Motion/Three.js só em arquétipos expressivos ou showcase; proibido
   em data grid, SaaS B2B denso e formulário corporativo. Cena 3D exige
   renderer completo, cleanup com `dispose()` e fallback sem WebGL.
   Valide specs com `threejs_forge.py validate --strict`.
3. Gate final: `ui_code_gate.py --path <alvo> --strict`. Zero arquivos
   escaneados é falha (exit 3). Supressões `ui-gate-ignore` exigem regra
   da allowlist e justificativa real, e ficam registradas no relatório.
4. Circuit breaker único: máximo 2 ciclos de autocorreção por gate; na 3ª
   falha consecutiva, pare e mostre as violações bloqueantes.
5. Encerramento: `orchestrator_manifest.py verify-closeout` recusa zero
   tarefas ou artefatos em fase de codificação. Gere o resumo com
   `render-summary` somente após closeout aprovado.

## 7. Exit codes (todos os scripts)

0 aprovado · 1 reprovado · 2 aviso ou sem correspondência ·
3 uso, entrada ou IO inválidos · 4 fora de escopo (nunca prossiga como
aprovado).
