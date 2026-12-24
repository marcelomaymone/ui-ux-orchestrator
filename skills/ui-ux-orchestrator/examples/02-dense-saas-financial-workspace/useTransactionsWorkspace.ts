/**
 * Headless hook (SOLID SRP + DIP) e resiliência STRIDE.
 *
 * - Timeout distinguido de cancelamento: timeout vira estado Error com
 *   retry; cancelamento por nova consulta apenas cede a vez (sem loading
 *   eterno, sem aria-busy permanente).
 * - Busca nunca é gravada na URL (pode conter PII: nome de contraparte,
 *   referência). Só `sort` (não-PII) é sincronizado; um `q` legado é
 *   removido da URL. O host pode passar `initialQuery` se quiser restaurar
 *   uma busca — decisão e responsabilidade do host.
 * - Idempotência estável derivada do lote (ver types.ts).
 */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  computeKpis,
  deriveReverseIdempotencyKey,
  parseTransactionsPayload,
  type SortDirection,
  type TransactionsGateway,
  type TransactionsViewState,
} from "./types";

const SEARCH_DEBOUNCE_MS = 300;
const REQUEST_TIMEOUT_MS = 8000;

export interface UseTransactionsWorkspaceOptions {
  readonly gateway: TransactionsGateway;
  readonly permissions?: ReadonlySet<string> | null;
  /** Busca inicial fornecida pelo host; nunca lida nem gravada na URL aqui. */
  readonly initialQuery?: string;
  /** Injetável para testes do estado Error por timeout. */
  readonly requestTimeoutMs?: number;
}

interface TimedResult<T> {
  readonly ok: boolean;
  readonly value?: T;
  readonly timedOut?: boolean;
  readonly cancelled?: boolean;
}

