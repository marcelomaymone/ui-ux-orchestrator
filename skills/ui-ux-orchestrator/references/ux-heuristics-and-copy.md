# Heurísticas Cognitivas de UX, Matriz de Estados & Microcopy

> Módulo carregado sob demanda na **Fase de Especificação de Fluxo UX & Microcopy**.
> Base conceitual: Heurísticas de Nielsen, Leis de UX (`uxuiprinciples/agent-skills`) e `jakubkrehel/skills@better-writing`.

---

## 1. Leis Cognitivas Traduzidas em Regras de Engenharia

| Princípio / Lei | Regra Determinística na Interface |
| :--- | :--- |
| **Lei de Hick** *(Complexidade de decisão)* | Exiba **no máximo 1 CTA primário** por visão ou contêiner lógico. Rebaixe ações secundárias para *outline/ghost* e agrupe ações raras em menu de mais opções. |
| **Lei de Fitts** *(Aquisição de alvo)* | Garanta área clicável mínima de `44x44px` em telas touch e `32x32px` em desktop denso. Elimine zonas mortas entre `<label>` e `<input>`. |
| **Lei de Miller** *(Memória de trabalho)* | Agrupe listas de navegação, campos de formulário e métricas em blocos visuais (*chunks*) de **5 a 7 itens** com subtítulos claros. |
| **Lei de Jakob** *(Modelos mentais prévios)* | Preserve convenções consolidadas (busca no topo, configurações à esquerda/perfil, `Escape` fecha sobreposições, logotipo retorna ao início). |
| **Limiar de Doherty** *(Fluxo `< 400ms`)* | Responda a cliques em `< 100ms` (estado ativo/tátil). Se uma operação exceder `150ms–400ms`, renderize `skeleton` dimensionalmente estável ou progresso explícito. |
| **Gestalt (Proximidade & Região Comum)** | O espaçamento **interno** de um grupo (`8px–12px`) deve ser visivelmente menor que o espaçamento **externo** entre grupos distintos (`24px–32px`), dispensando excesso de bordas. |

---

## 2. Matriz Anti-Omissão dos 9 Estados Obrigatórios

É proibido projetar ou codificar apenas o "caminho feliz" (*happy path*). Toda tela ou organismo assíncrono deve contemplar:

1. **Ideal (*Populated*):** dados reais variados (evite nomes perfeitos do mesmo tamanho em todos os mocks).
2. **Empty (*Vazio Inicial vs. Busca Sem Retorno*):** diferencie *"Você ainda não criou projetos"* (com CTA `"Criar primeiro projeto"`) de *"Nenhum resultado para 'xyz'"* (com CTA `"Limpar busca e filtros"`).
3. **Loading (*Carregamento*):** *skeletons* com a exata geometria do layout final (`CLS = 0`), nunca um *spinner* solto que faz a página inteira saltar ao terminar.
4. **Error (*Falha Recuperável*):** explique o problema sem jargão interno (sem códigos `ECONNREFUSED` ou stack traces), preserve 100% do que o usuário já digitou e forneça ação imediata (`"Tentar novamente"` ou foco no primeiro campo inválido).
5. **Partial (*Dados Incompletos*):** trate campos nulos/opcionais com *fallbacks* visuais elegantes (iniciais no avatar, `"Não informado"` em texto secundário ou traço `—` em tabelas — nunca `undefined`, `null` ou `NaN` na tela).
6. **Overflow (*Excesso de Conteúdo*):** proteja o layout contra palavras gigantes, traduções longas (`+35%` de largura vs. inglês) e listas massivas usando `min-width: 0` em filhos flex/grid, `text-overflow: ellipsis` (ou `line-clamp`) e paginação/virtualização.
7. **Interactive (*Microestados*):** defina explicitamente `default`, `hover`, `:focus-visible`, `active` e `disabled`.
8. **Permission (*Restrição RBAC/ABAC*):** oculte seções inteiras inacessíveis (*fail-closed*) ou, quando a descoberta de funcionalidade for intencional, desabilite a ação explicando claramente qual permissão é necessária.
9. **Success (*Confirmação*):** forneça confirmação proporcional ao risco — atualização imediata para micro-ações, *toast* acessível (`aria-live="polite"`) com opção `"Desfazer"` quando possível, ou tela de recibo para transações críticas.

---

## 3. Padrões de UX para Interfaces com IA, Streaming e Automação

Quando a interface exibir respostas geradas por modelos, agentes ou jobs em segundo plano:
- **Controle e Cancelabilidade:** exiba sempre botão `"Parar geração"` / `"Cancelar"` ativo durante streaming ou processamento longo (`AbortController`).
- **Estabilidade durante Streaming:** fixe a rolagem automática apenas se o usuário estiver no fim do contêiner; se o usuário rolar para cima para ler, pause o *auto-scroll* e mostre pílula `"Ir para o final"`.
- **Transparência e Revisão Humana:** diferencie visualmente sugestões geradas por IA de dados confirmados e exija confirmação humana explícita antes de ações com efeito colateral externo ou destrutivo.

---

## 4. Regras de UX Writing & Microcopy

- **Verbos Acionáveis nos Botões:** escreva exatamente o efeito da ação (`"Salvar alterações"`, `"Exportar CSV"`, `"Revogar acesso"`). **Nunca** use rótulos ambíguos como `"OK"`, `"Sim"` ou `"Enviar"` em diálogos de confirmação.
- **Diálogos Destrutivos Claros:** título `"Excluir workspace 'Financeiro'?"`, corpo explicando a consequência irreversível e botões `"Cancelar"` (secundário) + `"Excluir workspace"` (perigo/`--status-danger`).
- **Voz Ativa, Concisa e Sem Culpa:** prefira `"Informe um CPF com 11 dígitos"` em vez de `"Você digitou um CPF inválido!"`.
