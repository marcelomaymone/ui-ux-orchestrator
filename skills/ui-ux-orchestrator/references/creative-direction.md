# Direção Criativa, Verbos de Refino e Regras Anti-Slop

> Módulo carregado para **Perfil Expressivo** (Landing Pages, Marketing, E-commerce Vitrine, Editorial) e no modo `refine`.
> Sintetiza `anthropics/skills@frontend-design`, `pbakaus/impeccable` e `nextlevelbuilder/ui-ux-pro-max-skill`.

---

## 1. Teses Estéticas e Pares Tipográficos Curados

Selecione uma direção estética coerente com o domínio via `design_catalog.py` e registre a escolha em `DESIGN_SYSTEM.md`:

| Direção Estética | Domínios Alvo | Superfícies e Contraste | Par Tipográfico (Display + Corpo + Dados) |
| :--- | :--- | :--- | :--- |
| **Editorial Suíço** | SaaS premium, mídia, pesquisa, café especial | Fundo `#FAF9F6`, bordas `1px`, contraste WCAG 2.2 >= 4.5:1 | `Fraunces` ou `Newsreader` + `DM Sans` + `DM Mono` |
| **Técnico Industrial** | DevTools, agentes de IA, cloud, cibersegurança | Grafite em camadas (`#090A0D` e `#12141A`), acento ciano ou âmbar | `Space Grotesk` + `IBM Plex Sans` + `IBM Plex Mono` |
| **Clareza Calma** | Saúde, finanças pessoais, serviços públicos | Neutros suaves com alvos de toque `>= 44px` e leitura arejada | `Plus Jakarta Sans` + `Source Sans 3` + `DM Mono` |
| **Vanguarda Tipográfica** | Estúdios criativos, lançamentos, cultura e moda | Contraste alto com títulos `clamp(2.5rem, 6vw, 5.2rem)` e grid `7/5` | `Syne` + `Manrope` + `Space Mono` |

---

## 2. Matriz Operacional dos 5 Verbos Direcionais (Modo `refine`)

Quando o usuário solicitar refino estético de interface existente, aplique deterministicamente o verbo correspondente:

| Verbo Direcional | Problema Diagnosticado | Transformação Determinística na Interface |
| :--- | :--- | :--- |
| **`/polish`** | Desalinhamento óptico e acabamento irregular | Alinhar alturas de controles (`36px` ou `44px`), aplicar raios concêntricos e revisar `:focus-visible`. |
| **`/distill`** | Poluição visual, excesso de caixas e ruído | Remover cartões aninhados, sombras pesadas e badges redundantes; separar blocos por espaço `24px–32px`. |
| **`/bolder`** | Interface genérica, tímida ou sem ponto focal | Ampliar razão `H1` contra corpo para `>= 2.5x`, adotar grid assimétrico `7/5` e destacar prova real no topo. |
| **`/quieter`** | Fadiga visual por excesso de cores e efeitos | Restringir paleta a 1 cor de acento semântico sobre neutros e substituir gradientes por bordas de `1px`. |
| **`/typeset`** | Leitura cansativa, linhas longas ou órfãs | Limitar largura textual entre `60ch` e `75ch`, aplicar `text-wrap: balance` em títulos e `tabular-nums` em dados. |

---

## 3. Playbooks de Arquétipos Expressivos e Comerciais

### 3.1. E-commerce e Lojas Virtuais (PLP, PDP e Checkout)

- **Listagem (PLP):** exibir filtros em `aside` fixo no desktop ou `<dialog>` mobile, ordenação explícita, imagens com `aspect-ratio` fixo (`CLS` = 0) e preços com `tabular-nums`.
- **Produto (PDP):** oferecer galeria com zoom acessível, seletor claro de variantes indicando itens esgotados e **1 único botão CTA primário** acima da dobra (`>= 4.5:1`).
- **Checkout Focado:** manter resumo do pedido visível, remover menu global, preencher CEP com fallback manual e exibir taxas totais antes do pagamento.

### 3.2. Blogs, Documentação e Portais Editoriais

- **Ergonomia de Leitura:** fixar coluna principal entre `60ch` e `75ch`, fonte base de `16px` a `18px` e altura de linha entre `1.6` e `1.75`.
- **Escaneabilidade:** fornecer sumário lateral sincronizado com os títulos `H2` e `H3`, citações semânticas e estimativa numérica de leitura.
- **Mídia e Código:** aplicar `fetchpriority="high"` na imagem principal (`LCP` <= `2500ms`), `loading="lazy"` abaixo da dobra e botão `"Copiar código"` acessível em blocos `<pre><code>`.

---

## 4. Proibições Determinísticas Anti-Slop

1. **Zero Clichê Roxo Neon:** nunca gere gradientes roxos ou magenta arbitrários sem requisito explícito da identidade da marca.
2. **Zero Cartão Dentro de Cartão:** proíba contêineres com borda e sombra aninhados dentro de outro cartão com borda e sombra.
3. **Zero Repetição Monótona de 3 Colunas Iguais:** alterne ritmo espacial entre destaque largo, métrica quantitativa, demonstração interativa e comparativo técnico.
4. **Zero Badges com Emoji em Todo Título:** utilize rótulos tipográficos sóbrios (`12px`, `letter-spacing: 0.08em`) apenas quando orientarem a navegação.
