/**
 * Contratos estritos (ISP), discriminated unions e validação de fronteira
 * (STRIDE Tampering). Zero `any`: dado externo entra como `unknown`.
 *
 * Fronteira: registro inválido é EXCLUÍDO e o erro é coletado e exibido —
 * nunca fabricado (sem status presumido, sem valor 0, sem data 1970-01-01,
 * sem id/ref/contraparte inventados). KPI soma somente registros válidos.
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

export interface BoundaryError {
  readonly index: number;
  readonly field: string;
  readonly reason: string;
}

export interface ParsedTransactions {
  readonly records: ReadonlyArray<TransactionRecord>;
  readonly errors: ReadonlyArray<BoundaryError>;
}

export interface WorkspaceKpis {
  readonly settledTotalCents: number;
  readonly pendingTotalCents: number;
  readonly recordCount: number;
}

/** Discriminated union: estados impossíveis não são representáveis. */
export type TransactionsViewState =
  | { readonly status: "loading" }
  | {
      readonly status: "empty";
      readonly hasActiveQuery: boolean;
      readonly boundaryErrors: ReadonlyArray<BoundaryError>;
    }
  | {
      readonly status: "error";
      readonly userMessage: string;
      readonly boundaryErrors: ReadonlyArray<BoundaryError>;
    }
  | {
      readonly status: "ready";
      /** Todos os registros válidos; a janela visível é calculada na grade. */
      readonly items: ReadonlyArray<TransactionRecord>;
      readonly totalCount: number;
      readonly boundaryErrors: ReadonlyArray<BoundaryError>;
      readonly kpis: WorkspaceKpis;
    };

/** Porta abstrata de infraestrutura (SOLID Dependency Inversion). */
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
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

const ISO_DATE_RE = /^\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?$/;

function isValidIsoDate(value: string): boolean {
  if (!ISO_DATE_RE.test(value)) return false;
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return false;
  // Rejeita datas inexistentes normalizadas pelo parser (ex.: 2026-02-31).
  if (value.length === 10) {
    return parsed.toISOString().slice(0, 10) === value;
  }
  return true;
}

/**
 * Valida o payload na fronteira. Payload que não é lista lança erro de
 * contrato; itens inválidos são excluídos com erro coletado por campo.
 */
export function parseTransactionsPayload(raw: unknown): ParsedTransactions {
  if (!Array.isArray(raw)) {
    throw new Error("Contrato de dados inválido recebido na fronteira: lista esperada.");
  }

  const records: TransactionRecord[] = [];
  const errors: BoundaryError[] = [];
  const seenIds = new Set<string>();

  raw.forEach((entry, index) => {
    if (!isObjectRecord(entry)) {
      errors.push({ index, field: "(registro)", reason: "registro não é um objeto" });
      return;
    }
    const problems: BoundaryError[] = [];
    const fail = (field: string, reason: string) => problems.push({ index, field, reason });

    const id = typeof entry.id === "string" && entry.id.trim() ? entry.id.trim() : null;
    if (!id) fail("id", "ausente ou vazio");
    else if (seenIds.has(id)) fail("id", `duplicado: ${id}`);

    const referenceCode =
      typeof entry.referenceCode === "string" && entry.referenceCode.trim()
        ? entry.referenceCode.trim()
        : null;
    if (!referenceCode) fail("referenceCode", "ausente ou vazio");

    const counterpartyName =
      typeof entry.counterpartyName === "string" && entry.counterpartyName.trim()
        ? entry.counterpartyName.trim()
        : null;
    if (!counterpartyName) fail("counterpartyName", "ausente ou vazio");

    const amountCents =
      typeof entry.amountCents === "number" && Number.isInteger(entry.amountCents)
        ? entry.amountCents
        : null;
    if (amountCents === null) fail("amountCents", "deve ser inteiro em centavos");

    const settledAtIso =
      typeof entry.settledAtIso === "string" && isValidIsoDate(entry.settledAtIso.trim())
        ? entry.settledAtIso.trim()
        : null;
    if (!settledAtIso) fail("settledAtIso", "data ISO inválida ou ausente");

    const status =
      entry.status === "settled" || entry.status === "pending" || entry.status === "reversed"
        ? entry.status
        : null;
    if (!status) fail("status", `valor desconhecido: ${JSON.stringify(entry.status) ?? "ausente"}`);

    if (problems.length > 0 || !id || !referenceCode || !counterpartyName ||
        amountCents === null || !settledAtIso || !status) {
      errors.push(...problems);
      return;
    }
    seenIds.add(id);
    records.push(
      Object.freeze({ id, referenceCode, counterpartyName, amountCents, settledAtIso, status }),
    );
  });

  return Object.freeze({ records: Object.freeze(records), errors: Object.freeze(errors) });
}

export function computeKpis(items: ReadonlyArray<TransactionRecord>): WorkspaceKpis {
  let settledTotalCents = 0;
  let pendingTotalCents = 0;
  for (const item of items) {
    if (item.status === "settled") settledTotalCents += item.amountCents;
    else if (item.status === "pending") pendingTotalCents += item.amountCents;
  }
  return Object.freeze({ settledTotalCents, pendingTotalCents, recordCount: items.length });
}

export function formatMoneyBRL(cents: number): string {
  return new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
  }).format(cents / 100);
}

/**
 * Chave de idempotência estável por intenção: FNV-1a sobre o conjunto
 * ordenado de ids. Retry do mesmo lote reutiliza a chave (servidor
 * deduplica); lote diferente gera chave diferente. Sem relógio/aleatório.
 * O servidor deve escopar por usuário e janela de expiração.
 */
export function deriveReverseIdempotencyKey(
  transactionIds: ReadonlyArray<string>,
): string {
  const canonical = JSON.stringify([...new Set(transactionIds)].sort());
  let hash = 0x811c9dc5;
  for (let i = 0; i < canonical.length; i += 1) {
    hash ^= canonical.charCodeAt(i);
    hash = Math.imul(hash, 0x01000193) >>> 0;
  }
  return `rev-${hash.toString(16).padStart(8, "0")}`;
}
