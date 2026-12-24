# Heurísticas de UX, Matriz dos 9 Estados, IA e Microcopy

> Módulo carregado no **Gate 4 (`UI_SPEC.md`)** para modelar fluxos, estados, internacionalização e microcopy.
> Sintetiza as 10 Heurísticas de Nielsen, `uxuiprinciples/agent-skills` e `jakubkrehel/skills` (`better-writing`, `better-typography`).

---

## 1. As 10 Heurísticas de Nielsen e Leis Cognitivas na Prática

| Fundamento Cognitivo | Regra Determinística de Engenharia |
| :--- | :--- |
| **Status e Limiar de Doherty (`< 400ms`)** | Fornecer resposta tátil em `< 100ms` e renderizar `skeleton` estável (`CLS` = 0) se a espera passar de `150ms`. |
| **Lei de Hick e Efeito Von Restorff** | Exibir **no máximo 1 CTA primário** de alto contraste por contexto; rebaixar ações secundárias para contorno ou menu. |
| **Lei de Fitts (Alvos de Toque)** | Garantir área interativa mínima de `44x44px` em dispositivos touch e `32x32px` em desktops densos (`>= 24x24px` WCAG 2.2 AA). |
| **Lei de Miller (Memória de Trabalho)** | Agrupar menus, filtros, KPIs e campos em blocos de **5 a 7 itens** com subtítulos descritivos. |
| **Lei de Jakob e Consistência** | Preservar convenções web: busca no topo, `Escape` fecha sobreposições, URL reflete estado navegável. |
| **Gestalt (Proximidade Espacial)** | Manter espaçamento interno do grupo (`8px` a `12px`) menor que o espaçamento externo entre seções (`24px` a `32px`). |
| **Prevenção e Recuperação de Erros** | Preservar 100% dos dados digitados em falhas, prevenir duplo clique e exigir confirmação consciente em exclusões. |
| **Reconhecimento Acima de Memorização** | Manter rótulos `<label>` visíveis, exibir filtros ativos com contagem e oferecer valores padrão seguros. |

### Taxonomia de *UX Smells* Bloqueados

- **Beco sem Saída (*Dead-End State*):** tela vazia ou mensagem de erro sem botão de ação imediata para criar item, tentar novamente ou limpar filtro.
- **Amnésia de Formulário:** limpar campos preenchidos pelo usuário após erro de validação ou falha HTTP 500.
- **Falso Affordance:** texto sublinhado ou cartão com efeito `hover` de elevação que não executa nenhuma navegação ou ação.

---

## 2. Matriz Anti-Omissão dos 9 Estados Obrigatórios

Projete e codifique obrigatoriamente os 9 estados abaixo em toda tela ou componente assíncrono:

1. **Ideal (Populado):** dados realistas com comprimentos variados (proibido usar mocks artificiais de tamanho idêntico).
2. **Empty (Vazio Inicial vs. Busca Zero):** diferencie ausência inicial de cadastro (CTA `"Criar primeiro item"`) de filtro sem resultado (CTA `"Limpar filtros"`).
3. **Loading (Carregamento):** `skeleton` com a mesma geometria do conteúdo final (`CLS` <= `0.1`), evitando spinners soltos que deslocam a página.
4. **Error (Falha Recuperável):** mensagem humana sem código interno nem *stack trace*, preservando inputs e oferecendo botão `"Tentar novamente"` ou foco no erro.
5. **Partial (Dados Parciais):** fallback visual explícito para campos nulos (avatar com iniciais ou traço `—`; nunca `undefined`, `null` ou `NaN`).
6. **Overflow (Excesso e Escala):** `min-width: 0` em filhos flex ou grid, truncamento `ellipsis` com tooltip acessível e virtualização acima de `100` linhas.
7. **Interactive (Microestados):** estados distintos para `default`, `hover`, `:focus-visible` (`>= 2px`, contraste `>= 3.0:1`), `active` e `disabled`.
8. **Permission (Restrição RBAC):** ocultação *fail-closed* durante carregamento de sessão ou botão desabilitado informando a permissão exigida.
9. **Success (Confirmação):** retorno proporcional ao impacto usando atualização imediata, notificação `aria-live="polite"` com opção `"Desfazer"` ou comprovante persistente.

---

## 3. Padrões de UX para IA, Streaming e Automação

- Exiba botão `"Parar geração"` vinculado a `AbortController` durante respostas em streaming ou tarefas acima de `1000ms`.
- Mantenha rolagem automática somente quando o usuário estiver no fim da lista; se o usuário subir a página, pause e mostre botão `"Ir para o final"`.
- Diferencie sugestões geradas por IA de registros confirmados e exija aprovação humana explícita antes de mutações externas.

---

## 4. UX Writing e Internacionalização (`+35%` de Expansão)

- **Verbos Específicos nos Botões:** escreva o efeito exato (`"Salvar alterações"`, `"Exportar CSV"`, `"Revogar chave"`); nunca use `"OK"` ou `"Sim"` em confirmações.
- **Tom Direto sem Culpa:** redija `"Informe um CEP com 8 dígitos"` em vez de `"Você errou o CEP"`.
- **Resiliência Multi-Idioma (i18n):** suporte `+35%` de expansão horizontal em textos, formate valores com `Intl` e use propriedades CSS lógicas (`padding-inline`, `margin-block`).
