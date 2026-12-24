/**
 * Headless Behavioral Hook (SOLID SRP + DIP) e Resiliência STRIDE (DoS, Repudiation, RBAC Fail-Closed).
 */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  computeKpis,
  parseTransactionsPayload,
  type SortDirection,
  type TransactionsGateway,
  type TransactionsViewState,
} from "./types";

const SEARCH_DEBOUNCE_MS = 300;
const REQUEST_TIMEOUT_MS = 8000;
const VIRTUALIZATION_THRESHOLD = 100;

export interface UseTransactionsWorkspaceOptions {
  readonly gateway: TransactionsGateway;
  readonly permissions?: ReadonlySet<string> | null;
  readonly windowSize?: number;
  readonly initialQuery?: string;
}

export function useTransactionsWorkspace({
  gateway,
  permissions = null,
  windowSize = 50,
  initialQuery = "",
}: UseTransactionsWorkspaceOptions) {
  const [queryInput, setQueryInput] = useState<string>(initialQuery);
  const [debouncedQuery, setDebouncedQuery] = useState<string>(initialQuery);
  const [sortDirection, setSortDirection] = useState<SortDirection>("descending");
  const [viewState, setViewState] = useState<TransactionsViewState>({ status: "loading" });
  const [selectedIds, setSelectedIds] = useState<ReadonlySet<string>>(new Set());
  const [isReversing, setIsReversing] = useState<boolean>(false);
  const [feedbackMessage, setFeedbackMessage] = useState<string>("");
  const [reloadNonce, setReloadNonce] = useState<number>(0);

  const activeFetchAbortRef = useRef<AbortController | null>(null);

  // RBAC Fail-Closed: enquanto permissions for null ou não contiver o escopo exato, nega ação destrutiva.
  const canReverseTransactions = useMemo<boolean>(() => {
    if (!permissions) {
      return false;
    }
    return permissions.has("finance:reverse");
  }, [permissions]);

  // Debounce determinístico de 300ms + sincronização segura na URL (sem tokens ou PII).
  useEffect(() => {
    const timerId = window.setTimeout(() => {
      setDebouncedQuery(queryInput.trim());
      if (typeof window !== "undefined" && window.history?.replaceState) {
        const url = new URL(window.location.href);
        if (queryInput.trim()) {
          url.searchParams.set("q", queryInput.trim().slice(0, 64));
        } else {
          url.searchParams.delete("q");
        }
        url.searchParams.set("sort", sortDirection);
        window.history.replaceState(null, "", url.toString());
      }
    }, SEARCH_DEBOUNCE_MS);

    return () => {
      window.clearTimeout(timerId);
    };
  }, [queryInput, sortDirection]);

  // Carregamento assíncrono com AbortController, timeout de 8000ms e janela virtual acima de 100 linhas.
  useEffect(() => {
    if (activeFetchAbortRef.current) {
      activeFetchAbortRef.current.abort();
    }
    const controller = new AbortController();
    activeFetchAbortRef.current = controller;
    const timeoutId = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

    setViewState({ status: "loading" });

    gateway
      .listTransactions({
        query: debouncedQuery,
        sortDirection,
        signal: controller.signal,
      })
      .then((rawPayload) => {
        if (controller.signal.aborted) {
          return;
        }
        const parsed = parseTransactionsPayload(rawPayload);
        if (parsed.length === 0) {
          setViewState({
            status: "empty",
            hasActiveQuery: debouncedQuery.length > 0,
          });
          setSelectedIds(new Set());
          return;
        }

        const sorted = [...parsed].sort((a, b) =>
          sortDirection === "ascending"
            ? a.amountCents - b.amountCents
            : b.amountCents - a.amountCents,
        );
        const isVirtualized = sorted.length > VIRTUALIZATION_THRESHOLD;
        const visibleItems = isVirtualized ? sorted.slice(0, windowSize) : sorted;

        setViewState({
          status: "ready",
          items: sorted,
          visibleItems,
          totalCount: sorted.length,
          isVirtualized,
          kpis: computeKpis(sorted),
        });
      })
      .catch((_err: unknown) => {
        if (controller.signal.aborted) {
          return;
        }
        setViewState({
          status: "error",
          userMessage: "Não foi possível carregar as liquidações. Seus filtros foram preservados.",
        });
      })
      .finally(() => {
        window.clearTimeout(timeoutId);
      });

    return () => {
      window.clearTimeout(timeoutId);
      controller.abort();
    };
  }, [gateway, debouncedQuery, sortDirection, windowSize, reloadNonce]);

  const toggleRowSelection = useCallback((id: string) => {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  }, []);

  const toggleSelectAllVisible = useCallback(() => {
    if (viewState.status !== "ready") {
      return;
    }
    setSelectedIds((prev) => {
      const allSelected = viewState.visibleItems.every((item) => prev.has(item.id));
      if (allSelected) {
        return new Set();
      }
      return new Set(viewState.visibleItems.map((item) => item.id));
    });
  }, [viewState]);

  const clearFilters = useCallback(() => {
    setQueryInput("");
    setDebouncedQuery("");
  }, []);

  const retryLoad = useCallback(() => {
    setReloadNonce((n) => n + 1);
  }, []);

  const toggleSortDirection = useCallback(() => {
    setSortDirection((prev) => (prev === "ascending" ? "descending" : "ascending"));
  }, []);

  const confirmReverseSelected = useCallback(async () => {
    if (!canReverseTransactions || isReversing || selectedIds.size === 0) {
      return false;
    }
    setIsReversing(true);
    const controller = new AbortController();
    const timeoutId = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
    const idempotencyKey = `rev-${Date.now()}-${Array.from(selectedIds).sort().join("-")}`;

    try {
      await gateway.reverseBatch({
        transactionIds: Array.from(selectedIds),
        idempotencyKey,
        signal: controller.signal,
      });
      const count = selectedIds.size;
      setSelectedIds(new Set());
      setFeedbackMessage(`Estorno confirmado para ${count} liquidações selecionadas.`);
      setReloadNonce((n) => n + 1);
      return true;
    } catch (_err: unknown) {
      setFeedbackMessage("Falha ao processar o estorno em lote. Nenhuma seleção foi perdida.");
      return false;
    } finally {
      window.clearTimeout(timeoutId);
      setIsReversing(false);
    }
  }, [canReverseTransactions, gateway, isReversing, selectedIds]);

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
