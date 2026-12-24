/**
 * Componente Apresentacional Puro (SOLID SRP, OCP, LSP, ISP) sobre tokens semânticos Tailwind/shadcn.
 * Cobertura integral dos 9 Estados Obrigatórios, tabular-nums, aria-sort e <dialog> type-to-confirm.
 */

import React, { useRef, useState } from "react";
import {
  formatMoneyBRL,
  type TransactionsGateway,
} from "./types";
import { useTransactionsWorkspace } from "./useTransactionsWorkspace";

export interface KpiStatCardProps {
  readonly label: string;
  readonly formattedValue: string;
  readonly contextNote: string;
}

export function KpiStatCard({ label, formattedValue, contextNote }: KpiStatCardProps) {
  return (
    <article className="rounded-xl border border-border bg-card p-4">
      <p className="text-xs font-medium text-muted-foreground">{label}</p>
      <p className="mt-1 font-mono text-xl font-semibold tabular-nums text-foreground">
        {formattedValue}
      </p>
      <p className="mt-1 text-xs text-muted-foreground">{contextNote}</p>
    </article>
  );
}

export interface TransactionsWorkspaceProps {
  readonly gateway: TransactionsGateway;
  readonly permissions?: ReadonlySet<string> | null;
  readonly windowSize?: number;
  readonly onExportCsv?: () => void;
}

