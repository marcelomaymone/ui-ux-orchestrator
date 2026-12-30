/**
 * Controlador desacoplado (SOLID SRP + DIP) e validação de fronteira (STRIDE).
 * Zero injeção de HTML: toda mutação do DOM usa textContent e atributos tipados.
 *
 * Fronteira: dado inválido é REJEITADO com erro explícito (nunca fabricado:
 * sem preço inventado, sem estoque presumido, sem SKU de reserva).
 * Timeout é distinguido de cancelamento por nova interação: timeout vira
 * estado Error recuperável com retry; cancelamento apenas cede a vez.
 * Idempotência: a chave deriva deterministicamente do payload da intenção
 * (mesma intenção = mesma chave em qualquer tentativa; payload diferente =
 * chave diferente). O servidor deve escopar a chave por usuário e janela
 * de expiração, para uma recompra idêntica posterior não ser deduplicada.
 */

const CEP_PATTERN = /^\d{5}-?\d{3}$/;
const REQUEST_TIMEOUT_MS = 8000;

/**
 * Valida payload desconhecido na fronteira de confiança.
 * Campos monetários/de identidade inválidos lançam TypeError com a lista de
 * problemas; apenas textos descritivos opcionais ausentes viram aviso
 * explícito de "não informado" (ausência declarada, não dado inventado).
 * @param {unknown} raw
 */
export function validateProductPayload(raw) {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    throw new TypeError("Payload de produto inválido: objeto esperado.");
  }
  const obj = raw;
  const problems = [];

  const skuId = typeof obj.skuId === "string" && obj.skuId.trim() ? obj.skuId.trim() : null;
  if (!skuId) problems.push("skuId ausente ou vazio");
  const title = typeof obj.title === "string" && obj.title.trim() ? obj.title.trim() : null;
  if (!title) problems.push("title ausente ou vazio");
  const priceCents =
    typeof obj.priceCents === "number" && Number.isInteger(obj.priceCents) && obj.priceCents > 0
      ? obj.priceCents
      : null;
  if (priceCents === null) problems.push("priceCents deve ser inteiro positivo em centavos");
  if (typeof obj.inStock !== "boolean") problems.push("inStock deve ser booleano explícito");
  if (obj.memberOnly !== undefined && typeof obj.memberOnly !== "boolean") {
    problems.push("memberOnly deve ser booleano quando presente");
  }
  let scaScore = null;
  if (obj.scaScore !== undefined) {
    const parsed = typeof obj.scaScore === "number" ? obj.scaScore : Number(obj.scaScore);
    if (Number.isFinite(parsed) && parsed >= 0 && parsed <= 100) {
      scaScore = parsed.toFixed(1);
    } else {
      problems.push("scaScore fora do intervalo 0-100");
    }
  }
  if (problems.length > 0) {
    throw new TypeError(`Payload de produto rejeitado na fronteira: ${problems.join("; ")}.`);
  }

  const notes =
    typeof obj.notes === "string" && obj.notes.trim()
      ? obj.notes.trim()
      : "Notas sensoriais não informadas pelo produtor.";
  const producer =
    typeof obj.producer === "string" && obj.producer.trim()
      ? obj.producer.trim()
      : "Informação de origem não registrada";

  return Object.freeze({
    skuId,
    title,
    notes,
    producer,
    priceCents,
    scaScore,
    memberOnly: obj.memberOnly === true,
    inStock: obj.inStock,
  });
}

export function formatCurrencyBRL(cents) {
  return new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
  }).format(cents / 100);
}

/**
 * Frete determinístico (função pura, sem rede) a partir do CEP de destino.
 * Tabela por primeiro dígito do CEP (região postal), valores em centavos e
 * prazo em dias úteis; frete grátis em subtotal >= R$ 150,00. Em produção a
 * mesma tabela deve ser recalculada e conferida no servidor: o cliente só
 * exibe a cotação, nunca é a autoridade do valor cobrado.
 * @param {string} cep CEP com ou sem hífen (8 dígitos)
 * @param {number} subtotalCents inteiro positivo
 * @returns {{cep: string, shippingCents: number, etaBusinessDays: number, freeShipping: boolean}}
 */
const SHIPPING_TABLE = Object.freeze({
  0: { cents: 1490, days: 2 },
  1: { cents: 1490, days: 2 },
  2: { cents: 1790, days: 3 },
  3: { cents: 1990, days: 3 },
  4: { cents: 2490, days: 5 },
  5: { cents: 2790, days: 6 },
  6: { cents: 3290, days: 8 },
  7: { cents: 2290, days: 4 },
  8: { cents: 1890, days: 3 },
  9: { cents: 2190, days: 4 },
});
const FREE_SHIPPING_THRESHOLD_CENTS = 15000;