export function useTransactionsWorkspace({
  gateway,
  permissions = null,
  initialQuery = "",
  requestTimeoutMs = REQUEST_TIMEOUT_MS,
}: UseTransactionsWorkspaceOptions) {
  const [queryInput, setQueryInput] = useState<string>(initialQuery);
  const [debouncedQuery, setDebouncedQuery] = useState<string>(initialQuery.trim());
  const [sortDirection, setSortDirection] = useState<SortDirection>("descending");
  const [viewState, setViewState] = useState<TransactionsViewState>({ status: "loading" });
  const [selectedIds, setSelectedIds] = useState<ReadonlySet<string>>(new Set());
  const [isReversing, setIsReversing] = useState<boolean>(false);
  const [feedbackMessage, setFeedbackMessage] = useState<string>("");
  const [reloadNonce, setReloadNonce] = useState<number>(0);
  const activeFetchAbortRef = useRef<AbortController | null>(null);

  // RBAC fail-closed: sem o escopo exato, nega a ação destrutiva.
  const canReverseTransactions = useMemo<boolean>(
    () => permissions?.has("finance:reverse") ?? false,
    [permissions],
  );

  const runWithTimeout = useCallback(
    async <T>(
      start: (signal: AbortSignal) => Promise<T>,
      external?: AbortController,
    ): Promise<TimedResult<T>> => {
      const controller = external ?? new AbortController();
      let timedOut = false;
      const timeoutId = window.setTimeout(() => {
        timedOut = true;
        controller.abort(
          new DOMException("Tempo limite da requisição excedido.", "TimeoutError"),
        );
      }, requestTimeoutMs);
      try {
        return { ok: true, value: await start(controller.signal) };
      } catch {
        if (timedOut) return { ok: false, timedOut: true };
        if (controller.signal.aborted) return { ok: false, cancelled: true };
        return { ok: false };
      } finally {
        window.clearTimeout(timeoutId);
      }
    },
    [requestTimeoutMs],
  );

  // Debounce de 300 ms. Na URL só `sort`; a busca (possível PII) fica em
  // memória e um parâmetro `q` legado é removido.
  useEffect(() => {
    const timerId = window.setTimeout(() => {
      setDebouncedQuery(queryInput.trim());
      if (window.history?.replaceState) {
        const url = new URL(window.location.href);
        url.searchParams.delete("q");
        url.searchParams.set("sort", sortDirection);
        window.history.replaceState(null, "", url.toString());
      }
    }, SEARCH_DEBOUNCE_MS);
    return () => window.clearTimeout(timerId);
  }, [queryInput, sortDirection]);

  useEffect(() => {
    activeFetchAbortRef.current?.abort();
    const controller = new AbortController();
    activeFetchAbortRef.current = controller;
    setViewState({ status: "loading" });

    void (async () => {
      const result = await runWithTimeout(
        (signal) => gateway.listTransactions({ query: debouncedQuery, sortDirection, signal }),
        controller,
      );
      if (activeFetchAbortRef.current !== controller) return; // consulta substituída
      if (result.cancelled) return;
      if (!result.ok) {
        setViewState({
          status: "error",
          userMessage: result.timedOut
            ? "Tempo limite excedido ao consultar as liquidações. Seus filtros foram preservados."
            : "Não foi possível carregar as liquidações. Seus filtros foram preservados.",
          boundaryErrors: [],
        });
        return;
      }
      let parsed;
      try {
        parsed = parseTransactionsPayload(result.value);
      } catch {
        setViewState({
          status: "error",
          userMessage:
            "Resposta fora do contrato de dados rejeitada na fronteira. Nenhum registro foi exibido sem validação.",
          boundaryErrors: [],
        });
        return;
      }
      const { records, errors } = parsed;
      if (records.length === 0) {
        setSelectedIds(new Set());
        if (errors.length > 0) {
          setViewState({
            status: "error",
            userMessage: `Todos os ${errors.length} registros recebidos foram rejeitados na validação de fronteira.`,
            boundaryErrors: errors,
          });
        } else {
          setViewState({
            status: "empty",
            hasActiveQuery: debouncedQuery.length > 0,
            boundaryErrors: errors,
          });
        }
        return;
      }
      const sorted = [...records].sort((a, b) =>
        sortDirection === "ascending"
          ? a.amountCents - b.amountCents
          : b.amountCents - a.amountCents,
      );
      setViewState({
        status: "ready",
        items: sorted,
        totalCount: sorted.length,
        boundaryErrors: errors,
        kpis: computeKpis(sorted),
      });
    })();

    return () => controller.abort();
  }, [gateway, debouncedQuery, sortDirection, reloadNonce, runWithTimeout]);

  const toggleRowSelection = useCallback((id: string) => {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }, []);

  /** Seleciona/limpa apenas os ids da janela visível informados pela grade. */
  const toggleSelectAllVisible = useCallback((visibleIds: ReadonlyArray<string>) => {
    setSelectedIds((prev) => {
      const allSelected =
        visibleIds.length > 0 && visibleIds.every((id) => prev.has(id));
      if (allSelected) {
        const next = new Set(prev);
        visibleIds.forEach((id) => next.delete(id));
        return next;
      }
      return new Set([...prev, ...visibleIds]);
    });
  }, []);

  const clearFilters = useCallback(() => {
    setQueryInput("");
    setDebouncedQuery("");
  }, []);

  const retryLoad = useCallback(() => setReloadNonce((n) => n + 1), []);

  const toggleSortDirection = useCallback(() => {
    setSortDirection((prev) => (prev === "ascending" ? "descending" : "ascending"));
  }, []);

  const confirmReverseSelected = useCallback(async (): Promise<boolean> => {
    if (!canReverseTransactions || isReversing || selectedIds.size === 0) return false;
    const transactionIds = [...selectedIds].sort();
    const idempotencyKey = deriveReverseIdempotencyKey(transactionIds);
    setIsReversing(true);
    const result = await runWithTimeout((signal) =>
      gateway.reverseBatch({ transactionIds, idempotencyKey, signal }),
    );
    setIsReversing(false);
    if (result.ok) {
      setSelectedIds(new Set());
      setFeedbackMessage(
        `Estorno confirmado para ${transactionIds.length} liquidações selecionadas.`,
      );
      setReloadNonce((n) => n + 1);
      return true;
    }
    setFeedbackMessage(
      result.timedOut
        ? "Tempo limite excedido no estorno. A seleção foi preservada; repetir reutiliza a mesma chave de idempotência."
        : "Falha ao processar o estorno em lote. Nenhuma seleção foi perdida.",
    );
    return false;
  }, [canReverseTransactions, gateway, isReversing, runWithTimeout, selectedIds]);

  return {
    queryInput,
    setQueryInput,
    sortDirection,
    toggleSortDirection,
    viewState,
    selectedIds,
    toggleRowSelection,
    toggleSelectAllVisible,
    clearFilters,
    retryLoad,
    canReverseTransactions,
    isReversing,
    feedbackMessage,
    confirmReverseSelected,
  };
}
