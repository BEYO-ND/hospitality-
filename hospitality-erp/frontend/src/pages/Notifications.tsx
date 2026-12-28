import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Send } from "lucide-react";
import { useState } from "react";
import {
  createNotificationTemplate,
  deliverNotification,
  listNotificationTemplates,
  listNotifications,
  listOutboxEvents,
  markNotificationRead,
  retryOutboxEvent,
  sendNotification,
  undoOutboxRetry,
  type NotificationInboxRow,
  type OutboxEventRow,
} from "../api";
import { Badge, StatusBadge } from "../components/ui/badge";
import { PageHeader, Section } from "../components/layout/page";
import { DataTable } from "../components/ui/data-table";
import { Button } from "../components/ui/button";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { Select } from "../components/ui/select";
import { Textarea } from "../components/ui/textarea";
import { toast } from "../components/ui/toast";
import { ErrorState } from "../components/feedback/error-state";
import { InlineError } from "../components/feedback/inline-error";
import { errorMessage } from "../lib/error-copy";
import { formatDateTime, humanizeCode } from "../lib/format";
import { t } from "../i18n/messages";
import { scrollToSection } from "../lib/scroll-to-section";
import { todayIso } from "../lib/dates";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";

type TemplateRow = Awaited<ReturnType<typeof listNotificationTemplates>>[number];

interface Props {
  token: string;
}

const emptyTemplate = { code: "", name: "", channel: "email", subject_template: "", body_template: "" };