export function computeShippingQuote(cep, subtotalCents) {
  const digits = typeof cep === "string" ? cep.replace(/\D/g, "") : "";
  if (!/^\d{8}$/.test(digits)) {
    throw new TypeError("CEP inválido para cálculo de frete: 8 dígitos esperados.");
  }
  if (!Number.isInteger(subtotalCents) || subtotalCents <= 0) {
    throw new TypeError("Subtotal inválido para cálculo de frete.");
  }
  const zone = SHIPPING_TABLE[digits[0]];
  const freeShipping = subtotalCents >= FREE_SHIPPING_THRESHOLD_CENTS;
  return Object.freeze({
    cep: `${digits.slice(0, 5)}-${digits.slice(5)}`,
    shippingCents: freeShipping ? 0 : zone.cents,
    etaBusinessDays: zone.days,
    freeShipping,
  });
}

/**
 * Chave de idempotência estável por intenção: FNV-1a 32 bits sobre o JSON
 * canônico (chaves ordenadas) do payload. Sem relógio e sem aleatório:
 * retry da mesma intenção reutiliza a chave e o servidor deduplica.
 * @param {Record<string, unknown>} payload
 */
export function deriveIdempotencyKey(payload) {
  const canonical = JSON.stringify(payload, Object.keys(payload).sort());
  let hash = 0x811c9dc5;
  for (let i = 0; i < canonical.length; i += 1) {
    hash ^= canonical.charCodeAt(i);
    hash = Math.imul(hash, 0x01000193) >>> 0;
  }
  return `res-${hash.toString(16).padStart(8, "0")}`;
}

function waitWithSignal(ms, signal) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(resolve, ms);
    signal.addEventListener(
      "abort",
      () => {
        clearTimeout(timer);
        reject(signal.reason instanceof Error ? signal.reason : new DOMException("Cancelado.", "AbortError"));
      },
      { once: true },
    );
  });
}

/**
 * Gateway simulado determinístico para inspeção dos 9 estados sem servidor.
 * O cenário "error" falha só na primeira tentativa, para o retry demonstrar
 * a recuperação; "submitReservation" recalcula o frete e rejeita divergência.
 */
export function createDemoProductGateway() {
  let errorAlreadyShown = false;
  const base = {
    skuId: "LOT-MANT-895",
    title: "Catuaí Vermelho — Mantiqueira",
    producer: "Sítio Córrego Fundo — Cristina, MG (1.340m)",
    notes: "Caramelo queimado, frutas amarelas maduras e acidez cítrica equilibrada.",
    priceCents: 7400,
    scaScore: "89.5",
    memberOnly: false,
    inStock: true,
  };
  return {
    async fetchScenario(stateName, signal) {
      await waitWithSignal(stateName === "loading" ? 600 : 40, signal);
      if (stateName === "error" && !errorAlreadyShown) {
        errorAlreadyShown = true;
        throw new Error("Não foi possível consultar a disponibilidade da torra no momento.");
      }
      if (stateName === "empty") {
        return validateProductPayload({ ...base, inStock: false, title: "Safra de Inverno Encerrada" });
      }
      if (stateName === "partial") {
        return validateProductPayload({ ...base, producer: "", notes: "", scaScore: undefined });
      }
      if (stateName === "overflow") {
        return validateProductPayload({
          ...base,
          title: "Catuaí Vermelho Fermentação Anaeróbica 96 Horas — Sítio Alto da Serra da Mantiqueira",
          producer: "Cooperativa de Cafeicultores Familiares de Cristina e Carmo de Minas",
          notes:
            "Acidez málica vibrante lembrando maçã verde fresca, corpo licoroso intenso, finalização prolongada de cacau nibs 70%, rapadura artesanal, flor de laranjeira, damasco seco e especiarias doces de colheita tardia seletiva manual.",
          priceCents: 12490,
        });
      }
      if (stateName === "permission") {
        return validateProductPayload({
          ...base,
          skuId: "LOT-GEISHA-CLUBE",
          title: "Geisha Reserva Privada — Lote Exclusivo Clube",
          producer: "Fazenda Esperança (1.420m)",
          notes: "Jasmim, bergamota e pêssego branco com doçura estruturada.",
          priceCents: 15800,
          memberOnly: true,
        });
      }
      return validateProductPayload(base);
    },

    async submitReservation(orderInput, idempotencyKey, signal) {
      await waitWithSignal(120, signal);
      const quote = computeShippingQuote(orderInput.cep, orderInput.subtotalCents);
      if (quote.shippingCents !== orderInput.shippingCents) {
        throw new Error("Frete divergente do recálculo no servidor.");
      }
      return {
        orderCode: `RES-${orderInput.skuId}-${idempotencyKey.slice(-6).toUpperCase()}`,
        cep: quote.cep,
        shippingCents: quote.shippingCents,
        totalCents: orderInput.subtotalCents + quote.shippingCents,
        etaBusinessDays: quote.etaBusinessDays,
      };
    },
  };
}

