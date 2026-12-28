import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { listNotifications, markNotificationRead } from "../../api";
import { ICON } from "../../lib/icons";
import { formatDateTime } from "../../lib/format";
import { cn } from "../../lib/utils";
import { t } from "../../i18n/messages";
import { InlineError } from "../feedback/inline-error";
import { StatusBadge } from "../ui/badge";
import { Button } from "../ui/button";
import { Skeleton } from "../ui/skeleton";

interface Props {
  token: string;
  onViewAll: () => void;
}

/** Top-bar notification inbox with an unread badge. */
export function NotificationInbox({ token, onViewAll }: Props) {
  const queryClient = useQueryClient();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const inbox = useQuery({ queryKey: ["notifications"], queryFn: () => listNotifications(token, 20) });
  const rows = inbox.data ?? [];
  const unread = rows.filter((row) => !row.read_at);
  const markRead = useMutation({
    mutationFn: (ids: string[]) => Promise.all(ids.map((id) => markNotificationRead(token, id))),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["notifications"] }),
  });

  useEffect(() => {
    if (!open) {
      return;
    }
    function onPointerDown(event: MouseEvent) {
      if (ref.current && !ref.current.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  return (
    <div ref={ref} className="relative">
      <Button
        variant="secondary"
        aria-label={unread.length > 0 ? t("inbox.unread", { count: unread.length }) : t("inbox.label")}
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen((value) => !value)}
        className="relative"
      >
        <Bell size={ICON.md} aria-hidden="true" />
        {unread.length > 0 && (
          <span
            aria-hidden="true"
            className="absolute -right-1 -top-1 grid h-5 min-w-5 place-items-center rounded-full bg-accent px-1 text-xs font-bold leading-none text-deep ring-2 ring-surface"
          >
            {unread.length}
          </span>
        )}
      </Button>
      {open && (
        <div
          role="region"
          aria-label={t("inbox.title")}
          className="absolute right-0 z-20 mt-2 w-[min(20rem,calc(100vw-1.5rem))] origin-top-right animate-scale-in rounded-card motion-reduce:animate-none border border-line bg-surface p-2 text-sm shadow-overlay"
        >
          <div className="flex items-center justify-between gap-2 px-2 py-1">
            <p className="text-xs font-semibold uppercase tracking-[0.14em] text-muted">{t("inbox.title")}</p>
            {unread.length > 0 && (
              <button
                type="button"
                className="min-h-10 rounded-control px-2 text-xs font-medium text-brand-strong hover:bg-brand-soft/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
                disabled={markRead.isPending}
                onClick={() => markRead.mutate(unread.map((row) => row.id))}
              >
                {t("inbox.markAllRead")}
              </button>
            )}
          </div>
          {inbox.isLoading ? (
            <div className="grid gap-1.5 p-2">
              <Skeleton className="h-9" />
              <Skeleton className="h-9" />
            </div>
          ) : inbox.error ? (
            <InlineError error={inbox.error} onRetry={() => void inbox.refetch()} className="p-3" />
          ) : rows.length === 0 ? (
            <div className="grid justify-items-center gap-1 px-3 py-6 text-center">
              <span className="grid h-9 w-9 place-items-center rounded-full bg-brand-soft text-brand-strong">
                <Bell size={ICON.md} aria-hidden="true" />
              </span>
              <p className="text-sm font-medium text-ink">{t("inbox.empty")}</p>
              <p className="text-xs text-muted">{t("inbox.emptyDescription")}</p>
            </div>
          ) : (
            <ul className="max-h-72 overflow-y-auto">
              {rows.slice(0, 6).map((row) => {
                const content = (
                  <>
                    <span className="min-w-0">
                      <span className={cn("block truncate text-xs text-ink", !row.read_at ? "font-semibold" : "font-medium")}>
                        {row.recipient_code}
                      </span>
                      <span className="block text-xs text-muted">{formatDateTime(row.created_at)}</span>
                    </span>
                    <span className="flex shrink-0 items-center gap-1.5">
                      {!row.read_at && <span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-accent" />}
                      <StatusBadge status={row.status} />
                    </span>
                  </>
                );
                return (
                  <li key={row.id} className={cn("rounded-control", !row.read_at && "bg-brand-soft/35")}>
                    {row.read_at ? (
                      <div className="flex items-center justify-between gap-2 px-2 py-2">{content}</div>
                    ) : (
                      <button
                        type="button"
                        disabled={markRead.isPending}
                        onClick={() => markRead.mutate([row.id])}
                        aria-label={`${t("inbox.markRead")}: ${row.recipient_code}`}
                        className="flex w-full items-center justify-between gap-2 rounded-control px-2 py-2 text-left transition-colors hover:bg-brand-soft/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand disabled:opacity-60"
                      >
                        {content}
                      </button>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
          <Button
            variant="secondary"
            className="mt-1 w-full"
            onClick={() => {
              setOpen(false);
              onViewAll();
            }}
          >
            {t("inbox.viewAll")}
          </Button>
        </div>
      )}
    </div>
  );
}
