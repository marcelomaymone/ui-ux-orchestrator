# Three.js Procedural 3D em 8 Estágios (`threejs_forge.py`)

> Módulo carregado quando a interface incluir cenas 3D, WebGL ou conversão de imagem de referência para `THREE.Group`.
> Destila o pipeline `img2threejs/img2threejs` em Python 3.10+ stdlib.

## 1. Pipeline Determinístico de 8 Estágios

| Estágio | Objetivo Técnico | Critério Verificado por `threejs_forge.py` |
| :---: | :--- | :--- |
| **1. `blockout`** | Silhueta principal, base e proporções globais. | Lista `parts` não vazia com primitivas suportadas. |
| **2. `structural`** | Hierarquia de `pivots` e ancoragens pai-filho. | Todo `parent_pivot` referencia `root` ou pivô declarado. |
| **3. `form`** | Dimensões refinadas e curvatura geométrica. | Argumentos de segmentos `<= 64` por primitiva. |
| **4. `material`** | Parâmetros PBR em `MeshStandardMaterial`. | `roughness` e `metalness` dentro de `[0.0, 1.0]`. |
| **5. `surface`** | Acentos cromáticos alinhados aos tokens. | Cores válidas no formato `#RRGGBB`. |
| **6. `lighting`** | Iluminação equilibrada (`key`, `rim` e `ambient`). | Máximo de `4` luzes ativas por cena. |
| **7. `interaction`** | Rotação ociosa controlada por pivô. | Pausa imediata sob `prefers-reduced-motion: reduce`. |
| **8. `optimization`** | Limpeza de VRAM e orçamento de partes. | Máximo de `120` partes e rotina `.dispose()` recursiva. |

---

## 2. Fluxo Operacional CLI (`scripts/threejs_forge.py`)

1. Inspecione a imagem de referência (opcional; padrão: nenhuma imagem) com `python3 <skill_dir>/scripts/threejs_forge.py probe --image <caminho>`.
2. Gere o manifesto inicial dos 8 estágios com `python3 <skill_dir>/scripts/threejs_forge.py init-spec --name <PascalName> --out <spec.json>`.
3. Alinhe as cores dos materiais PBR aos tokens semânticos de `DESIGN_SYSTEM.md`.
4. Valide o contrato com `python3 <skill_dir>/scripts/threejs_forge.py validate --spec <spec.json> --strict` até obter `exit 0`.
5. Compile a factory TypeScript com `python3 <skill_dir>/scripts/threejs_forge.py codegen --spec <spec.json> --out <createNameModel.ts>`.

---

## 3. Segurança STRIDE, Acessibilidade WCAG 2.2 e Core Web Vitals

- **Limpeza Obrigatória (`THREE_NO_DISPOSE`):** execute `.dispose()` em todas as geometrias, materiais, texturas e `WebGLRenderer` ao desmontar o componente.
- **Proteção do LCP:** carregue a cena WebGL fora do caminho crítico de renderização inicial (`LCP <= 2500ms`) com altura reservada (`CLS <= 0.1`).
- **Acessibilidade do `<canvas>`:** declare `role="img"` e `aria-label` descritivo em todo `<canvas>` 3D.
- **Acessibilidade Vestibular:** congele o loop `tick(delta, prefersReducedMotion)` quando `prefers-reduced-motion: reduce` estiver ativo (`MOTION_NO_REDUCED_GUARD_JS`).
- **Fronteira STRIDE:** proíba carregamento de scripts ou texturas de origens externas não aprovadas na política CSP.