/**
 * Inicializa o controlador apresentacional vinculando eventos com limpeza.
 * @param {Document} rootDoc
 * @param {ReturnType<typeof createDemoProductGateway>} [gateway]
 * @param {{hasClubPermission?: boolean, requestTimeoutMs?: number}} [options]
 *   hasClubPermission: permissão inicial (o checkbox da página também a alterna).
 *   requestTimeoutMs: injetável para testes do estado Error por timeout.
 */
export function mountProductController(rootDoc, gateway = createDemoProductGateway(), options = {}) {
  const timeoutMs = options.requestTimeoutMs ?? REQUEST_TIMEOUT_MS;
  const els = {
    mainPanel: rootDoc.getElementById("buy-panel"),
    skeletonBox: rootDoc.getElementById("skeleton-box"),
    contentBox: rootDoc.getElementById("product-content"),
    emptyBox: rootDoc.getElementById("empty-box"),
    title: rootDoc.getElementById("pdp-title"),
    producer: rootDoc.getElementById("pdp-producer"),
    notes: rootDoc.getElementById("pdp-notes"),
    price: rootDoc.getElementById("pdp-price"),
    sca: rootDoc.getElementById("pdp-sca"),
    grind: rootDoc.getElementById("grind-select"),
    cep: rootDoc.getElementById("cep-input"),
    cepError: rootDoc.getElementById("cep-error"),
    shippingQuote: rootDoc.getElementById("shipping-quote"),
    shippingEta: rootDoc.getElementById("shipping-eta"),
    orderTotal: rootDoc.getElementById("order-total"),
    clubPermission: rootDoc.getElementById("club-permission"),
    statusBanner: rootDoc.getElementById("status-banner"),
    retryBtn: rootDoc.getElementById("retry-btn"),
    submitBtn: rootDoc.getElementById("reserve-btn"),
    form: rootDoc.getElementById("reserve-form"),
    dialog: rootDoc.getElementById("receipt-dialog"),
    receiptCode: rootDoc.getElementById("receipt-code"),
    receiptDetail: rootDoc.getElementById("receipt-detail"),
    closeDialogBtn: rootDoc.getElementById("close-dialog-btn"),
    themeBtn: rootDoc.getElementById("theme-toggle"),
    liveRegion: rootDoc.getElementById("polite-announcer"),
  };

  let activeAbort = null;
  let isSubmitting = false;
  let currentProduct = null;
  let hasClubPermission = options.hasClubPermission === true;
  let cepTouchedWithError = false;
  let retryAction = null;
  let focusBeforeDialog = null;
  let lastMode = "ideal";
  const cleanups = [];
  if (els.clubPermission) els.clubPermission.checked = hasClubPermission;

  function listen(target, eventName, handler) {
    if (!target) return;
    target.addEventListener(eventName, handler);
    cleanups.push(() => target.removeEventListener(eventName, handler));
  }

  function announce(message) {
    if (els.liveRegion) {
      els.liveRegion.textContent = "";
      // Reescrever após limpar garante o anúncio mesmo se o texto repetir.
      queueMicrotask(() => {
        els.liveRegion.textContent = message;
      });
    }
  }

  function validateCepField() {
    const valid = CEP_PATTERN.test((els.cep.value || "").trim());
    els.cep.setAttribute("aria-invalid", valid ? "false" : "true");
    els.cepError.hidden = valid;
    if (!valid) {
      els.cepError.textContent = "Informe um CEP válido com 8 dígitos (exemplo: 37476-000).";
    }
    return valid;
  }

  function refreshShippingQuote() {
    if (!currentProduct || !CEP_PATTERN.test((els.cep.value || "").trim())) {
      els.shippingQuote.textContent = "—";
      els.shippingEta.textContent = "";
      els.orderTotal.textContent = currentProduct ? formatCurrencyBRL(currentProduct.priceCents) : "—";
      return null;
    }
    const quote = computeShippingQuote(els.cep.value, currentProduct.priceCents);
    els.shippingQuote.textContent = quote.freeShipping
      ? "Grátis"
      : formatCurrencyBRL(quote.shippingCents);
    els.shippingEta.textContent = `para ${quote.cep} · ${quote.etaBusinessDays} dias úteis`;
    els.orderTotal.textContent = formatCurrencyBRL(currentProduct.priceCents + quote.shippingCents);
    return quote;
  }

  function showErrorState(message, retry) {
    els.skeletonBox.hidden = true;
    els.mainPanel.setAttribute("aria-busy", "false");
    els.statusBanner.hidden = false;
    els.statusBanner.className = "status-banner status-error";
    els.statusBanner.textContent = message;
    retryAction = retry;
    els.retryBtn.hidden = typeof retry !== "function";
    announce(`${message} Botão tentar novamente disponível.`);
  }

  function renderProduct(product, mode) {
    currentProduct = product;
    lastMode = mode;
    els.skeletonBox.hidden = true;
    els.mainPanel.setAttribute("aria-busy", "false");
    els.retryBtn.hidden = true;
    retryAction = null;

    if (!product.inStock) {
      els.contentBox.hidden = true;
      els.emptyBox.hidden = false;
      announce("Lote sazonal esgotado.");
      return;
    }

    els.emptyBox.hidden = true;
    els.contentBox.hidden = false;
    els.title.textContent = product.title;
    els.producer.textContent = product.producer;
    els.notes.textContent = product.notes;
    els.notes.classList.toggle("clamp-overflow", mode === "overflow");
    els.notes.title = mode === "overflow" ? product.notes : "";
    els.price.textContent = formatCurrencyBRL(product.priceCents);
    els.sca.textContent = product.scaScore
      ? `Pontuação SCA ${product.scaScore}`
      : "Pontuação SCA não informada";
    refreshShippingQuote();

    const restricted = product.memberOnly && !hasClubPermission;
    els.submitBtn.disabled = restricted;
    if (restricted) {
      els.statusBanner.hidden = false;
      els.statusBanner.className = "status-banner";
      els.statusBanner.textContent =
        "Acesso restrito: este microlote exige assinatura ativa do Clube Reserva.";
    } else if (mode === "success") {
      els.statusBanner.hidden = false;
      els.statusBanner.className = "status-banner status-ok";
      els.statusBanner.textContent = "Reserva confirmada com sucesso. Verifique o código no comprovante.";
    } else {
      els.statusBanner.hidden = true;
    }
  }

  /**
   * Executa uma requisição com timeout distinguível de cancelamento.
   * Retorna {ok, value} | {ok:false, timedOut} | {ok:false, cancelled:true}.
   */
  async function runWithTimeout(startRequest, externalController) {
    const controller = externalController ?? new AbortController();
    let timedOut = false;
    const timeoutId = setTimeout(() => {
      timedOut = true;
      controller.abort(new DOMException("Tempo limite da requisição excedido.", "TimeoutError"));
    }, timeoutMs);
    try {
      const value = await startRequest(controller.signal);
      return { ok: true, value };
    } catch (err) {
      if (timedOut) return { ok: false, timedOut: true, error: err };
      if (err && err.name === "AbortError") return { ok: false, cancelled: true, error: err };
      return { ok: false, error: err };
    } finally {
      clearTimeout(timeoutId);
    }
  }

  async function applyScenario(stateName) {
    if (activeAbort) activeAbort.abort();
    const controller = new AbortController();
    activeAbort = controller;

    els.statusBanner.hidden = true;
    els.retryBtn.hidden = true;
    els.contentBox.hidden = true;
    els.emptyBox.hidden = true;
    els.skeletonBox.hidden = false;
    els.mainPanel.setAttribute("aria-busy", "true");
    announce("Carregando disponibilidade do microlote.");

    const result = await runWithTimeout(
      (signal) => gateway.fetchScenario(stateName, signal),
      controller,
    );
    if (activeAbort !== controller) return; // substituída por interação mais nova
    activeAbort = null;

    if (result.ok) {
      try {
        renderProduct(validateProductPayload(result.value), stateName);
      } catch (err) {
        showErrorState(
          "Dados do microlote rejeitados na validação de fronteira. Nada foi exibido sem validação.",
          () => applyScenario(stateName),
        );
        return;
      }
      if (stateName === "interactive") els.submitBtn.focus();
      return;
    }
    if (result.cancelled) return;
    showErrorState(
      result.timedOut
        ? "Tempo limite excedido ao consultar a torra. Seus campos preenchidos foram preservados."
        : "Falha ao carregar dados da torra. Seus campos preenchidos foram preservados.",
      () => applyScenario(stateName),
    );
  }

  async function submitReservation() {
    if (isSubmitting || !currentProduct) return;
    if (currentProduct.memberOnly && !hasClubPermission) return;
    if (!validateCepField()) {
      cepTouchedWithError = true;
      els.cep.focus();
      return;
    }
    const quote = refreshShippingQuote();
    if (!quote) return;

    isSubmitting = true;
    els.submitBtn.disabled = true;
    els.submitBtn.textContent = "Reservando microlote...";
    els.retryBtn.hidden = true;

    const orderInput = {
      skuId: currentProduct.skuId,
      grind: els.grind.value,
      quantity: 1,
      cep: quote.cep,
      subtotalCents: currentProduct.priceCents,
      shippingCents: quote.shippingCents,
    };
    const idempotencyKey = deriveIdempotencyKey(orderInput);
    const result = await runWithTimeout((signal) =>
      gateway.submitReservation(orderInput, idempotencyKey, signal),
    );

    isSubmitting = false;
    els.submitBtn.disabled = currentProduct.memberOnly && !hasClubPermission;
    els.submitBtn.textContent = "Reservar microlote";

    if (result.ok) {
      const receipt = result.value;
      els.receiptCode.textContent = receipt.orderCode;
      els.receiptDetail.textContent =
        `Entrega para ${receipt.cep} em ${receipt.etaBusinessDays} dias úteis. ` +
        `Frete ${formatCurrencyBRL(receipt.shippingCents)} · ` +
        `Total ${formatCurrencyBRL(receipt.totalCents)}.`;
      renderProduct(currentProduct, "success");
      focusBeforeDialog = rootDoc.activeElement ?? els.submitBtn;
      if (typeof els.dialog.showModal === "function" && !els.dialog.open) {
        els.dialog.showModal();
        els.closeDialogBtn.focus();
      }
      announce(`Reserva concluída. Código ${receipt.orderCode}.`);
      return;
    }
    if (result.cancelled) return;
    showErrorState(
      result.timedOut
        ? "Tempo limite excedido ao confirmar a reserva. Tente novamente: a mesma intenção reutiliza a chave de idempotência."
        : "Não foi possível confirmar a reserva. Tente novamente sem perder seus dados.",
      () => submitReservation(),
    );
  }

  listen(els.cep, "blur", () => {
    if (els.cep.value.trim().length > 0) {
      cepTouchedWithError = !validateCepField();
    }
    refreshShippingQuote();
  });

  listen(els.cep, "input", () => {
    if (cepTouchedWithError && validateCepField()) {
      cepTouchedWithError = false;
    }
    refreshShippingQuote();
  });

  listen(els.clubPermission, "change", () => {
    hasClubPermission = els.clubPermission.checked === true;
    if (currentProduct) renderProduct(currentProduct, lastMode);
    announce(
      hasClubPermission
        ? "Permissão do Clube Reserva ativada nesta simulação."
        : "Permissão do Clube Reserva desativada nesta simulação.",
    );
  });

  listen(els.retryBtn, "click", () => {
    if (retryAction) retryAction();
  });

  listen(els.form, "submit", (event) => {
    event.preventDefault();
    submitReservation();
  });

  // O evento "close" cobre Esc, botão e fechamento programático: um único
  // ponto restaura o foco para o elemento que abriu o dialog.
  listen(els.dialog, "close", () => {
    const target = focusBeforeDialog && rootDoc.contains(focusBeforeDialog)
      ? focusBeforeDialog
      : els.submitBtn;
    focusBeforeDialog = null;
    target.focus();
  });

  listen(els.closeDialogBtn, "click", () => {
    els.dialog.close();
  });

  listen(els.themeBtn, "click", () => {
    const html = rootDoc.documentElement;
    const next = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
    html.setAttribute("data-theme", next);
    els.themeBtn.setAttribute("aria-pressed", String(next === "dark"));
  });

  rootDoc.querySelectorAll("[data-state-trigger]").forEach((btn) => {
    listen(btn, "click", () => {
      applyScenario(btn.getAttribute("data-state-trigger") || "ideal");
    });
  });

  applyScenario("ideal");

  return {
    dispose() {
      if (activeAbort) activeAbort.abort();
      while (cleanups.length > 0) {
        cleanups.pop()();
      }
    },
  };
}
