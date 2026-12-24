# Direção Criativa, Arquétipos Expressivos & Regras Anti-Slop

> Módulo carregado sob demanda para **Perfil Expressivo** (Landing Pages, Marketing, Portfólios, E-commerce Vitrine, Editorial) e na **Destilação Visual**.
> Base conceitual: `anthropics/skills@frontend-design` e `pbakaus/impeccable`.

---

## 1. Matriz de Direções Estéticas & Pares Tipográficos Curados

Antes de escrever CSS ou JSX em superfícies expressivas, escolha **uma** tese estética coerente com o domínio e registre-a em `DESIGN_SYSTEM.md`:

| Direção Estética | Domínios Ideais | Superfícies & Acento | Par Tipográfico Recomendado (Display + Corpo + Dados) |
| :--- | :--- | :--- | :--- |
| **Editorial Suíço** | SaaS B2B premium, mídia, pesquisa, arquitetura | Fundo off-white quente (`#FAF9F6`), divisores `1px` nítidos, acento único de alto contraste | `Instrument Serif` ou `Newsreader` + `Plus Jakarta Sans` + `JetBrains Mono` |
| **Técnico Industrial** | DevTools, IA/Infra, cibersegurança, hardware | Cinzas grafite profundos em camadas (`#0B0D10` / `#13171D`), bordas técnicas sutis, acento âmbar/ciano controlado | `Space Grotesk` + `Geist` (ou `IBM Plex Sans`) + `IBM Plex Mono` |
| **Minimalismo Quente** | Saúde, finanças pessoais, educação, bem-estar | Tons areia/pedra suaves, cantos orgânicos moderados (`12px–16px`), tipografia calma e respirável | `Fraunces` + `DM Sans` + `DM Mono` |
| **Vanguarda Tipográfica** | Design studios, eventos culturais, moda, lançamentos | Alto contraste preto/marfim, escala tipográfica extrema (`clamp(2.5rem, 6vw, 5.5rem)`), grids assimétricos | `Syne` ou `Clash Display` + `Manrope` + `Space Mono` |

---

## 2. Playbooks para Arquétipos Expressivos e Comerciais

### 2.1. E-commerce & Lojas Virtuais (PLP, PDP e Checkout)
- **PLP (Listagem de Produtos):** filtros em *sidebar* fixa (desktop) ou *drawer* modal (mobile); ordenação visível; cards limpos com proporção de imagem fixa (`aspect-ratio` reservado para `CLS = 0`), título legível, preço com `tabular-nums`, destaque claro de parcelamento/desconto e avaliação real.
- **PDP (Página de Produto):** galeria com zoom progressivo, seletor explícito de variantes (indicando estoque esgotado sem esconder a opção sem explicação), **1 único CTA primário** de compra acima da dobra com contraste `>= 4.5:1`, cálculo transparente de prazo/frete e provas sociais verificáveis.
- **Carrinho & Checkout de Fricção Zero:** resumo persistente do pedido, remoção do menu global de navegação para eliminar distrações, autopreenchimento de endereço por CEP com fallback manual editável e transparência total de taxas antes do passo de pagamento.

### 2.2. Blogs, Portais e Plataformas Editoriais
- **Ergonomia de Leitura:** largura máxima da coluna textual estritamente entre `60ch` e `75ch`, corpo base `16px`–`18px` e `line-height` entre `1.6` e `1.75`.
- **Escaneabilidade Long-Form:** sumário (*Table of Contents*) sincronizado com a posição de leitura em artigos longos, hierarquia clara de `H2`/`H3`, *callouts* semânticos, citações destacadas e estimativa de tempo de leitura.
- **Mídia & Código:** imagens abaixo da dobra com `loading="lazy"` e dimensões explícitas (`width`/`height`), `<figure>` com `<figcaption>` descritiva e blocos `<pre><code>` com botão acessível de cópia e feedback `"Copiado"`.

---

## 3. Ajuste Direcional (`Bolder` vs. `Quieter`) & Destilação Anti-Slop

### Calibração Direcional
- **Quando aplicar `Bolder` (Mais Impacto):** hero sections genéricas ou mornas. Aumente o contraste de escala entre `H1` e parágrafo (razão `>= 2.5x`), introduza composição assimétrica (ex.: `7/5` colunas em vez de tudo centralizado) e crie um momento visual memorável (demonstração interativa real do produto no hero).
- **Quando aplicar `Quieter` (Mais Refinamento):** telas poluídas ou cansativas. Reduza a paleta ativa para 1 cor de acento + neutros tonalizados, substitua caixas por espaço em branco (*whitespace* estrutural) e diminua pesos desnecessários de borda.

### Regras Determinísticas Anti-Slop (Proibições Visuais)
1. **Proibido Clichê "AI SaaS Roxo":** nunca gere gradientes roxo/índigo/magenta arbitrários sobre fundo escuro com brilho neon genérico quando a marca não exigir isso.
2. **Proibido Aninhamento Duplo de Cartões (`/distill`):** nunca coloque um card com borda e sombra dentro de outro card com borda e sombra; use divisores horizontais de `1px`, espaçamento ou variação sutil de `--bg-surface`.
3. **Proibido Grade Monótona de 3 Cards Iguais Repetida:** alterne ritmo de seções (destaque editorial largo -> prova quantitativa -> demonstração funcional -> comparativo objetivo).
4. **Proibido Badge com Emoji Acima de Todo Título:** use *eyebrows* tipográficos sóbrios (`12px`, `uppercase`, `letter-spacing: 0.08em`) apenas quando adicionarem contexto real de navegação.
