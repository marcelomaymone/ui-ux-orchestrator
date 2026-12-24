/**
 * Controlador Desacoplado (SOLID SRP + DIP) e Validação de Fronteira (STRIDE).
 * Zero innerHTML: toda mutação do DOM utiliza textContent e atributos tipados.
 */

const CEP_PATTERN = /^\d{5}-?\d{3}$/;
const REQUEST_TIMEOUT_MS = 8000;

/**
 * Valida payload desconhecido na fronteira de confiança aplicando fallbacks explícitos.
 * @param {unknown} raw
 */
export function validateProductPayload(raw) {
  const obj = raw && typeof raw === "object" ? raw : {};
  const title = typeof obj.title === "string" && obj.title.trim()
    ? obj.title.trim()
    : "Microlote Sazonal";
  const notes = typeof obj.notes === "string" && obj.notes.trim()
    ? obj.notes.trim()
    : "Notas sensoriais não informadas pelo produtor.";
  const producer = typeof obj.producer === "string" && obj.producer.trim()
    ? obj.producer.trim()
    : "Informação de origem não registrada";
  const priceCents = typeof obj.priceCents === "number" && Number.isFinite(obj.priceCents) && obj.priceCents > 0
    ? Math.round(obj.priceCents)
    : 6800;
  const scaScore = typeof obj.scaScore === "string" ? obj.scaScore : "89.5";
  const memberOnly = Boolean(obj.memberOnly);
  const inStock = obj.inStock !== false;

  return Object.freeze({
    skuId: typeof obj.skuId === "string" ? obj.skuId : "LOT-MANT-895",
    title,
    notes,
    producer,
    priceCents,
    scaScore,
    memberOnly,
    inStock,
  });
}

export function formatCurrencyBRL(cents) {
  return new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
  }).format(cents / 100);
}

/**
 * Gateway simulado determinístico para inspeção dos 9 estados obrigatórios sem servidor externo.
 */
export function createDemoProductGateway() {
  return {
    async fetchScenario(stateName, signal) {
      await new Promise((resolve, reject) => {
        const timer = setTimeout(resolve, stateName === "loading" ? 260 : 40);
        signal.addEventListener("abort", () => {
          clearTimeout(timer);
          reject(new DOMException("Requisição cancelada por nova interação.", "AbortError"));
        }, { once: true });
      });

      if (stateName === "error") {
        throw new Error("Não foi possível consultar a disponibilidade da torra no momento.");
      }
      if (stateName === "empty") {
        return validateProductPayload({ inStock: false, title: "Safra de Inverno Encerrada" });
      }
      if (stateName === "partial") {
        return validateProductPayload({
          title: "Catuaí Vermelho — Mantiqueira",
          producer: "",
          notes: "",
          priceCents: 7400,
        });
      }
      if (stateName === "overflow") {
        return validateProductPayload({
          title: "Catuaí Vermelho Fermentação Anaeróbica 96 Horas — Sítio Alto da Serra da Mantiqueira",
          producer: "Cooperativa de Cafeicultores Familiares de Cristina e Carmo de Minas",
          notes:
            "Acidez málica vibrante lembrando maçã verde fresca, corpo licoroso intenso, finalização prolongada de cacau nibs 70%, rapadura artesanal, flor de laranjeira, damasco seco e especiarias doces de colheita tardia seletiva manual.",
          priceCents: 12490,
        });
      }
      if (stateName === "permission") {
        return validateProductPayload({
          title: "Geisha Reserva Privada — Lote Exclusivo Clube",
          producer: "Fazenda Esperança (1.420m)",
          notes: "Jasmim, bergamota e pêssego branco com doçura estruturada.",
          priceCents: 15800,
          memberOnly: true,
        });
      }
      return validateProductPayload({
        title: "Catuaí Vermelho — Mantiqueira",
        producer: "Sítio Córrego Fundo — Cristina, MG (1.340m)",
        notes: "Caramelo queimado, frutas amarelas maduras e acidez cítrica equilibrada.",
        priceCents: 7400,
      });
    },

    async submitReservation(orderInput, idempotencyKey, signal) {
      await new Promise((resolve, reject) => {
        const timer = setTimeout(resolve, 120);
        signal.addEventListener("abort", () => {
          clearTimeout(timer);
          reject(new DOMException("Submissão cancelada.", "AbortError"));
        }, { once: true });
      });
      return {
        orderCode: `RES-${orderInput.skuId}-${idempotencyKey.slice(-6).toUpperCase()}`,
      };
    },
  };
}

/**
 * Inicializa o controlador apresentacional vinculando eventos com limpeza determinística.
 */
