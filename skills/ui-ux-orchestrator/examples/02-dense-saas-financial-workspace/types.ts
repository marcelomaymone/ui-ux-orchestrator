/**
 * Contratos Estritos ISP, Discriminated Unions e Validação de Fronteira (STRIDE Tampering).
 * Zero uso de 'any': todo dado externo ingressa como 'unknown' e passa por estreitamento.
 */

export type SettlementStatus = "settled" | "pending" | "reversed";
export type SortDirection = "ascending" | "descending";

export interface TransactionRecord {
  readonly id: string;
  readonly referenceCode: string;
  readonly counterpartyName: string;
  readonly amountCents: number;
  readonly settledAtIso: string;
  readonly status: SettlementStatus;
}

export interface WorkspaceKpis {
  readonly settledTotalCents: number;
  readonly pendingTotalCents: number;
  readonly recordCount: number;
}

/**
 * Discriminated Union eliminando estados impossíveis (combinações inválidas de booleanos).
 */
export type TransactionsViewState =
  | { readonly status: "loading" }
  | { readonly status: "empty"; readonly hasActiveQuery: boolean }
  | { readonly status: "error"; readonly userMessage: string }
  | {
      readonly status: "ready";
      readonly items: ReadonlyArray<TransactionRecord>;
      readonly visibleItems: ReadonlyArray<TransactionRecord>;
      readonly totalCount: number;
      readonly isVirtualized: boolean;
      readonly kpis: WorkspaceKpis;
    };

/**
 * Porta abstrata de infraestrutura (SOLID Dependency Inversion Principle).
 */
export interface TransactionsGateway {
  listTransactions(params: {
    readonly query: string;
    readonly sortDirection: SortDirection;
    readonly signal: AbortSignal;
  }): Promise<unknown>;

  reverseBatch(params: {
    readonly transactionIds: ReadonlyArray<string>;
    readonly idempotencyKey: string;
    readonly signal: AbortSignal;
  }): Promise<void>;
}

function isObjectRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function parseStatus(raw: unknown): SettlementStatus {
  if (raw === "settled" || raw === "pending" || raw === "reversed") {
    return raw;
  }
  return "pending";
}

/**
 * Valida payload desconhecido na fronteira de confiança aplicando fallbacks seguros para dados parciais.
 */
export function parseTransactionsPayload(raw: unknown): ReadonlyArray<TransactionRecord> {
  if (!Array.isArray(raw)) {
    throw new Error("Contrato de dados inválido recebido na fronteira.");
  }

  return raw.map((entry, index): TransactionRecord => {
    if (!isObjectRecord(entry)) {
      throw new Error(`Registro inválido na posição ${index}.`);
    }

    const id = typeof entry.id === "string" && entry.id.trim().length > 0
      ? entry.id.trim()
      : `TX-FALLBACK-${index}`;
    const referenceCode = typeof entry.referenceCode === "string" && entry.referenceCode.trim().length > 0
      ? entry.referenceCode.trim()
      : "SEM-REF";
    const counterpartyName = typeof entry.counterpartyName === "string" && entry.counterpartyName.trim().length > 0
      ? entry.counterpartyName.trim()
      : "Contraparte não informada";
    const amountCents = typeof entry.amountCents === "number" && Number.isFinite(entry.amountCents)
      ? Math.round(entry.amountCents)
      : 0;
    const settledAtIso = typeof entry.settledAtIso === "string" && entry.settledAtIso.trim().length > 0
      ? entry.settledAtIso.trim()
      : "1970-01-01";

    return Object.freeze({
      id,
      referenceCode,
      counterpartyName,
      amountCents,
      settledAtIso,
      status: parseStatus(entry.status),
    });
  });
}

export function computeKpis(items: ReadonlyArray<TransactionRecord>): WorkspaceKpis {
  let settledTotalCents = 0;
  let pendingTotalCents = 0;
  for (const item of items) {
    if (item.status === "settled") {
      settledTotalCents += item.amountCents;
    } else if (item.status === "pending") {
      pendingTotalCents += item.amountCents;
    }
  }
  return Object.freeze({
    settledTotalCents,
    pendingTotalCents,
    recordCount: items.length,
  });
}

export function formatMoneyBRL(cents: number): string {
  return new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
  }).format(cents / 100);
}
