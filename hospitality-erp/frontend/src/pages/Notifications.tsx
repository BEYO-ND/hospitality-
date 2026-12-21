import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Send } from "lucide-react";
import { useState } from "react";
import {
  createNotificationTemplate,
  deliverNotification,
  listNotificationTemplates,
  listNotifications,
  markNotificationRead,
  sendNotification,
  type NotificationInboxRow,
} from "../api";
import { Badge } from "../components/ui/badge";
import { PageHeader, Section } from "../components/layout/page";
import { DataTable } from "../components/ui/data-table";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Select } from "../components/ui/select";
import { StatusBadge } from "../components/ui/badge";
import { Textarea } from "../components/ui/textarea";
import { toast } from "../components/ui/toast";
import { t } from "../i18n/messages";

type TemplateRow = Awaited<ReturnType<typeof listNotificationTemplates>>[number];

interface Props {
  token: string;
}

const emptyTemplate = { code: "", name: "", channel: "email", subject_template: "", body_template: "" };

export function Notifications({ token }: Props) {
  const queryClient = useQueryClient();
  const [templateForm, setTemplateForm] = useState(emptyTemplate);
  const [sendForm, setSendForm] = useState({ template_id: "", recipient_code: "" });

  const templates = useQuery({
    queryKey: ["notification-templates"],
    queryFn: () => listNotificationTemplates(token),
  });
  const inbox = useQuery({ queryKey: ["notifications"], queryFn: () => listNotifications(token) });

  const createTemplate = useMutation({
    mutationFn: () => createNotificationTemplate(token, templateForm),
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: ["notification-templates"] });
      const previous = queryClient.getQueryData<TemplateRow[]>(["notification-templates"]);
      const tempId = `pending-${Date.now()}`;
      queryClient.setQueryData<TemplateRow[]>(["notification-templates"], (rows = []) => [
        { id: tempId, code: templateForm.code || "...", name: templateForm.name || "New template", channel: templateForm.channel, is_active: true } as TemplateRow,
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

  return (
    <div className="grid gap-6">
      <PageHeader title={t("notifications.title")} subtitle={t("notifications.subtitle")} />

      <Section title={t("notifications.templates")}>
        <DataTable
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
        />
      </Section>

      <Section title={t("notifications.newTemplate")}>
        <div className="grid max-w-xl gap-3">
          <Input
            placeholder={t("notifications.code")}
            value={templateForm.code}
            onChange={(e) => setTemplateForm({ ...templateForm, code: e.target.value })}
          />
          <Input
            placeholder={t("notifications.name")}
            value={templateForm.name}
            onChange={(e) => setTemplateForm({ ...templateForm, name: e.target.value })}
          />
          <label className="grid gap-1 text-sm font-medium">
            Channel
            <Select
              value={templateForm.channel}
              onChange={(e) => setTemplateForm({ ...templateForm, channel: e.target.value })}
            >
              <option value="email">email</option>
              <option value="sms">sms</option>
            </Select>
          </label>
          <Input
            placeholder={t("notifications.subjectTemplate")}
            value={templateForm.subject_template}
            onChange={(e) => setTemplateForm({ ...templateForm, subject_template: e.target.value })}
          />
          <Textarea
            placeholder={t("notifications.bodyTemplate")}
            rows={3}
            value={templateForm.body_template}
            onChange={(e) => setTemplateForm({ ...templateForm, body_template: e.target.value })}
          />
          <Button className="w-40" disabled={createTemplate.isPending} onClick={() => createTemplate.mutate()}>
            {t("notifications.createTemplate")}
          </Button>
        </div>
      </Section>

      <Section title={t("notifications.sendSection")}>
        <div className="grid max-w-xl gap-3">
          <label className="grid gap-1 text-sm font-medium">
            {t("notifications.template")}
            <Select
              value={sendForm.template_id}
              onChange={(e) => setSendForm({ ...sendForm, template_id: e.target.value })}
            >
              <option value="">{t("notifications.selectTemplate")}</option>
              {(templates.data ?? []).map((row) => (
                <option key={row.id} value={row.id}>
                  {row.name} ({row.channel})
                </option>
              ))}
            </Select>
          </label>
          <Input
            placeholder={t("notifications.recipientCode")}
            value={sendForm.recipient_code}
            onChange={(e) => setSendForm({ ...sendForm, recipient_code: e.target.value })}
          />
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
        <DataTable<NotificationInboxRow>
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
            { key: "created_at", header: t("notifications.created"), sortable: true },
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
          emptyTitle={t("notifications.emptyInbox")}
          emptyDescription={t("notifications.emptyInboxDesc")}
        />
      </Section>
    </div>
  );
}
