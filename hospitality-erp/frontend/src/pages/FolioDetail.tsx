import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Printer } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { BrandMark } from "../components/layout/brand";
import {
  applyDeposit,
  approveRefund,
  getFolio,
  getPermissions,
  listFolios,
  postFolioPayment,
  processRefund,
  recordFolioDeposit,
  requestFolioRefund,
  requestIdOf,
  voidFolioLine,
  type FolioDepositDetail,
  type FolioDetail,
  type FolioLineDetail,
  type FolioRefundDetail,
} from "../api";
import { EmptyState } from "../components/feedback/empty-state";
import { ErrorState } from "../components/feedback/error-state";
import { InlineError } from "../components/feedback/inline-error";
import { PageHeader, Section } from "../components/layout/page";
import { Badge, StatusBadge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { ConfirmDialog } from "../components/ui/confirm-dialog";
import { Column, DataTable } from "../components/ui/data-table";
import { EntitySelect } from "../components/ui/entity-select";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { Modal } from "../components/ui/modal";
import { Select } from "../components/ui/select";
import { DetailSkeleton } from "../components/ui/skeleton";
import { SubmitButton } from "../components/ui/submit-button";
import { toast } from "../components/ui/toast";
import { CopyText } from "../components/ui/copy-text";
import { t } from "../i18n/messages";
import { formatDateTime, formatMoney, humanizeCode } from "../lib/format";
import { useHashParam } from "../lib/use-hash-route";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";

interface Props {
  token: string;
}

const emptyPayment = { method: "cash", amount: "" };
const emptyDeposit = { method: "cash", amount: "", reference: "" };
const emptyRefund = { source: "", amount: "", reason: "" };

export function FolioDetailPage({ token }: Props) {
  const queryClient = useQueryClient();
  const [folioId, setFolioId] = useHashParam("folio", "");
  const [paymentForm, setPaymentForm] = useState(emptyPayment);
  const [depositForm, setDepositForm] = useState(emptyDeposit);
  const [refundForm, setRefundForm] = useState(emptyRefund);
  const [lineToVoid, setLineToVoid] = useState<FolioLineDetail | null>(null);
  const [depositToApply, setDepositToApply] = useState<FolioDepositDetail | null>(null);
  const [refundDecision, setRefundDecision] = useState<{ refund: FolioRefundDetail; approve: boolean } | null>(null);
  const [refundToProcess, setRefundToProcess] = useState<FolioRefundDetail | null>(null);
  const [financeReference, setFinanceReference] = useState("");
  useUnsavedChanges(
    paymentForm.amount !== "" ||
      depositForm.amount !== "" ||
      depositForm.reference !== "" ||
      refundForm.source !== "" ||
      refundForm.amount !== "" ||
      refundForm.reason !== "" ||
      financeReference !== "" ||
      lineToVoid !== null ||
      depositToApply !== null ||
      refundDecision !== null ||
      refundToProcess !== null,
  );

  const permissions = useQuery({ queryKey: ["permissions"], queryFn: () => getPermissions(token) });
  const can = (code: string) => (permissions.data ?? []).includes(code);

  const folios = useQuery({ queryKey: ["folios"], queryFn: () => listFolios(token) });

  useEffect(() => {
    if (folioId || !folios.data?.length) {
      return;
    }
    const firstOpen = folios.data.find((row) => row.status === "open");
    if (firstOpen) {
      setFolioId(firstOpen.id);
    }
  }, [folios.data, folioId, setFolioId]);

  const folio = useQuery({
    queryKey: ["folio", folioId],
    queryFn: () => getFolio(token, folioId),
    enabled: folioId !== "",
  });

  function refresh(folioKey = folioId) {
    void queryClient.invalidateQueries({ queryKey: ["folios"] });
    if (folioKey) {
      void queryClient.invalidateQueries({ queryKey: ["folio", folioKey] });
    }
  }

  const pay = useMutation({
    mutationFn: (input: { method: string; amount: string }) =>
      postFolioPayment(token, folioId, { ...input, idempotency_key: `ui-${Date.now()}` }),
    onMutate: async (input) => {
      await queryClient.cancelQueries({ queryKey: ["folio", folioId] });
      const previous = queryClient.getQueryData<FolioDetail>(["folio", folioId]);
      if (previous) {
        queryClient.setQueryData<FolioDetail>(["folio", folioId], {
          ...previous,
          balance: (Number(previous.balance) - Number(input.amount || 0)).toFixed(4),
          payments: [
            ...previous.payments,
            {
              id: `pending-${Date.now()}`,
              method: input.method,
              amount: input.amount,
              status: "pending",
              paid_at: new Date().toISOString(),
              reference: null,
              deposit_id: null,
            },
          ],
        });
      }
      return { previous };
    },
    onError: (error, _input, context) => {
      if (context?.previous) {
        queryClient.setQueryData(["folio", folioId], context.previous);
      }
      toast(error.message, "error");
    },
    onSuccess: () => {
      setPaymentForm(emptyPayment);
      toast(t("folio.paymentRecorded"), "success");
    },
    onSettled: () => refresh(),
  });

  const recordDeposit = useMutation({
    mutationFn: (input: { method: string; amount: string; reference?: string }) =>
      recordFolioDeposit(token, folioId, input),
    onSuccess: () => {
      setDepositForm(emptyDeposit);
      toast(t("folio.depositRecorded"), "success");
      refresh();
    },
    onError: (error) => toast(error.message, "error"),
  });

  const applyDepositMutation = useMutation({
    mutationFn: (deposit: FolioDepositDetail) => applyDeposit(token, deposit.id),
    onSuccess: () => {
      setDepositToApply(null);
      toast(t("folio.depositAppliedToast"), "success");
      refresh();
    },
    onError: (error) => {
      setDepositToApply(null);
      toast(error.message, "error");
    },
  });

  const voidLineMutation = useMutation({
    mutationFn: (line: FolioLineDetail) => voidFolioLine(token, folioId, line.id),
    onSuccess: () => {
      setLineToVoid(null);
      toast(t("folio.lineVoided"), "success");
      refresh();
    },
    onError: (error) => {
      setLineToVoid(null);
      toast(error.message, "error");
    },
  });

  const requestRefund = useMutation({
    mutationFn: (body: { payment_id?: string; deposit_id?: string; amount: string; reason: string }) =>
      requestFolioRefund(token, folioId, body),
    onSuccess: () => {
      setRefundForm(emptyRefund);
      toast(t("folio.refundRequested"), "success");
      refresh();
    },
    onError: (error) => toast(error.message, "error"),
  });

  const decideRefund = useMutation({
    mutationFn: (input: { refund: FolioRefundDetail; approve: boolean }) =>
      approveRefund(token, input.refund.id, input.approve),
    onSuccess: (_result, input) => {
      setRefundDecision(null);
      toast(t(input.approve ? "folio.refundApproved" : "folio.refundRejected"), "success");
      refresh();
    },
    onError: (error) => {
      setRefundDecision(null);
      toast(error.message, "error");
    },
  });

  const processRefundMutation = useMutation({
    mutationFn: (input: { refund: FolioRefundDetail; financeReference: string }) =>
      processRefund(token, input.refund.id, input.financeReference),
    onSuccess: () => {
      setRefundToProcess(null);
      setFinanceReference("");
      toast(t("folio.refundProcessed"), "success");
      refresh();
    },
    onError: (error) => toast(error.message, "error"),
  });

  const detail = folio.data;

  const reversedLineIds = useMemo(
    () =>
      new Set(
        (detail?.lines ?? [])
          .map((line) => line.reversal_of_line_id)
          .filter((lineId): lineId is string => Boolean(lineId)),
      ),
    [detail],
  );

  const refundSources = useMemo(() => {
    if (!detail) {
      return [];
    }
    const alreadyRefunded = (paymentId?: string, depositId?: string) =>
      detail.refunds
        .filter((refund) =>
          paymentId ? refund.payment_id === paymentId : depositId ? refund.deposit_id === depositId : false,
        )
        .filter((refund) => refund.status === "approved" || refund.status === "processed")
        .reduce((sum, refund) => sum + Number(refund.amount), 0);

    const rows: { key: string; label: string; description: string; max: number }[] = [];
    for (const payment of detail.payments) {
      if (payment.status !== "captured" || payment.deposit_id) {
        continue;
      }
      const remaining = Number(payment.amount) - alreadyRefunded(payment.id);
      if (remaining > 0) {
        rows.push({
          key: `payment:${payment.id}`,
          label: t("folio.sourcePayment", {
            method: humanizeCode(payment.method),
            amount: formatMoney(payment.amount),
          }),
          description: t("folio.refundable", { amount: formatMoney(remaining) }),
          max: remaining,
        });
      }
    }
    for (const deposit of detail.deposits) {
      if (deposit.status !== "held") {
        continue;
      }
      const remaining = Number(deposit.amount) - alreadyRefunded(undefined, deposit.id);
      if (remaining > 0) {
        rows.push({
          key: `deposit:${deposit.id}`,
          label: t("folio.sourceDeposit", { amount: formatMoney(deposit.amount) }),
          description: t("folio.refundable", { amount: formatMoney(remaining) }),
          max: remaining,
        });
      }
    }
    return rows;
  }, [detail]);

  const selectedRefundSource = refundSources.find((source) => source.key === refundForm.source);
  const refundAmountValue = Number(refundForm.amount);
  let refundAmountError: string | undefined;
  if (refundForm.amount.trim() !== "" && (!Number.isFinite(refundAmountValue) || refundAmountValue <= 0)) {
    refundAmountError = t("folio.invalidAmount");
  } else if (selectedRefundSource && refundAmountValue > selectedRefundSource.max) {
    refundAmountError = t("folio.refundTooHigh", { amount: formatMoney(selectedRefundSource.max) });
  }
  const paymentAmountValid = Number(paymentForm.amount) > 0;
  const depositAmountValid = Number(depositForm.amount) > 0;
  const refundFormValid = Boolean(
    selectedRefundSource && refundForm.reason.trim() !== "" && refundAmountValue > 0 && !refundAmountError,
  );

  const refundSourceLabel = (refund: FolioRefundDetail): string => {
    if (!detail) {
      return "—";
    }
    if (refund.payment_id) {
      const payment = detail.payments.find((row) => row.id === refund.payment_id);
      return payment
        ? t("folio.sourcePayment", { method: humanizeCode(payment.method), amount: formatMoney(payment.amount) })
        : t("folio.payments");
    }
    if (refund.deposit_id) {
      const deposit = detail.deposits.find((row) => row.id === refund.deposit_id);
      return deposit ? t("folio.sourceDeposit", { amount: formatMoney(deposit.amount) }) : t("folio.deposits");
    }
    return "—";
  };

  const lineColumns: Column<FolioLineDetail>[] = [
    { key: "description", header: t("folio.description") },
    {
      key: "line_type",
      header: t("folio.lineType"),
      sortable: true,
      render: (line) => humanizeCode(line.line_type),
    },
    {
      key: "quantity",
      header: t("folio.quantity"),
      render: (line) => <span className="tabular-nums">{Number(line.quantity)}</span>,
    },
    {
      key: "amount",
      header: t("folio.amount"),
      sortable: true,
      render: (line) => <span className="tabular-nums text-ink">{formatMoney(line.amount)}</span>,
    },
    {
      key: "status",
      header: t("common.status"),
      render: (line) => (
        <span className="flex flex-wrap items-center gap-1">
          <StatusBadge status={line.status} />
          {reversedLineIds.has(line.id) ? <Badge variant="muted">{t("folio.reversed")}</Badge> : null}
        </span>
      ),
    },
    {
      key: "created_at",
      header: t("folio.postedAt"),
      render: (line) => formatDateTime(line.created_at),
    },
  ];
  if (detail?.folio.status === "open" && can("guests.folio.void_line")) {
    lineColumns.push({
      key: "actions",
      header: t("common.actions"),
      render: (line) => {
        const reversible = line.status === "active" && line.line_type !== "reversal" && !reversedLineIds.has(line.id);
        if (!reversible) {
          return <span className="text-muted">—</span>;
        }
        return (
          <Button
            variant="ghost"
            className="min-h-10 px-3 text-xs"
            aria-label={t("folio.voidLineAria", { description: line.description })}
            onClick={() => setLineToVoid(line)}
          >
            {t("folio.voidLine")}
          </Button>
        );
      },
    });
  }

  const depositColumns: Column<FolioDepositDetail>[] = [
    {
      key: "amount",
      header: t("folio.amount"),
      sortable: true,
      render: (deposit) => <span className="tabular-nums text-ink">{formatMoney(deposit.amount)}</span>,
    },
    { key: "method", header: t("folio.method"), render: (deposit) => humanizeCode(deposit.method) },
    { key: "status", header: t("common.status"), render: (deposit) => <StatusBadge status={deposit.status} /> },
    { key: "deposit_policy_code", header: t("folio.depositPolicy"), render: (deposit) => deposit.deposit_policy_code },
    {
      key: "received_at",
      header: t("folio.depositReceived"),
      render: (deposit) => formatDateTime(deposit.received_at),
    },
    { key: "reference", header: t("folio.reference"), render: (deposit) => deposit.reference || "—" },
    {
      key: "applied_at",
      header: t("folio.depositApplied"),
      render: (deposit) => (deposit.applied_at ? formatDateTime(deposit.applied_at) : "—"),
    },
  ];
  if (detail?.folio.status === "open" && can("guests.deposit.apply")) {
    depositColumns.push({
      key: "actions",
      header: t("common.actions"),
      render: (deposit) => {
        if (deposit.status !== "held") {
          return <span className="text-muted">—</span>;
        }
        return (
          <Button
            variant="secondary"
            className="min-h-10 px-3 text-xs"
            aria-label={t("folio.depositApplyAria", { amount: formatMoney(deposit.amount) })}
            onClick={() => setDepositToApply(deposit)}
          >
            {t("folio.depositApply")}
          </Button>
        );
      },
    });
  }

  const canDecideRefund = can("guests.refund.approve");
  const canProcessRefund = can("finance.refund.process");
  const refundColumns: Column<FolioRefundDetail>[] = [
    {
      key: "amount",
      header: t("folio.amount"),
      sortable: true,
      render: (refund) => <span className="tabular-nums text-ink">{formatMoney(refund.amount)}</span>,
    },
    { key: "reason", header: t("folio.refundReason") },
    { key: "source", header: t("folio.refundSource"), render: refundSourceLabel },
    { key: "status", header: t("common.status"), render: (refund) => <StatusBadge status={refund.status} /> },
    {
      key: "created_at",
      header: t("folio.requestedAt"),
      render: (refund) => formatDateTime(refund.created_at),
    },
    {
      key: "processed_at",
      header: t("folio.refundProcessedAt"),
      render: (refund) =>
        refund.processed_at
          ? `${formatDateTime(refund.processed_at)}${refund.finance_reference ? ` · ${refund.finance_reference}` : ""}`
          : "—",
    },
  ];
  if (canDecideRefund || canProcessRefund) {
    refundColumns.push({
      key: "actions",
      header: t("common.actions"),
      render: (refund) => {
        if (refund.status === "pending" && canDecideRefund) {
          return (
            <div className="flex flex-wrap gap-1">
              <Button
                variant="secondary"
                className="min-h-10 px-3 text-xs"
                aria-label={t("folio.approveRefundAria", { amount: formatMoney(refund.amount) })}
                onClick={() => setRefundDecision({ refund, approve: true })}
              >
                {t("folio.approve")}
              </Button>
              <Button
                variant="ghost"
                className="min-h-10 px-3 text-xs text-danger"
                aria-label={t("folio.rejectRefundAria", { amount: formatMoney(refund.amount) })}
                onClick={() => setRefundDecision({ refund, approve: false })}
              >
                {t("folio.reject")}
              </Button>
            </div>
          );
        }
        if (refund.status === "approved" && canProcessRefund) {
          return (
            <Button
              variant="secondary"
              className="min-h-10 px-3 text-xs"
              aria-label={t("folio.processRefundAria", { amount: formatMoney(refund.amount) })}
              onClick={() => {
                processRefundMutation.reset();
                setFinanceReference("");
                setRefundToProcess(refund);
              }}
            >
              {t("folio.process")}
            </Button>
          );
        }
        return <span className="text-muted">—</span>;
      },
    });
  }

  return (
    <div className="grid gap-6">
      <PageHeader title={t("folio.title")} subtitle={t("folio.subtitle")} actions={<a href="#reservations" className="inline-flex min-h-11 items-center justify-center rounded-full border border-line bg-surface px-4 py-2 text-[13px] font-semibold text-ink hover:border-brand/40 hover:bg-brand-soft/50">Open Bookings</a>} />

      <Section title={t("folio.select")} actions={detail ? <StatusBadge status={detail.folio.status} /> : null}>
        <div className="rounded-card border border-line bg-canvas/40 p-4">
          {folios.isLoading && (
            <p role="status" className="text-sm text-muted">
              {t("folio.listLoading")}
            </p>
          )}
          {folios.error && <InlineError error={folios.error} onRetry={() => void folios.refetch()} />}
          {folios.data && folios.data.length === 0 && (
            <EmptyState
              title={t("folio.listEmpty")}
              description="No folios yet. Folios are created from booking/check-in workflows."
              action={<a href="#reservations" className="inline-flex min-h-11 items-center justify-center rounded-full border border-line bg-surface px-4 py-2 text-[13px] font-semibold text-ink hover:border-brand/40 hover:bg-brand-soft/50">Go to Bookings</a>}
            />
          )}
          {folios.data && folios.data.length > 0 && (
            <div className="max-w-2xl">
              <EntitySelect
                label={t("folio.select")}
                options={folios.data.map((row) => ({
                  value: row.id,
                  label: `${row.code} · ${row.guest_name}`,
                  description: `${humanizeCode(row.status)} · ${formatMoney(row.balance)}${
                    row.reservation_code ? ` · ${row.reservation_code}` : ""
                  }`,
                }))}
                value={folioId}
                onChange={setFolioId}
                placeholder={t("folio.selectPlaceholder")}
              />
              <p className="mt-2 text-xs text-muted">Select a folio to review charges, payments, deposits, and refunds.</p>
            </div>
          )}
        </div>
      </Section>

      {!folioId && folios.data && folios.data.length > 0 && (
        <p className="text-sm text-muted">{t("folio.noSelection")}</p>
      )}

      {folio.isLoading && <DetailSkeleton rows={3} />}
      {folio.error && (
        <ErrorState
          message={folio.error.message}
          onRetry={() => void folio.refetch()}
          requestId={requestIdOf(folio.error)}
        />
      )}

      {detail && (
        <>
          <Section
            title={t("folio.details")}
            actions={
              <Button variant="secondary" className="no-print" onClick={() => window.print()}>
                <Printer size={14} aria-hidden="true" /> {t("folio.print")}
              </Button>
            }
          >
            <div id="print-section" className="grid gap-5 print:gap-4">
              <div className="hidden print:block">
                <div className="border-b-2 border-brand/20 pb-4">
                  <div className="flex items-start justify-between gap-6">
                    <div className="flex items-start gap-3">
                      <div className="rounded-xl border border-line/70 bg-white p-1.5">
                        <BrandMark size="md" />
                      </div>
                      <div className="min-w-0">
                        <p className="text-[10px] font-semibold uppercase tracking-[0.24em] text-brand-strong">Hospitality Plus</p>
                        <p className="mt-1 font-display text-2xl font-semibold text-ink">{t("folio.printTitle", { code: detail.folio.code })}</p>
                        <p className="mt-1 text-sm text-muted">Guest folio statement</p>
                        {detail.property_name && (
                          <p className="mt-2 text-xs text-muted"><span className="font-medium text-ink/80">{detail.property_name}</span></p>
                        )}
                      </div>
                    </div>
                    <div className="grid gap-2 text-right">
                      <div className="inline-flex items-center gap-2 self-end rounded-lg border border-brand/20 bg-brand-soft/40 px-3 py-2">
                        <div>
                          <p className="text-[10px] font-semibold uppercase tracking-[0.12em] text-muted">Document No.</p>
                          <p className="font-mono text-sm font-semibold text-ink">{detail.folio.code}</p>
                        </div>
                      </div>
                      <div className="rounded-lg bg-canvas px-3 py-2 text-xs text-muted ring-1 ring-line/70">
                        <p className="text-[10px] font-semibold uppercase tracking-[0.12em] text-muted">Printed on</p>
                        <p className="mt-0.5 font-medium text-ink">{formatDateTime(new Date().toISOString())}</p>
                      </div>
                    </div>
                  </div>
                  <div className="mt-4 flex items-center gap-2 text-[10px] font-medium uppercase tracking-[0.16em] text-muted">
                    <span className="h-px flex-1 bg-line" aria-hidden="true" />
                    <span>Official document</span>
                    <span className="h-px flex-1 bg-line" aria-hidden="true" />
                  </div>
                </div>
                <div className="mt-4 grid grid-cols-4 gap-3 rounded-xl border border-line bg-canvas/40 p-4">
                  {[
                    [t("guests.name"), detail.guest_name],
                    [t("common.status"), humanizeCode(detail.folio.status)],
                    [t("folio.openedAt"), formatDateTime(detail.folio.opened_at)],
                    [t("folio.balance"), formatMoney(detail.balance)],
                  ].map(([label, value], index) => (
                    <div key={label} className="min-w-0">
                      <p className="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-[0.12em] text-muted">
                        <span className="grid h-4 w-4 place-items-center rounded-full bg-brand-soft text-[9px] font-bold text-brand-strong" aria-hidden="true">{index + 1}</span>
                        {label}
                      </p>
                      <p className="mt-1 pl-5 text-sm font-medium text-ink">{value}</p>
                    </div>
                  ))}
                </div>
              </div>

              <div className="flex flex-wrap items-start justify-between gap-4 print:hidden">
                <div className="grid gap-2">
                  <div className="flex flex-wrap items-center gap-2 text-sm">
                    <CopyText value={detail.folio.code} className="font-semibold text-ink" />
                    <StatusBadge status={detail.folio.status} />
                    {can("guests.profile.read") ? (
                      <a
                        href={`#guests?guest=${detail.guest_profile_id}`}
                        title={t("folio.viewGuest")}
                        className="font-medium text-brand-strong underline-offset-2 hover:underline"
                      >
                        {detail.guest_name}
                      </a>
                    ) : (
                      <span className="text-muted">{detail.guest_name}</span>
                    )}
                    {detail.reservation_code && (
                      <span className="text-muted">
                        · {t("folio.reservation")} {detail.reservation_code}
                      </span>
                    )}
                    {detail.property_name && <span className="text-muted">· {detail.property_name}</span>}
                  </div>
                  <p className="text-xs text-muted">
                    {t("folio.openedAt")}: {formatDateTime(detail.folio.opened_at)}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-xs uppercase tracking-wide text-muted">{t("folio.balance")}</p>
                  <p className="font-display text-2xl font-semibold tabular-nums text-ink">
                    {formatMoney(detail.balance)}
                  </p>
                </div>
              </div>

              {detail.folio.status !== "open" && (
                <p
                  role="status"
                  className="rounded-control border border-line bg-canvas/50 px-3 py-2 text-sm text-muted"
                >
                  {t("folio.closedNotice")}
                </p>
              )}

              <div>
                <h3 className="mb-1.5 text-sm font-semibold text-ink">{t("folio.lines")}</h3>
                <DataTable
                  storageKey="folio-lines"
                  minimal
                  paginate={false}
                  caption={t("folio.lines")}
                  columns={lineColumns}
                  rows={detail.lines}
                  rowKey={(line) => line.id}
                  emptyTitle={t("folio.noLines")}
                  emptyDescription={t("folio.noLinesDesc")}
                />
              </div>

              <div>
                <h3 className="mb-1.5 text-sm font-semibold text-ink">{t("folio.payments")}</h3>
                <DataTable
                  storageKey="folio-payments"
                  minimal
                  paginate={false}
                  caption={t("folio.payments")}
                  columns={[
                    {
                      key: "method",
                      header: t("folio.method"),
                      sortable: true,
                      render: (payment) => humanizeCode(payment.method),
                    },
                    {
                      key: "amount",
                      header: t("folio.amount"),
                      sortable: true,
                      render: (payment) => <span className="tabular-nums text-ink">{formatMoney(payment.amount)}</span>,
                    },
                    {
                      key: "status",
                      header: t("common.status"),
                      render: (payment) => <StatusBadge status={payment.status} />,
                    },
                    {
                      key: "paid_at",
                      header: t("folio.paidAt"),
                      render: (payment) => formatDateTime(payment.paid_at),
                    },
                    {
                      key: "reference",
                      header: t("folio.reference"),
                      render: (payment) => payment.reference || "—",
                    },
                  ]}
                  rows={detail.payments}
                  rowKey={(payment) => payment.id}
                  emptyTitle={t("folio.noPayments")}
                  emptyDescription={t("folio.noPaymentsDesc")}
                />
              </div>

              <div>
                <h3 className="mb-1.5 text-sm font-semibold text-ink">{t("folio.deposits")}</h3>
                <DataTable
                  storageKey="folio-deposits"
                  minimal
                  paginate={false}
                  caption={t("folio.deposits")}
                  columns={depositColumns}
                  rows={detail.deposits}
                  rowKey={(deposit) => deposit.id}
                  emptyTitle={t("folio.noDeposits")}
                  emptyDescription={t("folio.noDepositsDesc")}
                />
              </div>

              <div>
                <h3 className="mb-1.5 text-sm font-semibold text-ink">{t("folio.refunds")}</h3>
                <DataTable
                  storageKey="folio-refunds"
                  minimal
                  paginate={false}
                  caption={t("folio.refunds")}
                  columns={refundColumns}
                  rows={detail.refunds}
                  rowKey={(refund) => refund.id}
                  emptyTitle={t("folio.noRefunds")}
                  emptyDescription={t("folio.noRefundsDesc")}
                />
              </div>

              <p className="text-right text-sm font-semibold">
                {t("folio.balanceLine", { amount: formatMoney(detail.balance) })}
              </p>

              <footer className="mt-6 hidden border-t-2 border-brand/20 pt-4 text-[11px] text-muted print:block print:break-inside-avoid">
                <div className="flex items-end justify-between gap-4">
                  <div className="space-y-1">
                    <p className="font-semibold text-ink/85">{detail.property_name ?? "Hospitality Plus"}</p>
                    <p>Hotel / Resort management system</p>
                    <p>Guest folio statement</p>
                  </div>
                  <div className="space-y-1 text-right">
                    <div className="inline-flex items-center gap-2 justify-end">
                      <span className="grid h-7 w-7 place-items-center rounded-lg bg-deep text-[10px] font-bold tracking-tight text-white" aria-hidden="true">B</span>
                      <span>
                        <span className="block text-[10px] uppercase tracking-[0.14em] text-muted">Powered by</span>
                        <span className="font-semibold text-ink">Beyond Software</span>
                      </span>
                    </div>
                    <p>
                      <span className="font-mono">Ref: {detail.folio.code}</span>
                      <span className="mx-1.5 text-line" aria-hidden="true">|</span>
                      <span>{formatDateTime(new Date().toISOString())}</span>
                    </p>
                  </div>
                </div>
              </footer>
            </div>
          </Section>

          {detail.folio.status === "open" && can("guests.payment.record") && (
            <>
              <Section title={t("folio.recordPayment")}>
                <form
                  id="record-payment"
                  className="grid max-w-md gap-3"
                  onSubmit={(event) => {
                    event.preventDefault();
                    if (paymentAmountValid && !pay.isPending) {
                      pay.mutate({ method: paymentForm.method, amount: paymentForm.amount.trim() });
                    }
                  }}
                >
                  <Field label={t("folio.method")}>
                    <Select
                      value={paymentForm.method}
                      onChange={(event) => setPaymentForm({ ...paymentForm, method: event.target.value })}
                      disabled={pay.isPending}
                    >
                      <option value="cash">{t("folio.cash")}</option>
                      <option value="card">{t("folio.card")}</option>
                      <option value="bank_transfer">{t("folio.bankTransfer")}</option>
                    </Select>
                  </Field>
                  <Field label={t("folio.paymentAmount")}>
                    <Input
                      inputMode="decimal"
                      value={paymentForm.amount}
                      onChange={(event) => setPaymentForm({ ...paymentForm, amount: event.target.value })}
                      required
                      disabled={pay.isPending}
                    />
                  </Field>
                  <SubmitButton type="submit" pending={pay.isPending} disabled={!paymentAmountValid} className="w-36">
                    {pay.isPending ? t("folio.paying") : t("folio.pay")}
                  </SubmitButton>
                  {pay.error && <InlineError error={pay.error} />}
                </form>
              </Section>

              <Section title={t("folio.recordDeposit")}>
                <form
                  id="record-deposit"
                  className="grid max-w-md gap-3"
                  onSubmit={(event) => {
                    event.preventDefault();
                    if (depositAmountValid && !recordDeposit.isPending) {
                      const reference = depositForm.reference.trim();
                      recordDeposit.mutate({
                        method: depositForm.method,
                        amount: depositForm.amount.trim(),
                        ...(reference ? { reference } : {}),
                      });
                    }
                  }}
                >
                  <Field label={t("folio.method")}>
                    <Select
                      value={depositForm.method}
                      onChange={(event) => setDepositForm({ ...depositForm, method: event.target.value })}
                      disabled={recordDeposit.isPending}
                    >
                      <option value="cash">{t("folio.cash")}</option>
                      <option value="card">{t("folio.card")}</option>
                      <option value="bank_transfer">{t("folio.bankTransfer")}</option>
                    </Select>
                  </Field>
                  <Field label={t("folio.depositAmount")}>
                    <Input
                      inputMode="decimal"
                      value={depositForm.amount}
                      onChange={(event) => setDepositForm({ ...depositForm, amount: event.target.value })}
                      required
                      disabled={recordDeposit.isPending}
                    />
                  </Field>
                  <Field label={t("folio.depositReference")}>
                    <Input
                      value={depositForm.reference}
                      onChange={(event) => setDepositForm({ ...depositForm, reference: event.target.value })}
                      maxLength={120}
                      disabled={recordDeposit.isPending}
                    />
                  </Field>
                  <SubmitButton
                    type="submit"
                    pending={recordDeposit.isPending}
                    disabled={!depositAmountValid}
                    className="w-40"
                  >
                    {t("folio.recordDeposit")}
                  </SubmitButton>
                  {recordDeposit.error && <InlineError error={recordDeposit.error} />}
                </form>
              </Section>
            </>
          )}

          {can("guests.refund.request") && (
            <Section title={t("folio.requestRefund")}>
              <div id="request-refund" className="grid max-w-md gap-3">
                {refundSources.length === 0 ? (
                  <p className="text-sm text-muted">{t("folio.noRefundSources")}</p>
                ) : (
                  <form
                    className="grid gap-3"
                    onSubmit={(event) => {
                      event.preventDefault();
                      if (!refundFormValid || !selectedRefundSource || requestRefund.isPending) {
                        return;
                      }
                      const [kind, id] = selectedRefundSource.key.split(":");
                      requestRefund.mutate({
                        ...(kind === "payment" ? { payment_id: id } : { deposit_id: id }),
                        amount: refundForm.amount.trim(),
                        reason: refundForm.reason.trim(),
                      });
                    }}
                  >
                    <div className="grid gap-1">
                      <span className="text-sm font-medium">{t("folio.refundSource")}</span>
                      <EntitySelect
                        label={t("folio.refundSource")}
                        options={refundSources.map((source) => ({
                          value: source.key,
                          label: source.label,
                          description: source.description,
                        }))}
                        value={refundForm.source}
                        onChange={(source) => setRefundForm({ ...refundForm, source })}
                        placeholder={t("folio.selectRefundSource")}
                      />
                    </div>
                    <Field
                      label={t("folio.refundAmount")}
                      hint={
                        selectedRefundSource
                          ? t("folio.refundable", { amount: formatMoney(selectedRefundSource.max) })
                          : undefined
                      }
                      error={refundAmountError}
                    >
                      <Input
                        inputMode="decimal"
                        value={refundForm.amount}
                        onChange={(event) => setRefundForm({ ...refundForm, amount: event.target.value })}
                        required
                        disabled={requestRefund.isPending}
                      />
                    </Field>
                    <Field label={t("folio.refundReason")}>
                      <Input
                        value={refundForm.reason}
                        onChange={(event) => setRefundForm({ ...refundForm, reason: event.target.value })}
                        maxLength={160}
                        required
                        disabled={requestRefund.isPending}
                      />
                    </Field>
                    <SubmitButton
                      type="submit"
                      pending={requestRefund.isPending}
                      disabled={!refundFormValid}
                      className="w-40"
                    >
                      {t("folio.requestRefundAction")}
                    </SubmitButton>
                    {requestRefund.error && <InlineError error={requestRefund.error} />}
                  </form>
                )}
              </div>
            </Section>
          )}
        </>
      )}

      <ConfirmDialog
        open={lineToVoid !== null}
        title={t("folio.voidLineTitle")}
        description={
          lineToVoid
            ? t("folio.voidLineDesc", {
                amount: formatMoney(lineToVoid.amount),
              })
            : undefined
        }
        confirmLabel={t("folio.voidLineConfirm")}
        confirmVariant="danger"
        busy={voidLineMutation.isPending}
        onConfirm={() => {
          if (lineToVoid) {
            voidLineMutation.mutate(lineToVoid);
          }
        }}
        onCancel={() => setLineToVoid(null)}
      />

      <ConfirmDialog
        open={depositToApply !== null}
        title={t("folio.depositApplyTitle")}
        description={
          depositToApply
            ? t("folio.depositApplyDesc", {
                amount: formatMoney(depositToApply.amount),
              })
            : undefined
        }
        confirmLabel={t("folio.depositApply")}
        busy={applyDepositMutation.isPending}
        onConfirm={() => {
          if (depositToApply) {
            applyDepositMutation.mutate(depositToApply);
          }
        }}
        onCancel={() => setDepositToApply(null)}
      />

      <ConfirmDialog
        open={refundDecision !== null}
        title={refundDecision?.approve ? t("folio.refundApproveTitle") : t("folio.refundRejectTitle")}
        description={
          refundDecision
            ? t("folio.refundDecisionDesc", {
                amount: formatMoney(refundDecision.refund.amount),
                action: refundDecision.approve ? t("folio.actionApprove") : t("folio.actionReject"),
                reason: refundDecision.refund.reason,
              })
            : undefined
        }
        confirmLabel={refundDecision?.approve ? t("folio.refundApprove") : t("folio.refundReject")}
        confirmVariant={refundDecision?.approve ? "default" : "danger"}
        busy={decideRefund.isPending}
        onConfirm={() => {
          if (refundDecision) {
            decideRefund.mutate(refundDecision);
          }
        }}
        onCancel={() => setRefundDecision(null)}
      />

      <Modal
        open={refundToProcess !== null}
        onClose={() => {
          if (!processRefundMutation.isPending) {
            setRefundToProcess(null);
            setFinanceReference("");
          }
        }}
        title={t("folio.refundProcessTitle")}
        footer={
          <>
            <Button
              variant="secondary"
              onClick={() => {
                setRefundToProcess(null);
                setFinanceReference("");
              }}
              disabled={processRefundMutation.isPending}
            >
              {t("common.cancel")}
            </Button>
            <SubmitButton
              type="submit"
              form="process-refund-form"
              pending={processRefundMutation.isPending}
              disabled={financeReference.trim() === ""}
            >
              {t("folio.refundProcess")}
            </SubmitButton>
          </>
        }
      >
        {refundToProcess && (
          <form
            id="process-refund-form"
            className="grid gap-3"
            onSubmit={(event) => {
              event.preventDefault();
              if (financeReference.trim() === "" || processRefundMutation.isPending) {
                return;
              }
              processRefundMutation.mutate({
                refund: refundToProcess,
                financeReference: financeReference.trim(),
              });
            }}
          >
            <p className="text-sm text-muted">
              {t("folio.refundProcessDesc", {
                amount: formatMoney(refundToProcess.amount),
                reason: refundToProcess.reason,
              })}
            </p>
            <Field label={t("folio.financeReference")}>
              <Input
                value={financeReference}
                onChange={(event) => setFinanceReference(event.target.value)}
                maxLength={120}
                required
                disabled={processRefundMutation.isPending}
              />
            </Field>
            {processRefundMutation.error && <InlineError error={processRefundMutation.error} />}
          </form>
        )}
      </Modal>
    </div>
  );
}