export function mountProductController(rootDoc, gateway = createDemoProductGateway()) {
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
    statusBanner: rootDoc.getElementById("status-banner"),
    retryBtn: rootDoc.getElementById("retry-btn"),
    submitBtn: rootDoc.getElementById("reserve-btn"),
    form: rootDoc.getElementById("reserve-form"),
    dialog: rootDoc.getElementById("receipt-dialog"),
    receiptCode: rootDoc.getElementById("receipt-code"),
    closeDialogBtn: rootDoc.getElementById("close-dialog-btn"),
    themeBtn: rootDoc.getElementById("theme-toggle"),
    liveRegion: rootDoc.getElementById("polite-announcer"),
  };

  let activeAbort = null;
  let isSubmitting = false;
  let currentProduct = validateProductPayload({});
  let hasClubPermission = false;
  let cepTouchedWithError = false;
  const cleanups = [];

  function listen(target, eventName, handler) {
    if (!target) return;
    target.addEventListener(eventName, handler);
    cleanups.push(() => target.removeEventListener(eventName, handler));
  }

  function announce(message) {
    if (els.liveRegion) {
      els.liveRegion.textContent = message;
    }
  }

  function validateCepField() {
    const val = (els.cep.value || "").trim();
    const valid = CEP_PATTERN.test(val);
    els.cep.setAttribute("aria-invalid", valid ? "false" : "true");
    els.cepError.hidden = valid;
    if (!valid) {
      els.cepError.textContent = "Informe um CEP válido com 8 dígitos (exemplo: 37476-000).";
    }
    return valid;
  }

  function renderProduct(product, mode) {
    currentProduct = product;
    els.skeletonBox.hidden = true;
    els.mainPanel.setAttribute("aria-busy", "false");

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
    els.sca.textContent = `Pontuação SCA ${product.scaScore}`;

    const restricted = product.memberOnly && !hasClubPermission;
    els.submitBtn.disabled = restricted;
    if (restricted) {
      els.statusBanner.hidden = false;
      els.statusBanner.className = "status-banner";
      els.statusBanner.textContent = "Acesso restrito: este microlote exige assinatura ativa do Clube Reserva.";
    } else if (mode === "success") {
      els.statusBanner.hidden = false;
      els.statusBanner.className = "status-banner status-ok";
      els.statusBanner.textContent = "Reserva confirmada com sucesso. Verifique o código no comprovante.";
    } else {
      els.statusBanner.hidden = true;
    }
  }

  async function applyScenario(stateName) {
    if (activeAbort) {
      activeAbort.abort();
    }
    const controller = new AbortController();
    activeAbort = controller;
    const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

    els.statusBanner.hidden = true;
    els.retryBtn.hidden = true;

    if (stateName === "loading") {
      els.contentBox.hidden = true;
      els.emptyBox.hidden = true;
      els.skeletonBox.hidden = false;
      els.mainPanel.setAttribute("aria-busy", "true");
      announce("Carregando disponibilidade do microlote.");
      clearTimeout(timeoutId);
      return;
    }

    try {
      const product = await gateway.fetchScenario(stateName, controller.signal);
      renderProduct(product, stateName);
      if (stateName === "interactive") {
        els.submitBtn.focus();
      }
    } catch (err) {
      if (err && err.name === "AbortError") {
        return;
      }
      els.skeletonBox.hidden = true;
      els.mainPanel.setAttribute("aria-busy", "false");
      els.statusBanner.hidden = false;
      els.statusBanner.className = "status-banner status-error";
      els.statusBanner.textContent = "Falha ao carregar dados da torra. Seus campos preenchidos foram preservados.";
      els.retryBtn.hidden = false;
      announce("Erro ao carregar microlote. Botão tentar novamente disponível.");
    } finally {
      clearTimeout(timeoutId);
    }
  }

  listen(els.cep, "blur", () => {
    if (els.cep.value.trim().length > 0) {
      cepTouchedWithError = !validateCepField();
    }
  });

  listen(els.cep, "input", () => {
    if (cepTouchedWithError && validateCepField()) {
      cepTouchedWithError = false;
    }
  });

  listen(els.retryBtn, "click", () => {
    applyScenario("ideal");
  });

  listen(els.form, "submit", async (event) => {
    event.preventDefault();
    if (isSubmitting || (currentProduct.memberOnly && !hasClubPermission)) {
      return;
    }
    if (!validateCepField()) {
      cepTouchedWithError = true;
      els.cep.focus();
      return;
    }

    isSubmitting = true;
    els.submitBtn.disabled = true;
    els.submitBtn.textContent = "Reservando microlote...";

    const submitAbort = new AbortController();
    const timeoutId = setTimeout(() => submitAbort.abort(), REQUEST_TIMEOUT_MS);
    const idempotencyKey = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;

    try {
      const receipt = await gateway.submitReservation(
        { skuId: currentProduct.skuId, grind: els.grind.value, quantity: 1 },
        idempotencyKey,
        submitAbort.signal,
      );
      els.receiptCode.textContent = receipt.orderCode;
      renderProduct(currentProduct, "success");
      if (typeof els.dialog.showModal === "function") {
        els.dialog.showModal();
        els.closeDialogBtn.focus();
      }
      announce(`Reserva concluída. Código ${receipt.orderCode}.`);
    } catch (_err) {
      els.statusBanner.hidden = false;
      els.statusBanner.className = "status-banner status-error";
      els.statusBanner.textContent = "Não foi possível confirmar a reserva. Tente novamente sem perder seus dados.";
    } finally {
      clearTimeout(timeoutId);
      isSubmitting = false;
      els.submitBtn.disabled = currentProduct.memberOnly && !hasClubPermission;
      els.submitBtn.textContent = "Reservar microlote";
    }
  });

  listen(els.closeDialogBtn, "click", () => {
    els.dialog.close();
    els.submitBtn.focus();
  });

  listen(els.themeBtn, "click", () => {
    const html = rootDoc.documentElement;
    const next = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
    html.setAttribute("data-theme", next);
    els.themeBtn.setAttribute("aria-pressed", String(next === "dark"));
  });

  rootDoc.querySelectorAll("[data-state-trigger]").forEach((btn) => {
    listen(btn, "click", () => {
      const targetState = btn.getAttribute("data-state-trigger") || "ideal";
      applyScenario(targetState);
    });
  });

  applyScenario("ideal");

  return {
    dispose() {
      if (activeAbort) activeAbort.abort();
      while (cleanups.length > 0) {
        const fn = cleanups.pop();
        fn();
      }
    },
  };
}
