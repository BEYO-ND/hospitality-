import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { listKitchenTickets, markTicketLinePrepared, requestIdOf } from "../api";
import { PageHeader } from "../components/layout/page";
import { ErrorState } from "../components/feedback/error-state";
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
  const minutes = Math.floor(seconds / 60);
  return `${minutes}:${String(seconds % 60).padStart(2, "0")}`;
}

/** Kitchen Display: live tickets, oldest first, with per-line preparation. */
export function Kitchen({ token }: Props) {
  const queryClient = useQueryClient();
  const [station, setStation] = useState("");
  const tickets = useQuery({
    queryKey: ["kitchen-tickets", station],
    queryFn: () => listKitchenTickets(token, station.trim() || undefined),
    refetchInterval: 10_000,
  });
  const prepared = useMutation({
    mutationFn: ({ lineId, quantity }: { lineId: string; quantity: string }) =>
      markTicketLinePrepared(token, lineId, quantity),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["kitchen-tickets"] }),
    onError: (error: Error) => toast(error.message, "error"),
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

      {tickets.error ? (
        <ErrorState
          message={tickets.error.message}
          onRetry={() => void tickets.refetch()}
          requestId={requestIdOf(tickets.error)}
        />
      ) : tickets.isLoading ? (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 3 }).map((_, index) => (
            <Skeleton key={index} className="h-40" />
          ))}
        </div>
      ) : (tickets.data ?? []).length === 0 ? (
        <EmptyState
          title={t("kitchen.empty")}
          description={t("kitchen.emptyDesc")}
          action={
            <Button variant="secondary" onClick={() => { window.location.hash = "restaurant"; }}>
              {t("kitchen.newOrder")}
            </Button>
          }
        />
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {(tickets.data ?? []).map((ticket) => (
            <article
              key={ticket.id}
              className="grid content-start gap-2 rounded-card border border-line bg-surface p-3 shadow-card"
            >
              <header className="flex items-center justify-between gap-2">
                <strong className="font-mono text-sm">#{ticket.order_number}</strong>
                <StatusBadge status={ticket.status} />
                <span
                  className={
                    ticket.age_seconds >= 600
                      ? "text-xs font-semibold tabular-nums text-danger"
                      : "text-xs tabular-nums text-muted"
                  }
                >
                  {formatAge(ticket.age_seconds)}
                </span>
              </header>
              <p className="text-xs uppercase tracking-wide text-muted">{ticket.station}</p>
              <ul className="grid gap-1.5">
                {ticket.lines.map((line) => {
                  const done = Number(line.prepared_quantity) >= Number(line.quantity);
                  return (
                    <li key={line.id} className="flex items-center justify-between gap-2 text-sm">
                      <span>
                        {Number(line.quantity)} × {line.description}
                      </span>
                      {done ? (
                        <Badge variant="muted">{t("kitchen.done")}</Badge>
                      ) : (
                        <Button
                          variant="secondary"
                          className="h-9"
                          disabled={prepared.isPending}
                          onClick={() => prepared.mutate({ lineId: line.id, quantity: line.quantity })}
                        >
                          {t("kitchen.ready")}
                        </Button>
                      )}
                    </li>
                  );
                })}
              </ul>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