export function TransactionsWorkspace({
  gateway,
  permissions = null,
  windowSize = 50,
  onExportCsv,
}: TransactionsWorkspaceProps) {
  const {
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
  } = useTransactionsWorkspace({ gateway, permissions, windowSize });

  const dialogRef = useRef<HTMLDialogElement | null>(null);
  const triggerBtnRef = useRef<HTMLButtonElement | null>(null);
  const [confirmPhrase, setConfirmPhrase] = useState<string>("");

  function openReverseDialog() {
    setConfirmPhrase("");
    dialogRef.current?.showModal();
  }

  function closeReverseDialog() {
    dialogRef.current?.close();
    triggerBtnRef.current?.focus();
  }

  async function handleConfirmReverse(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (confirmPhrase !== "ESTORNAR") {
      return;
    }
    const ok = await confirmReverseSelected();
    if (ok) {
      closeReverseDialog();
    }
  }

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="border-b border-border bg-card px-6 py-4">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-lg font-semibold tracking-tight">
              Conciliação de Liquidações Financeiras
            </h1>
            <p className="text-xs text-muted-foreground">
              Auditoria operacional em tempo real com proteção idempotente.
            </p>
          </div>

          {/* Lei de Hick: 1 único CTA primário por visão */}
          <button
            type="button"
            onClick={onExportCsv}
            className="min-h-9 rounded-lg bg-primary px-4 text-xs font-semibold text-primary-foreground transition-[transform,opacity] duration-100 active:scale-[0.98] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
          >
            Exportar conciliação CSV
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-6 py-6">
        {/* Feedback global acessível (Estado 9: Success) */}
        <div aria-live="polite" className="sr-only">
          {feedbackMessage}
        </div>
        {feedbackMessage ? (
          <div
            role="status"
            className="rounded-lg border border-border bg-card px-4 py-3 text-xs font-medium text-foreground"
          >
            {feedbackMessage}
          </div>
        ) : null}

        {/* Topo da Pirâmide Invertida: 3 Stat Cards com tabular-nums */}
        {viewState.status === "ready" ? (
          <section aria-label="Indicadores principais de liquidação" className="grid gap-4 sm:grid-cols-3">
            <KpiStatCard
              label="Total Liquidado"
              formattedValue={formatMoneyBRL(viewState.kpis.settledTotalCents)}
              contextNote="Valores confirmados na janela filtrada"
            />
            <KpiStatCard
              label="Pendente de Compensação"
              formattedValue={formatMoneyBRL(viewState.kpis.pendingTotalCents)}
              contextNote="Aguardando confirmação bancária"
            />
            <KpiStatCard
              label="Registros Filtrados"
              formattedValue={String(viewState.kpis.recordCount)}
              contextNote={
                viewState.isVirtualized
                  ? `Exibindo janela virtual de ${viewState.visibleItems.length} linhas`
                  : "Exibição integral sem corte"
              }
            />
          </section>
        ) : null}

        {/* Barra de Busca com Label Permanente e Barra Contextual de Lote */}
        <section aria-label="Filtros e ações em massa" className="flex flex-wrap items-end justify-between gap-4">
          <div className="flex min-w-0 flex-1 flex-col gap-1.5 sm:max-w-sm">
            <label htmlFor="tx-search-input" className="text-xs font-medium text-foreground">
              Buscar por código de referência ou contraparte
            </label>
            <input
              id="tx-search-input"
              type="search"
              maxLength={64}
              value={queryInput}
              onChange={(e) => setQueryInput(e.target.value)}
              placeholder="Ex.: PIX-9042 ou Fornecedor Sul"
              className="h-9 rounded-lg border border-border bg-card px-3 text-xs text-foreground focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
            />
          </div>

          {/* Estado 8 (Permission RBAC Fail-Closed) + Bulk Action Bar */}
          {selectedIds.size > 0 && canReverseTransactions ? (
            <div className="flex items-center gap-3 rounded-xl border border-border bg-card p-1.5">
              <span className="px-2 font-mono text-xs tabular-nums text-foreground">
                {selectedIds.size} selecionadas
              </span>
              <button
                ref={triggerBtnRef}
                type="button"
                onClick={openReverseDialog}
                className="min-h-8 rounded-lg border border-destructive px-3 text-xs font-semibold text-destructive transition-[transform,opacity] duration-100 active:scale-[0.98] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
              >
                Estornar lote selecionado
              </button>
            </div>
          ) : null}
        </section>

        {/* Estado 3: Loading com Skeleton Dimensionalmente Estável (CLS = 0) */}
        {viewState.status === "loading" ? (
          <section aria-busy="true" aria-label="Carregando liquidações" className="rounded-xl border border-border bg-card p-4">
            <div className="space-y-2.5">
              {[1, 2, 3, 4, 5].map((rowKey) => (
                <div key={rowKey} className="h-10 rounded-lg bg-muted opacity-70" />
              ))}
            </div>
          </section>
        ) : null}

        {/* Estado 4: Error Recuperável com Preservação de Filtro */}
        {viewState.status === "error" ? (
          <section role="alert" className="rounded-xl border border-destructive bg-card p-6">
            <h2 className="text-sm font-semibold text-destructive">Falha na consulta financeira</h2>
            <p className="mt-1 text-xs text-muted-foreground">{viewState.userMessage}</p>
            <button
              type="button"
              onClick={retryLoad}
              className="mt-4 min-h-9 rounded-lg border border-border bg-background px-4 text-xs font-semibold text-foreground focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
            >
              Tentar novamente
            </button>
          </section>
        ) : null}

        {/* Estado 2: Empty Diferenciando Busca Zero vs. Sem Registros */}
        {viewState.status === "empty" ? (
          <section className="rounded-xl border border-border bg-card p-8 text-center">
            <h2 className="text-sm font-semibold text-foreground">
              {viewState.hasActiveQuery
                ? "Nenhuma liquidação corresponde ao filtro informado"
                : "Nenhuma liquidação registrada neste período"}
            </h2>
            <p className="mt-1 text-xs text-muted-foreground">
              {viewState.hasActiveQuery
                ? "Limpe a busca para visualizar novamente todas as transações."
                : "Assim que novas liquidações ingressarem, elas aparecerão nesta grade."}
            </p>
            {viewState.hasActiveQuery ? (
              <button
                type="button"
                onClick={clearFilters}
                className="mt-4 min-h-9 rounded-lg border border-border bg-background px-4 text-xs font-semibold text-foreground focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
              >
                Limpar busca e filtros
              </button>
            ) : null}
          </section>
        ) : null}

        {/* Estados 1, 5, 6 e 7: Data Grid Semântico com Sticky Header, aria-sort e tabular-nums */}
        {viewState.status === "ready" ? (
          <section aria-label="Grade de liquidações" className="overflow-x-auto rounded-xl border border-border bg-card">
            <table className="w-full border-collapse text-left text-xs">
              <thead className="sticky top-0 border-b border-border bg-card text-muted-foreground">
                <tr>
                  <th scope="col" className="w-10 px-3 py-2.5 text-center">
                    <input
                      type="checkbox"
                      aria-label="Selecionar todas as liquidações visíveis"
                      checked={
                        viewState.visibleItems.length > 0 &&
                        viewState.visibleItems.every((item) => selectedIds.has(item.id))
                      }
                      onChange={toggleSelectAllVisible}
                      className="h-4 w-4 rounded border-border focus-visible:outline-2 focus-visible:outline-ring"
                    />
                  </th>
                  <th scope="col" className="px-3 py-2.5 font-medium">Referência</th>
                  <th scope="col" className="px-3 py-2.5 font-medium">Contraparte</th>
                  <th scope="col" className="px-3 py-2.5 font-medium">Data</th>
                  <th scope="col" className="px-3 py-2.5 font-medium">Status</th>
                  <th
                    scope="col"
                    aria-sort={sortDirection}
                    className="px-3 py-2.5 text-right font-medium"
                  >
                    <button
                      type="button"
                      onClick={toggleSortDirection}
                      className="inline-flex min-h-8 items-center gap-1 rounded px-2 font-medium text-foreground focus-visible:outline-2 focus-visible:outline-ring"
                    >
                      Valor ({sortDirection === "ascending" ? "↑" : "↓"})
                    </button>
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {viewState.visibleItems.map((tx) => (
                  <tr key={tx.id} className="hover:bg-muted/40">
                    <td className="px-3 py-2.5 text-center">
                      <input
                        type="checkbox"
                        aria-label={`Selecionar liquidação ${tx.referenceCode}`}
                        checked={selectedIds.has(tx.id)}
                        onChange={() => toggleRowSelection(tx.id)}
                        className="h-4 w-4 rounded border-border focus-visible:outline-2 focus-visible:outline-ring"
                      />
                    </td>
                    <td className="px-3 py-2.5 font-mono tabular-nums">{tx.referenceCode}</td>
                    <td className="max-w-xs truncate px-3 py-2.5" title={tx.counterpartyName}>
                      {tx.counterpartyName}
                    </td>
                    <td className="px-3 py-2.5 font-mono tabular-nums text-muted-foreground">
                      {tx.settledAtIso}
                    </td>
                    <td className="px-3 py-2.5">
                      <span className="inline-flex items-center rounded-md border border-border px-2 py-0.5 text-xs font-medium">
                        {tx.status === "settled"
                          ? "✓ Liquidada"
                          : tx.status === "reversed"
                            ? "↺ Estornada"
                            : "⏳ Pendente"}
                      </span>
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono font-semibold tabular-nums">
                      {formatMoneyBRL(tx.amountCents)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        ) : null}
      </main>

      {/* Modal <dialog> Nativo com Confirmação Digitada (STRIDE Repudiation Defense) */}
      <dialog
        ref={dialogRef}
        aria-labelledby="reverse-dialog-title"
        className="w-full max-w-md rounded-xl border border-border bg-card p-6 text-foreground"
      >
        <h2 id="reverse-dialog-title" className="text-base font-semibold">
          Confirmar estorno irreversível de {selectedIds.size} liquidações?
        </h2>
        <p className="mt-2 text-xs text-muted-foreground">
          Esta operação gera lançamentos compensatórios auditáveis com chave de idempotência.
        </p>

        <form onSubmit={handleConfirmReverse} className="mt-4 space-y-4">
          <div className="flex flex-col gap-1.5">
            <label htmlFor="type-to-confirm-input" className="text-xs font-medium text-foreground">
              Digite ESTORNAR em maiúsculas para habilitar a confirmação
            </label>
            <input
              id="type-to-confirm-input"
              type="text"
              autoComplete="off"
              value={confirmPhrase}
              onChange={(e) => setConfirmPhrase(e.target.value)}
              className="h-9 rounded-lg border border-border bg-background px-3 font-mono text-xs text-foreground focus-visible:outline-2 focus-visible:outline-ring"
            />
          </div>

          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={closeReverseDialog}
              className="min-h-9 rounded-lg border border-border bg-background px-4 text-xs font-semibold text-foreground focus-visible:outline-2 focus-visible:outline-ring"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={confirmPhrase !== "ESTORNAR" || isReversing}
              className="min-h-9 w-40 rounded-lg bg-destructive px-4 text-xs font-semibold text-destructive-foreground disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-ring"
            >
              {isReversing ? "Estornando..." : "Estornar liquidações"}
            </button>
          </div>
        </form>
      </dialog>
    </div>
  );
}