export function Notifications({ token }: Props) {
  const queryClient = useQueryClient();
  const [templateForm, setTemplateForm] = useState(emptyTemplate);
  const [sendForm, setSendForm] = useState({ template_id: "", recipient_code: "" });
  const [undoableEvent, setUndoableEvent] = useState<string | null>(null);

  useUnsavedChanges(
    !!(templateForm.code || templateForm.name || templateForm.subject_template || templateForm.body_template || templateForm.channel !== "email") ||
    !!(sendForm.template_id || sendForm.recipient_code),
  );

  const templates = useQuery({
    queryKey: ["notification-templates"],
    queryFn: () => listNotificationTemplates(token),
  });
  const inbox = useQuery({ queryKey: ["notifications"], queryFn: () => listNotifications(token) });
  const outbox = useQuery({ queryKey: ["outbox"], queryFn: () => listOutboxEvents(token) });

  const createTemplate = useMutation({
    mutationFn: () => createNotificationTemplate(token, templateForm),
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: ["notification-templates"] });
      const previous = queryClient.getQueryData<TemplateRow[]>(["notification-templates"]);
      const tempId = `pending-${Date.now()}`;
      queryClient.setQueryData<TemplateRow[]>(["notification-templates"], (rows = []) => [
        {
          id: tempId,
          code: templateForm.code || "...",
          name: templateForm.name || "New template",
          channel: templateForm.channel,
          is_active: true,
        } as TemplateRow,
        ...rows,
      ]);
      return { previous };
    },
    onError: (error: Error, _variables: void, context: { previous?: TemplateRow[] } | undefined) => {
      if (context?.previous) {
        queryClient.setQueryData(["notification-templates"], context.previous);
      }
      toast(error.message, "error");
    },
    onSuccess: () => {
      setTemplateForm(emptyTemplate);
      toast(t("notifications.templateCreated"), "success");
    },
    onSettled: () => void queryClient.invalidateQueries({ queryKey: ["notification-templates"] }),
  });

  const send = useMutation({
    mutationFn: () => sendNotification(token, sendForm),
    onSuccess: () => {
      setSendForm({ template_id: "", recipient_code: "" });
      toast(t("notifications.queued"), "success");
      void queryClient.invalidateQueries({ queryKey: ["notifications"] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  const markRead = useMutation({
    mutationFn: (notificationId: string) => markNotificationRead(token, notificationId),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["notifications"] }),
    onError: (error: Error) => toast(error.message, "error"),
  });

  const deliver = useMutation({
    mutationFn: (notificationId: string) => deliverNotification(token, notificationId),
    onSuccess: (data) => {
      toast(t("notifications.delivery", { status: data.status }), "success");
      void queryClient.invalidateQueries({ queryKey: ["notifications"] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  const bulkMarkRead = useMutation({
    mutationFn: async (ids: string[]) => {
      for (const id of ids) {
        await markNotificationRead(token, id);
      }
    },
    onSuccess: () => {
      toast(t("notifications.bulkDone"), "success");
      void queryClient.invalidateQueries({ queryKey: ["notifications"] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  const bulkRetry = useMutation({
    mutationFn: async (eventIds: string[]) => {
      for (const id of eventIds) {
        await retryOutboxEvent(token, id);
      }
    },
    onSuccess: () => {
      toast(t("notifications.bulkDone"), "success");
      void queryClient.invalidateQueries({ queryKey: ["outbox"] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  const retryEvent = useMutation({
    mutationFn: (eventId: string) => retryOutboxEvent(token, eventId),
    onSuccess: (data) => {
      setUndoableEvent(data.event_id);
      toast(t("notifications.retryQueued"), "success");
      void queryClient.invalidateQueries({ queryKey: ["outbox"] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  const undoRetry = useMutation({
    mutationFn: (eventId: string) => undoOutboxRetry(token, eventId),
    onSuccess: () => {
      setUndoableEvent(null);
      toast(t("notifications.retryUndone"), "info");
      void queryClient.invalidateQueries({ queryKey: ["outbox"] });
    },
    onError: (error: Error) => {
      setUndoableEvent(null);
      toast(error.message, "error");
    },
  });

  return (
    <div className="grid gap-6">
      <PageHeader title={t("notifications.title")} subtitle={t("notifications.subtitle")} />

      <Section title={t("notifications.templates")}>
        {templates.error ? (
          <ErrorState
            message={errorMessage(templates.error)}
            onRetry={() => void templates.refetch()}
          />
        ) : (
            <DataTable
              storageKey="notifications-templates"
              caption={t("notifications.captionTemplates")}
              columns={[
                {
                  key: "code",
                  header: t("notifications.code"),
                  sortable: true,
                  render: (row) => <span className="font-mono">{row.code}</span>,
                },
                { key: "name", header: t("notifications.name"), sortable: true },
                { key: "channel", header: t("notifications.channel"), sortable: true },
                {
                  key: "is_active",
                  header: "Status",
                  render: (row) => <StatusBadge status={row.is_active ? "active" : "inactive"} />,
                },
              ]}
              rows={templates.data ?? []}
              rowKey={(row) => row.id}
              loading={templates.isLoading}
              searchable
              emptyTitle={t("notifications.emptyTemplates")}
              emptyDescription={t("notifications.emptyTemplatesDesc")}
              emptyAction={
                <Button variant="secondary" onClick={() => scrollToSection("new-template")}>
                  {t("notifications.createTemplate")}
                </Button>
              }
            />
        )}
      </Section>

      <Section title={t("notifications.newTemplate")}>
        <div id="new-template" className="grid max-w-2xl gap-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label={t("notifications.code")}>
              <Input
                placeholder={t("notifications.code")}
                value={templateForm.code}
                onChange={(e) => setTemplateForm({ ...templateForm, code: e.target.value })}
              />
            </Field>
            <Field label={t("notifications.name")}>
              <Input
                placeholder={t("notifications.name")}
                value={templateForm.name}
                onChange={(e) => setTemplateForm({ ...templateForm, name: e.target.value })}
              />
            </Field>
            <Field label={t("notifications.channel")}>
              <Select
                value={templateForm.channel}
                onChange={(e) => setTemplateForm({ ...templateForm, channel: e.target.value })}
              >
                <option value="email">Email</option>
                <option value="sms">SMS</option>
              </Select>
            </Field>
            <Field label={t("notifications.subjectTemplate")}>
              <Input
                placeholder={t("notifications.subjectTemplate")}
                value={templateForm.subject_template}
                onChange={(e) => setTemplateForm({ ...templateForm, subject_template: e.target.value })}
              />
            </Field>
            <div className="sm:col-span-2">
              <Field label={t("notifications.bodyTemplate")}>
                <Textarea
                  placeholder={t("notifications.bodyTemplate")}
                  rows={3}
                  value={templateForm.body_template}
                  onChange={(e) => setTemplateForm({ ...templateForm, body_template: e.target.value })}
                />
              </Field>
            </div>
          </div>
          <InlineError error={createTemplate.error} />
          <Button className="w-40" disabled={createTemplate.isPending} onClick={() => createTemplate.mutate()}>
            {t("notifications.createTemplate")}
          </Button>
        </div>
      </Section>

      <Section title={t("notifications.sendSection")}>
        <div id="send-notification" className="grid max-w-2xl gap-3">
          <Field label={t("notifications.template")}>
            <Select
              value={sendForm.template_id}
              onChange={(e) => setSendForm({ ...sendForm, template_id: e.target.value })}
              disabled={!!templates.error || (templates.data ?? []).length === 0}
            >
              <option value="">
                {templates.error
                  ? "Templates unavailable"
                  : (templates.data ?? []).length === 0
                    ? "No templates available"
                    : t("notifications.selectTemplate")}
              </option>
              {(templates.data ?? []).map((row) => (
                <option key={row.id} value={row.id}>
                  {row.name} ({row.channel})
                </option>
              ))}
            </Select>
            {templates.error ? (
              <InlineError error={templates.error} onRetry={() => void templates.refetch()} />
            ) : (
              (templates.data ?? []).length === 0 && (
                <span className="text-xs text-muted">Create a notification template first.</span>
              )
            )}
          </Field>
          <Field label={t("notifications.recipientCode")}>
            <Input
              placeholder={t("notifications.recipientCode")}
              value={sendForm.recipient_code}
              onChange={(e) => setSendForm({ ...sendForm, recipient_code: e.target.value })}
            />
          </Field>
          <InlineError error={send.error} />
          <Button
            className="w-32"
            disabled={send.isPending || !sendForm.template_id || !sendForm.recipient_code}
            onClick={() => send.mutate()}
          >
            <Send size={14} aria-hidden="true" />
            {t("notifications.send")}
          </Button>
        </div>
      </Section>

      <Section title={t("notifications.inbox")}>
        {inbox.error ? (
          <ErrorState message={errorMessage(inbox.error)} onRetry={() => void inbox.refetch()} />
        ) : (
          <DataTable<NotificationInboxRow>
            storageKey="notifications-inbox"
            caption={t("notifications.captionInbox")}
            columns={[
              { key: "recipient_code", header: t("notifications.recipient"), sortable: true },
              { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
              {
                key: "read_at",
                header: t("notifications.read"),
                render: (row) =>
                  row.read_at ? (
                    <Badge variant="muted">{t("notifications.readBadge")}</Badge>
                  ) : (
                    <Badge variant="warning">{t("notifications.unreadBadge")}</Badge>
                  ),
              },
              {
                key: "created_at",
                header: t("notifications.created"),
                sortable: true,
                render: (row) => <span className="whitespace-nowrap text-sm text-muted">{formatDateTime(row.created_at)}</span>,
              },
              {
                key: "deliver",
                header: t("notifications.action"),
                render: (row) => (
                  <span className="flex items-center gap-1">
                    {!row.read_at && (
                      <Button variant="ghost" disabled={markRead.isPending} onClick={() => markRead.mutate(row.id)}>
                        {t("notifications.markRead")}
                      </Button>
                    )}
                    {(row.status === "queued" || row.status === "failed") && (
                      <Button variant="ghost" disabled={deliver.isPending} onClick={() => deliver.mutate(row.id)}>
                        {t("notifications.deliver")}
                      </Button>
                    )}
                  </span>
                ),
              },
            ]}
            rows={inbox.data ?? []}
            rowKey={(row) => row.id}
            loading={inbox.isLoading}
            searchable
            selectable
            bulkActions={(rows, clear) => {
              const unread = rows.filter((row) => !row.read_at);
              return (
                <Button
                  variant="secondary"
                  disabled={unread.length === 0 || bulkMarkRead.isPending}
                  onClick={() =>
                    bulkMarkRead.mutate(
                      unread.map((row) => row.id),
                      { onSuccess: clear },
                    )
                  }
                >
                  {t("notifications.markReadCount", { count: unread.length })}
                </Button>
              );
            }}
            emptyTitle={t("notifications.emptyInbox")}
            emptyDescription={t("notifications.emptyInboxDesc")}
            emptyAction={
              <Button variant="secondary" onClick={() => scrollToSection("send-notification")}>
                {t("notifications.send")}
              </Button>
            }
          />
        )}
      </Section>

      <Section title={t("notifications.outbox")}>
        {undoableEvent && (
          <div className="mb-3 flex flex-wrap items-center justify-between gap-3 rounded-card border border-line bg-surface px-4 py-3 text-sm">
            <span>{t("notifications.retryQueued")}</span>
            <Button variant="ghost" disabled={undoRetry.isPending} onClick={() => undoRetry.mutate(undoableEvent)}>
              {t("notifications.undoRetry")}
            </Button>
          </div>
        )}
        <InlineError error={undoRetry.error} />
        {outbox.error ? (
          <ErrorState message={errorMessage(outbox.error)} onRetry={() => void outbox.refetch()} />
        ) : (
          <DataTable<OutboxEventRow>
            storageKey="notifications-outbox"
            caption={t("notifications.captionOutbox")}
            columns={[
              {
                key: "event_type",
                header: t("notifications.eventType"),
                sortable: true,
                render: (row) => <span>{humanizeCode(row.event_type)}</span>,
              },
              { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
              { key: "attempts", header: t("notifications.attempts"), sortable: true },
              {
                key: "occurred_at",
                header: t("notifications.occurredAt"),
                sortable: true,
                render: (row) => <span className="whitespace-nowrap text-sm text-muted">{formatDateTime(row.occurred_at)}</span>,
              },
              {
                key: "dead_letter_reason",
                header: t("notifications.reason"),
                render: (row) =>
                  row.dead_letter_reason ? (
                    <span
                      className="line-clamp-2 block max-w-xs break-words text-xs text-muted"
                      title={row.dead_letter_reason}
                    >
                      {row.dead_letter_reason}
                    </span>
                  ) : (
                    "—"
                  ),
              },
              {
                key: "action",
                header: t("notifications.action"),
                render: (row) =>
                  row.status === "failed" || row.status === "dead_letter" ? (
                    <Button
                      variant="ghost"
                      disabled={retryEvent.isPending}
                      onClick={() => retryEvent.mutate(row.event_id)}
                    >
                      {t("notifications.retry")}
                    </Button>
                  ) : null,
              },
            ]}
            rows={outbox.data ?? []}
            rowKey={(row) => row.event_id}
            loading={outbox.isLoading}
            searchable
            filters={[
              {
                key: "status",
                label: t("common.status"),
                options: [
                  { value: "pending", label: "pending" },
                  { value: "failed", label: "failed" },
                  { value: "dead_letter", label: "dead letter" },
                  {
                    value: "attention",
                    label: t("notifications.filterAttention"),
                    match: (row) => row.status === "failed" || row.status === "dead_letter",
                  },
                  {
                    value: "today",
                    label: t("reservations.filterToday"),
                    match: (row) => row.occurred_at.slice(0, 10) === todayIso(),
                  },
                ],
              },
            ]}
            selectable
            bulkActions={(rows, clear) => {
              const retryable = rows.filter((row) => row.status === "failed" || row.status === "dead_letter");
              return (
                <Button
                  variant="secondary"
                  disabled={retryable.length === 0 || bulkRetry.isPending}
                  onClick={() =>
                    bulkRetry.mutate(
                      retryable.map((row) => row.event_id),
                      { onSuccess: clear },
                    )
                  }
                >
                  {t("notifications.retryCount", { count: retryable.length })}
                </Button>
              );
            }}
            emptyTitle={t("notifications.emptyOutbox")}
            emptyDescription={t("notifications.emptyOutboxDesc")}
          />
        )}
      </Section>
    </div>
  );
}
