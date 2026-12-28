import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { listKitchenTickets, markTicketLinePrepared, requestIdOf } from "../api";
import { PageHeader } from "../components/layout/page";
import { ErrorState } from "../components/feedback/error-state";
import { InlineError } from "../components/feedback/inline-error";
import { EmptyState } from "../components/feedback/empty-state";
import { Badge, StatusBadge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Skeleton } from "../components/ui/skeleton";
import { toast } from "../components/ui/toast";
import { t } from "../i18n/messages";

interface Props {
  token: string;
}

function formatAge(seconds: number): string {
  if (seconds < 60) return "<1m";
  const minutes = Math.floor(seconds / 60);
  return `${minutes}m ${String(seconds % 60).padStart(2, "0")}s`;
}

/** Kitchen Display: live tickets, oldest first, with per-line preparation. */
export function Kitchen({ token }: Props) {
  const queryClient = useQueryClient();
  const [station, setStation] = useState("");
  const [debouncedStation, setDebouncedStation] = useState("");
  const [pendingLineId, setPendingLineId] = useState<string | null>(null);

  useEffect(() => {
    const timer = window.setTimeout(() => setDebouncedStation(station.trim()), 300);
    return () => window.clearTimeout(timer);
  }, [station]);

  const tickets = useQuery({
    queryKey: ["kitchen-tickets", debouncedStation],
    queryFn: () => listKitchenTickets(token, debouncedStation || undefined),
    refetchInterval: 10_000,
    placeholderData: keepPreviousData,
  });
  const prepared = useMutation({
    mutationFn: ({ lineId, quantity }: { lineId: string; quantity: string }) =>
      markTicketLinePrepared(token, lineId, quantity),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["kitchen-tickets"] }),
    onError: (error: Error) => toast(error.message, "error"),
    onSettled: () => setPendingLineId(null),
  });

  return (
    <div className="grid gap-4">
      <PageHeader
        title={t("kitchen.title")}
        subtitle={t("kitchen.subtitle")}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Input
              aria-label={t("kitchen.station")}
              placeholder={t("kitchen.station")}
              className="w-40"
              value={station}
              onChange={(event) => setStation(event.target.value)}
            />
            <Button variant="secondary" onClick={() => { window.location.hash = "restaurant"; }}>
              {t("kitchen.newOrder")}
            </Button>
          </div>
        }
      />

      {tickets.error && !tickets.data ? (
        <ErrorState
          message={tickets.error.message}
          onRetry={() => void tickets.refetch()}
          requestId={requestIdOf(tickets.error)}
        />
      ) : tickets.isLoading && !tickets.data ? (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 3 }).map((_, index) => (
            <Skeleton key={index} className="h-40" />
          ))}
        </div>
      ) : (
        <div className="grid gap-3">
          {tickets.error && (
            <InlineError error={tickets.error} onRetry={() => void tickets.refetch()} />
          )}
          {(tickets.data ?? []).length === 0 ? (
            !tickets.error && (
              <EmptyState
                title={t("kitchen.empty")}
                description={t("kitchen.emptyDesc")}
                action={
                  <Button variant="secondary" onClick={() => { window.location.hash = "restaurant"; }}>
                    {t("kitchen.newOrder")}
                  </Button>
                }
              />
            )
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
              {(tickets.data ?? []).map((ticket) => (
                <article
                  key={ticket.id}
                  className="grid content-start gap-2 rounded-card border border-line bg-surface p-3 shadow-card"
                >
                  <header className="flex flex-wrap items-center justify-between gap-2">
                    <strong className="font-mono text-sm">#{ticket.order_number}</strong>
                    <div className="flex items-center gap-2">
                      <StatusBadge status={ticket.status} />
                      <span
                        className={
                          ticket.age_seconds >= 600
                            ? "text-xs font-semibold tabular-nums text-danger"
                            : "text-xs tabular-nums text-muted"
                        }
                        title={`${ticket.age_seconds} seconds`}
                      >
                        {formatAge(ticket.age_seconds)}
                      </span>
                    </div>
                  </header>
                  <p className="text-xs capitalize tracking-wide text-muted">
                    {ticket.station.replaceAll("_", " ")}
                  </p>
                  <ul className="grid gap-1.5">
                    {ticket.lines.map((line) => {
                      const done = Number(line.prepared_quantity) >= Number(line.quantity);
                      return (
                        <li key={line.id} className="flex min-h-11 items-center justify-between gap-2 text-sm">
                          <span>
                            {Number(line.quantity)} × {line.description}
                          </span>
                          <span className="flex min-h-11 shrink-0 items-center justify-end">
                            {done ? (
                              <Badge variant="muted">{t("kitchen.done")}</Badge>
                            ) : (
                              <Button
                                variant="secondary"
                                className="min-h-10 px-4"
                                disabled={pendingLineId === line.id}
                                onClick={() => {
                                  setPendingLineId(line.id);
                                  prepared.mutate({ lineId: line.id, quantity: line.quantity });
                                }}
                              >
                                {t("kitchen.ready")}
                              </Button>
                            )}
                          </span>
                        </li>
                      );
                    })}
                  </ul>
                </article>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
