import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Plus } from "lucide-react";
import { useMemo, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import {
  createGuestProfile,
  findDuplicateGuests,
  getGuestProfile,
  getPermissions,
  listGuestProfiles,
  requestIdOf,
  updateGuestProfile,
  type GuestDuplicateMatch,
  type GuestProfile360,
  type GuestProfileInput,
  type GuestProfileRow,
} from "../api";
import { ErrorState } from "../components/feedback/error-state";
import { InlineError } from "../components/feedback/inline-error";
import { PageHeader } from "../components/layout/page";
import { Badge, StatusBadge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Checkbox } from "../components/ui/checkbox";
import { ConfirmDialog } from "../components/ui/confirm-dialog";
import { Column, DataTable } from "../components/ui/data-table";
import { Drawer } from "../components/ui/drawer";
import { Field } from "../components/ui/field";
import { FormErrorSummary } from "../components/ui/form-error-summary";
import { Input } from "../components/ui/input";
import { Modal } from "../components/ui/modal";
import { Select } from "../components/ui/select";
import { DetailSkeleton } from "../components/ui/skeleton";
import { SubmitButton } from "../components/ui/submit-button";
import { Textarea } from "../components/ui/textarea";
import { toast } from "../components/ui/toast";
import { t } from "../i18n/messages";
import { todayIso } from "../lib/dates";
import { formatDate, formatMoney, humanizeCode } from "../lib/format";
import { useDebouncedValue } from "../lib/use-debounced-value";
import { useHashParam } from "../lib/use-hash-route";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";

interface Props {
  token: string;
}

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const TOO_LONG = t("guests.errorTooLong");
const SECTION_TITLE = "text-xs font-semibold uppercase tracking-[0.12em] text-muted";
const MUTED_XS = "text-xs text-muted";
const CARD = "rounded-control border border-line/80 p-2.5";
const ROW_BETWEEN = "flex flex-wrap items-center justify-between gap-2";
const DL_CLASS = "grid divide-y divide-line/60 rounded-control border border-line/70 px-3 py-1";

const schema = z
  .object({
    guest_type: z.enum(["individual", "company"]),
    first_name: z.string().max(120, TOO_LONG),
    last_name: z.string().max(120, TOO_LONG),
    company_name: z.string().max(200, TOO_LONG),
    email: z.string().max(255, TOO_LONG),
    phone: z.string().max(40, TOO_LONG),
    id_type: z.string().max(40),
    id_number: z.string().max(80, TOO_LONG),
    date_of_birth: z.string(),
    street: z.string().max(160, TOO_LONG),
    city: z.string().max(80, TOO_LONG),
    postal_code: z.string().max(24, TOO_LONG),
    country: z.string().max(80, TOO_LONG),
    vip: z.boolean(),
    language: z.string().max(60, TOO_LONG),
    dietary: z.string().max(200, TOO_LONG),
    notes: z.string().max(1000, TOO_LONG),
    status: z.enum(["active", "inactive"]),
  })
  .superRefine((values, ctx) => {
    const issue = (path: string, message: string) =>
      ctx.addIssue({ code: z.ZodIssueCode.custom, path: [path], message });
    const required = t("guests.errorRequired");
    if (values.guest_type === "company") {
      if (!values.company_name.trim()) issue("company_name", required);
    } else {
      if (!values.first_name.trim()) issue("first_name", required);
      if (!values.last_name.trim()) issue("last_name", required);
    }
    if (values.email.trim() && !EMAIL_PATTERN.test(values.email.trim())) {
      issue("email", t("guests.errorEmail"));
    }
    if (values.date_of_birth && values.date_of_birth > todayIso()) {
      issue("date_of_birth", t("guests.errorFutureDate"));
    }
    const hasType = Boolean(values.id_type.trim());
    const hasNumber = Boolean(values.id_number.trim());
    if (!hasType && hasNumber) issue("id_type", t("guests.errorIdType"));
    if (hasType && !hasNumber) issue("id_number", t("guests.errorIdNumber"));
  });

type FormValues = z.infer<typeof schema>;

function textField(record: Record<string, unknown> | null, key: string): string {
  const value = record?.[key];
  return typeof value === "string" ? value : "";
}

function formValues(profile?: GuestProfileRow | null): FormValues {
  const address = profile?.address ?? null;
  const preferences = profile?.preferences ?? null;
  return {
    guest_type: profile?.guest_type === "company" ? "company" : "individual",
    first_name: profile?.first_name ?? "",
    last_name: profile?.last_name ?? "",
    company_name: profile?.company_name ?? "",
    email: profile?.email ?? "",
    phone: profile?.phone ?? "",
    id_type: profile?.id_type ?? "",
    id_number: profile?.id_number ?? "",
    date_of_birth: profile?.date_of_birth ?? "",
    street: textField(address, "street"),
    city: textField(address, "city"),
    postal_code: textField(address, "postal_code"),
    country: textField(address, "country"),
    vip: preferences?.vip === true,
    language: textField(preferences, "language"),
    dietary: textField(preferences, "dietary"),
    notes: textField(preferences, "notes"),
    status: profile?.status === "inactive" ? "inactive" : "active",
  };
}

function setOrDelete(target: Record<string, unknown>, key: string, value: string): void {
  if (value) {
    target[key] = value;
  } else {
    delete target[key];
  }
}

function buildProfilePayload(values: FormValues, existing: GuestProfileRow | null): GuestProfileInput {
  // Keep unknown address/preference keys written by other modules or imports.
  const address: Record<string, unknown> = { ...(existing?.address ?? {}) };
  setOrDelete(address, "street", values.street.trim());
  setOrDelete(address, "city", values.city.trim());
  setOrDelete(address, "postal_code", values.postal_code.trim());
  setOrDelete(address, "country", values.country.trim());

  const preferences: Record<string, unknown> = { ...(existing?.preferences ?? {}) };
  if (values.vip) {
    preferences.vip = true;
  } else {
    delete preferences.vip;
  }
  setOrDelete(preferences, "language", values.language.trim());
  setOrDelete(preferences, "dietary", values.dietary.trim());
  setOrDelete(preferences, "notes", values.notes.trim());

  const isCompany = values.guest_type === "company";
  const orNull = (value: string) => value.trim() || null;
  return {
    guest_type: values.guest_type,
    first_name: isCompany ? null : orNull(values.first_name),
    last_name: isCompany ? null : orNull(values.last_name),
    company_name: isCompany ? orNull(values.company_name) : null,
    email: orNull(values.email),
    phone: orNull(values.phone),
    id_type: orNull(values.id_type),
    id_number: orNull(values.id_number),
    date_of_birth: values.date_of_birth || null,
    address: Object.keys(address).length > 0 ? address : null,
    preferences: Object.keys(preferences).length > 0 ? preferences : null,
    ...(existing ? { status: values.status } : {}),
  };
}

function matchReasonLabel(reason: string): string {
  if (reason === "email") {
    return t("guests.matchEmail");
  }
  if (reason === "phone") {
    return t("guests.matchPhone");
  }
  if (reason === "id_number") {
    return t("guests.matchIdNumber");
  }
  return humanizeCode(reason);
}

function addressLine(address: Record<string, unknown> | null): string {
  return ["street", "city", "postal_code", "country"]
    .map((key) => textField(address, key).trim())
    .filter(Boolean)
    .join(", ");
}

function SectionTitle({ children }: { children: React.ReactNode }) {
  return <h3 className={SECTION_TITLE}>{children}</h3>;
}

function ListSection<T>({
  title,
  empty,
  items,
  itemKey,
  itemClass = CARD,
  render,
}: {
  title: string;
  empty: string;
  items: T[];
  itemKey: (item: T) => string;
  itemClass?: string;
  render: (item: T) => React.ReactNode;
}) {
  return (
    <section className="grid gap-2">
      <SectionTitle>{title}</SectionTitle>
      {items.length === 0 ? (
        <p className={MUTED_XS}>{empty}</p>
      ) : (
        <ul className="grid gap-2">
          {items.map((item) => (
            <li key={itemKey(item)} className={itemClass}>
              {render(item)}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function DetailRow({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-start justify-between gap-3 py-1.5">
      <dt className="shrink-0 text-muted">{label}</dt>
      <dd className="min-w-0 break-words text-right text-ink">{children}</dd>
    </div>
  );
}

function SummaryTile({ label, value, hint }: { label: string; value: React.ReactNode; hint?: string }) {
  return (
    <div className="rounded-control border border-line bg-canvas/40 p-2.5">
      <p className="type-caption font-semibold uppercase tracking-[0.12em]">{label}</p>
      <p className="mt-1 font-display text-xl font-semibold tabular-nums text-ink">{value}</p>
      {hint && <p className="mt-0.5 text-xs text-muted">{hint}</p>}
    </div>
  );
}

function FolioLink({ id, code }: { id: string; code: string }) {
  return (
    <a
      href={`#folio?folio=${id}`}
      aria-label={t("guests.openFolioAria", { code })}
      className="font-mono text-xs font-medium text-brand-strong underline-offset-2 hover:underline"
    >
      {code}
    </a>
  );
}

function GuestProfileBody({ data }: { data: GuestProfile360 }) {
  const { profile, summary } = data;
  const vip = profile.preferences?.vip === true;
  const language = textField(profile.preferences, "language").trim();
  const dietary = textField(profile.preferences, "dietary").trim();
  const notes = textField(profile.preferences, "notes").trim();
  const address = addressLine(profile.address);
  const notRecorded = <span className="text-muted">{t("guests.notRecorded")}</span>;

  return (
    <div className="grid gap-5">
      <div className="flex flex-wrap items-center gap-2">
        <h3 className="font-display text-xl font-semibold text-ink">{profile.name}</h3>
        <Badge variant="muted">
          {profile.guest_type === "company" ? t("guests.typeCompany") : t("guests.typeIndividual")}
        </Badge>
        {vip && <Badge variant="warning">{t("guests.vip")}</Badge>}
        <StatusBadge status={profile.status} />
      </div>

      {(data.can_view_reservations || data.can_view_folios) && (
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          {data.can_view_reservations && (
            <SummaryTile
              label={t("guests.summaryStays")}
              value={summary.reservations_count}
              hint={t("guests.summaryStaysHint", {
                completed: summary.completed_stays,
                upcoming: summary.upcoming_stays,
              })}
            />
          )}
          {data.can_view_folios && (
            <>
              <SummaryTile
                label={t("guests.summaryBalance")}
                value={formatMoney(summary.outstanding_balance)}
                hint={t("guests.summaryBalanceHint", { open: summary.open_folios })}
              />
              <SummaryTile label={t("guests.summaryRefunds")} value={formatMoney(summary.processed_refunds_total)} />
            </>
          )}
        </div>
      )}

      <section className="grid gap-1.5">
        <SectionTitle>{t("guests.sectionContact")}</SectionTitle>
        <dl className={DL_CLASS}>
          <DetailRow label={t("guests.email")}>{profile.email || notRecorded}</DetailRow>
          <DetailRow label={t("guests.phone")}>{profile.phone || notRecorded}</DetailRow>
          <DetailRow label={t("guests.dateOfBirth")}>
            {profile.date_of_birth ? formatDate(profile.date_of_birth) : notRecorded}
          </DetailRow>
          <DetailRow label={t("guests.idType")}>
            {profile.id_type
              ? `${humanizeCode(profile.id_type)}${profile.id_number ? ` · ${profile.id_number}` : ""}`
              : notRecorded}
          </DetailRow>
          <DetailRow label={t("guests.address")}>{address || notRecorded}</DetailRow>
        </dl>
      </section>

      <section className="grid gap-2">
        <SectionTitle>{t("guests.sectionPreferences")}</SectionTitle>
        {!vip && !language && !dietary && !notes ? (
          <p className={MUTED_XS}>{t("guests.noPreferences")}</p>
        ) : (
          <dl className={DL_CLASS}>
            {vip && (
              <DetailRow label={t("guests.vip")}>
                <Badge variant="warning">{t("guests.vip")}</Badge>
              </DetailRow>
            )}
            {language && <DetailRow label={t("guests.language")}>{language}</DetailRow>}
            {dietary && <DetailRow label={t("guests.dietary")}>{dietary}</DetailRow>}
            {notes && <DetailRow label={t("guests.notes")}>{notes}</DetailRow>}
          </dl>
        )}
      </section>

      {data.can_view_reservations && (
        <ListSection
          title={t("guests.stays")}
          empty={t("guests.noStays")}
          items={data.reservations}
          itemKey={(reservation) => reservation.id}
          render={(reservation) => {
            const property = reservation.property_name || reservation.property_code;
            return (
              <>
                <div className={ROW_BETWEEN}>
                  <span className="font-mono text-xs font-medium text-ink">{reservation.code}</span>
                  <StatusBadge status={reservation.status_code} />
                </div>
                <p className={`mt-1 ${MUTED_XS}`}>
                  {property ? `${property} · ` : ""}
                  {formatDate(reservation.check_in_date)} – {formatDate(reservation.check_out_date)}
                </p>
                <p className={`mt-0.5 ${MUTED_XS}`}>
                  {formatMoney(reservation.total_amount)} · {(reservation.adults ?? 1)} adult{(reservation.adults ?? 1) === 1 ? "" : "s"}{(reservation.children ?? 0) > 0 ? `, ${reservation.children} child${reservation.children === 1 ? "" : "ren"}` : ""}
                </p>
              </>
            );
          }}
        />
      )}

      {data.can_view_folios && (
        <>
          <ListSection
            title={t("guests.folios")}
            empty={t("guests.noFolios")}
            items={data.folios}
            itemKey={(folio) => folio.id}
            itemClass={`${ROW_BETWEEN} ${CARD}`}
            render={(folio) => {
              const property = folio.property_name || folio.property_code;
              return (
                <>
                  <div className="min-w-0">
                    <FolioLink id={folio.id} code={folio.code} />
                    <p className={`mt-0.5 ${MUTED_XS}`}>
                      {[property, folio.opened_at ? formatDate(folio.opened_at) : ""].filter(Boolean).join(" · ")}
                    </p>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    <span className="text-xs tabular-nums text-ink">{formatMoney(folio.balance)}</span>
                    <StatusBadge status={folio.status} />
                  </div>
                </>
              );
            }}
          />

          <ListSection
            title={t("folio.refunds")}
            empty={t("folio.noRefunds")}
            items={data.refunds}
            itemKey={(refund) => refund.id}
            render={(refund) => (
              <>
                <div className={ROW_BETWEEN}>
                  <span className="text-xs font-medium tabular-nums text-ink">{formatMoney(refund.amount)}</span>
                  <StatusBadge status={refund.status} />
                </div>
                <p className={`mt-1 flex flex-wrap items-center gap-1.5 ${MUTED_XS}`}>
                  <FolioLink id={refund.folio_id} code={refund.folio_code} />
                  <span aria-hidden="true">·</span>
                  <span>{formatDate(refund.created_at)}</span>
                </p>
                <p className={`mt-0.5 break-words ${MUTED_XS}`}>{refund.reason}</p>
                {refund.finance_reference && (
                  <p className={`mt-0.5 ${MUTED_XS}`}>
                    {t("folio.reference")}: {refund.finance_reference}
                  </p>
                )}
              </>
            )}
          />

          <ListSection
            title={t("folio.deposits")}
            empty={t("folio.noDeposits")}
            items={data.deposits}
            itemKey={(deposit) => deposit.id}
            render={(deposit) => (
              <>
                <div className={ROW_BETWEEN}>
                  <span className="text-xs font-medium tabular-nums text-ink">{formatMoney(deposit.amount)}</span>
                  <StatusBadge status={deposit.status} />
                </div>
                <p className={`mt-1 flex flex-wrap items-center gap-1.5 ${MUTED_XS}`}>
                  {deposit.folio_id && deposit.folio_code ? (
                    <FolioLink id={deposit.folio_id} code={deposit.folio_code} />
                  ) : (
                    <span>{t("guests.depositUnassigned")}</span>
                  )}
                  <span aria-hidden="true">·</span>
                  <span>{humanizeCode(deposit.method)}</span>
                  <span aria-hidden="true">·</span>
                  <span>{formatDate(deposit.received_at)}</span>
                </p>
                {deposit.reference && (
                  <p className={`mt-0.5 ${MUTED_XS}`}>
                    {t("folio.reference")}: {deposit.reference}
                  </p>
                )}
              </>
            )}
          />
        </>
      )}
    </div>
  );
}

export function Guests({ token }: Props) {
  const queryClient = useQueryClient();
  const [guestId, setGuestId] = useHashParam("guest", "");
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<GuestProfileRow | null>(null);
  const [discardOpen, setDiscardOpen] = useState(false);
  const [duplicateToOpen, setDuplicateToOpen] = useState<GuestDuplicateMatch | null>(null);

  const permissions = useQuery({ queryKey: ["permissions"], queryFn: () => getPermissions(token) });
  const can = (code: string) => (permissions.data ?? []).includes(code);
  const canCreate = can("guests.profile.create");
  const canUpdate = can("guests.profile.update");

  const guests = useQuery({ queryKey: ["guest-profiles"], queryFn: () => listGuestProfiles(token) });
  const detail = useQuery({
    queryKey: ["guest", guestId],
    queryFn: () => getGuestProfile(token, guestId),
    enabled: guestId !== "",
  });

  const {
    register,
    handleSubmit,
    reset,
    setFocus,
    watch,
    formState: { errors, isDirty, isSubmitted },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: formValues(),
  });
  useUnsavedChanges(formOpen && isDirty);

  const guestType = watch("guest_type");
  const email = watch("email");
  const phone = watch("phone");
  const idNumber = watch("id_number");

  const duplicateKey = useDebouncedValue(
    JSON.stringify({ email: email.trim(), phone: phone.trim(), id_number: idNumber.trim() }),
    400,
  );
  const duplicateParams = useMemo(
    () => JSON.parse(duplicateKey) as { email: string; phone: string; id_number: string },
    [duplicateKey],
  );
  const duplicates = useQuery({
    queryKey: [
      "guest-duplicates",
      editing?.id ?? "new",
      duplicateParams.email,
      duplicateParams.phone,
      duplicateParams.id_number,
    ],
    queryFn: () =>
      findDuplicateGuests(token, {
        email: duplicateParams.email || undefined,
        phone: duplicateParams.phone || undefined,
        id_number: duplicateParams.id_number || undefined,
        exclude_id: editing?.id,
      }),
    enabled: formOpen && Boolean(duplicateParams.email || duplicateParams.phone || duplicateParams.id_number),
    retry: false,
  });

  const save = useMutation({
    mutationFn: ({ id, body }: { id?: string; body: GuestProfileInput }) =>
      id ? updateGuestProfile(token, id, body) : createGuestProfile(token, body),
    onSuccess: (row, variables) => {
      void queryClient.invalidateQueries({ queryKey: ["guest-profiles"] });
      void queryClient.invalidateQueries({ queryKey: ["guest", row.id] });
      const wasEdit = Boolean(variables.id);
      toast(t(wasEdit ? "guests.updated" : "guests.created"), "success");
      finishCloseForm();
      if (!wasEdit) {
        setGuestId(row.id);
      }
    },
    onError: (error) => {
      toast(error.message, "error");
    },
  });

  function finishCloseForm() {
    setFormOpen(false);
    setEditing(null);
    setDiscardOpen(false);
    save.reset();
    reset(formValues());
  }

  function openCreate() {
    setEditing(null);
    save.reset();
    reset(formValues());
    setFormOpen(true);
  }

  function openEdit(profile: GuestProfileRow) {
    setEditing(profile);
    save.reset();
    reset(formValues(profile));
    setFormOpen(true);
  }

  function requestCloseForm() {
    if (save.isPending) {
      return;
    }
    if (isDirty) {
      setDiscardOpen(true);
    } else {
      finishCloseForm();
    }
  }

  function requestOpenExisting(match: GuestDuplicateMatch) {
    if (isDirty) {
      setDuplicateToOpen(match);
    } else {
      finishCloseForm();
      setGuestId(match.id);
    }
  }

  function confirmOpenDuplicate() {
    const match = duplicateToOpen;
    finishCloseForm();
    setDuplicateToOpen(null);
    if (match) {
      setGuestId(match.id);
    }
  }

  const submit = handleSubmit((values) => {
    const body = buildProfilePayload(values, editing);
    const id = editing?.id;
    save.mutate(id ? { id, body } : { body });
  });

  const fieldLabels: Record<string, string> = {
    guest_type: t("guests.guestType"),
    first_name: t("guests.firstName"),
    last_name: t("guests.lastName"),
    company_name: t("guests.companyName"),
    email: t("guests.email"),
    phone: t("guests.phone"),
    id_type: t("guests.idType"),
    id_number: t("guests.idNumber"),
    date_of_birth: t("guests.dateOfBirth"),
    street: t("guests.street"),
    city: t("guests.city"),
    postal_code: t("guests.postalCode"),
    country: t("guests.country"),
    language: t("guests.language"),
    dietary: t("guests.dietary"),
    notes: t("guests.notes"),
    status: t("guests.profileStatus"),
  };

  const columns: Column<GuestProfileRow>[] = [
    {
      key: "name",
      header: t("guests.name"),
      sortable: true,
      render: (row) => (
        <span className="flex flex-wrap items-center gap-1.5">
          <span className="font-medium text-ink">{row.name}</span>
          {row.preferences?.vip === true && <Badge variant="warning">{t("guests.vip")}</Badge>}
        </span>
      ),
    },
    {
      key: "guest_type",
      header: t("guests.type"),
      render: (row) => (row.guest_type === "company" ? t("guests.typeCompany") : t("guests.typeIndividual")),
    },
    {
      key: "email",
      header: t("guests.email"),
      sortable: true,
      render: (row) => row.email || "—",
    },
    {
      key: "phone",
      header: t("guests.phone"),
      render: (row) => row.phone || "—",
    },
    {
      key: "status",
      header: t("common.status"),
      render: (row) => <StatusBadge status={row.status} />,
    },
    {
      key: "view",
      header: t("common.actions"),
      render: (row) => (
        <Button
          variant="ghost"
          className="min-h-10 px-3 text-xs"
          aria-label={t("guests.viewAria", { name: row.name })}
          onClick={(event) => {
            event.stopPropagation();
            setGuestId(row.id);
          }}
        >
          {t("guests.view")}
        </Button>
      ),
    },
  ];

  const duplicateMatches = duplicates.data ?? [];

  return (
    <div className="grid gap-6">
      <PageHeader
        title={t("guests.title")}
        subtitle={t("guests.subtitle")}
        actions={
          canCreate ? (
            <Button onClick={openCreate}>
              <Plus size={14} aria-hidden="true" />
              {t("guests.newGuest")}
            </Button>
          ) : undefined
        }
      />

      {guests.error ? (
        <ErrorState
          message={guests.error.message}
          onRetry={() => void guests.refetch()}
          requestId={requestIdOf(guests.error)}
        />
      ) : (
        <DataTable
          storageKey="guests-table"
          caption={t("guests.caption")}
          columns={columns}
          rows={guests.data ?? []}
          rowKey={(row) => row.id}
          loading={guests.isLoading}
          searchable
          searchText={(row) => [row.name, row.email, row.phone, row.id_number].filter(Boolean).join(" ")}
          filters={[
            {
              key: "guest_type",
              label: t("guests.type"),
              options: [
                { value: "individual", label: t("guests.typeIndividual") },
                { value: "company", label: t("guests.typeCompany") },
              ],
            },
            {
              key: "status",
              label: t("common.status"),
              options: [
                { value: "active", label: t("guests.statusActive") },
                { value: "inactive", label: t("guests.statusInactive") },
              ],
            },
            {
              key: "vip",
              label: t("guests.vip"),
              options: [
                {
                  value: "vip",
                  label: t("guests.vip"),
                  match: (row) => row.preferences?.vip === true,
                },
              ],
            },
          ]}
          emptyTitle={t("guests.emptyTitle")}
          emptyDescription={t("guests.emptyDescription")}
          emptyAction={
            canCreate ? (
              <Button variant="secondary" onClick={openCreate}>
                <Plus size={14} aria-hidden="true" />
                {t("guests.addFirst")}
              </Button>
            ) : undefined
          }
          onRowClick={(row) => setGuestId(row.id)}
        />
      )}

      <Drawer
        open={guestId !== ""}
        onClose={() => setGuestId("")}
        title={t("guests.profileTitle")}
        footer={
          detail.data ? (
            <div className="flex flex-wrap gap-2">
              <Button
                variant="secondary"
                onClick={() => {
                  window.location.hash = `reservations?new=1&guest=${detail.data.profile.id}`;
                }}
              >
                {t("reservations.newReservation")}
              </Button>
              {canUpdate && (
                <Button variant="secondary" onClick={() => openEdit(detail.data.profile)}>
                  {t("guests.edit")}
                </Button>
              )}
            </div>
          ) : undefined
        }
      >
        {detail.isLoading && <DetailSkeleton rows={6} />}
        {detail.error && (
          <ErrorState
            message={detail.error.message}
            onRetry={() => void detail.refetch()}
            requestId={requestIdOf(detail.error)}
          />
        )}
        {detail.data && <GuestProfileBody data={detail.data} />}
      </Drawer>

      <Modal
        open={formOpen}
        onClose={requestCloseForm}
        title={editing ? t("guests.editGuest") : t("guests.newGuest")}
        footer={
          <>
            <Button variant="secondary" onClick={requestCloseForm} disabled={save.isPending}>
              {t("common.cancel")}
            </Button>
            <SubmitButton type="submit" form="guest-form" pending={save.isPending}>
              {save.isPending ? t("guests.saving") : t("guests.save")}
            </SubmitButton>
          </>
        }
      >
        <form id="guest-form" noValidate onSubmit={submit} className="grid max-h-[65vh] gap-3 overflow-y-auto pr-1">
          {isSubmitted && (
            <FormErrorSummary
              errors={errors as Record<string, { message?: string } | undefined>}
              labels={fieldLabels}
              onJump={(name) => setFocus(name as keyof FormValues)}
            />
          )}

          <div className="grid gap-2">
            <SectionTitle>{t("guests.sectionContact")}</SectionTitle>
            <Field label={t("guests.guestType")} error={errors.guest_type?.message}>
              <Select {...register("guest_type")}>
                <option value="individual">{t("guests.typeIndividual")}</option>
                <option value="company">{t("guests.typeCompany")}</option>
              </Select>
            </Field>
            {guestType === "company" ? (
              <Field label={t("guests.companyName")} error={errors.company_name?.message}>
                <Input autoComplete="organization" {...register("company_name")} />
              </Field>
            ) : (
              <div className="grid gap-3 sm:grid-cols-2">
                <Field label={t("guests.firstName")} error={errors.first_name?.message}>
                  <Input autoComplete="given-name" {...register("first_name")} />
                </Field>
                <Field label={t("guests.lastName")} error={errors.last_name?.message}>
                  <Input autoComplete="family-name" {...register("last_name")} />
                </Field>
              </div>
            )}
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label={t("guests.email")} error={errors.email?.message}>
                <Input type="email" inputMode="email" autoComplete="email" {...register("email")} />
              </Field>
              <Field label={t("guests.phone")} error={errors.phone?.message}>
                <Input type="tel" inputMode="tel" autoComplete="tel" {...register("phone")} />
              </Field>
            </div>
          </div>

          {duplicateMatches.length > 0 && (
            <div role="status" className="grid gap-2 rounded-control border border-warning/30 bg-accent-soft/60 p-3">
              <p className="flex items-center gap-1.5 font-medium text-ink">
                <AlertTriangle size={14} aria-hidden="true" />
                {t("guests.duplicateTitle")}
              </p>
              <p className="text-xs text-muted">{t("guests.duplicateHint")}</p>
              <ul className="grid gap-1.5">
                {duplicateMatches.map((match) => (
                  <li
                    key={match.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-control bg-surface px-2.5 py-2"
                  >
                    <div className="min-w-0">
                      <p className="font-medium text-ink">{match.name}</p>
                      <p className="text-xs text-muted">
                        {match.match_reasons.map(matchReasonLabel).join(" · ")}
                        {match.email ? ` · ${match.email}` : ""}
                      </p>
                    </div>
                    <Button
                      type="button"
                      variant="secondary"
                      className="min-h-10 px-3 text-xs"
                      onClick={() => requestOpenExisting(match)}
                    >
                      {t("guests.openExisting")}
                    </Button>
                  </li>
                ))}
              </ul>
              <p className="text-xs text-muted">{t("guests.duplicateNonBlocking")}</p>
            </div>
          )}
          {duplicates.error && (
            <InlineError error={duplicates.error} onRetry={() => void duplicates.refetch()} />
          )}

          <div className="grid gap-2">
            <SectionTitle>{t("guests.sectionIdentity")}</SectionTitle>
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label={t("guests.idType")} error={errors.id_type?.message}>
                <Select {...register("id_type")}>
                  <option value="">{t("guests.idTypePlaceholder")}</option>
                  <option value="passport">{t("guests.idTypePassport")}</option>
                  <option value="national_id">{t("guests.idTypeNational")}</option>
                  <option value="driving_license">{t("guests.idTypeDriving")}</option>
                  <option value="residence_permit">{t("guests.idTypeResidence")}</option>
                  <option value="other">{t("guests.idTypeOther")}</option>
                </Select>
              </Field>
              <Field label={t("guests.idNumber")} error={errors.id_number?.message}>
                <Input autoComplete="off" {...register("id_number")} />
              </Field>
            </div>
            <Field label={t("guests.dateOfBirth")} error={errors.date_of_birth?.message}>
              <Input type="date" max={todayIso()} {...register("date_of_birth")} />
            </Field>
          </div>

          <div className="grid gap-2">
            <SectionTitle>{t("guests.sectionAddress")}</SectionTitle>
            <Field label={t("guests.street")} error={errors.street?.message}>
              <Input autoComplete="street-address" {...register("street")} />
            </Field>
            <div className="grid gap-3 sm:grid-cols-3">
              <Field label={t("guests.city")} error={errors.city?.message}>
                <Input autoComplete="address-level2" {...register("city")} />
              </Field>
              <Field label={t("guests.postalCode")} error={errors.postal_code?.message}>
                <Input autoComplete="postal-code" {...register("postal_code")} />
              </Field>
              <Field label={t("guests.country")} error={errors.country?.message}>
                <Input autoComplete="country-name" {...register("country")} />
              </Field>
            </div>
          </div>

          <div className="grid gap-2">
            <SectionTitle>{t("guests.sectionPreferences")}</SectionTitle>
            <label className="flex items-center gap-2 text-sm font-medium">
              <Checkbox {...register("vip")} />
              {t("guests.vipGuest")}
            </label>
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label={t("guests.language")} error={errors.language?.message}>
                <Input autoComplete="language" {...register("language")} />
              </Field>
              <Field label={t("guests.dietary")} error={errors.dietary?.message}>
                <Input {...register("dietary")} />
              </Field>
            </div>
            <Field label={t("guests.notes")} error={errors.notes?.message}>
              <Textarea rows={2} {...register("notes")} />
            </Field>
            {editing && (
              <Field label={t("guests.profileStatus")} error={errors.status?.message}>
                <Select {...register("status")}>
                  <option value="active">{t("guests.statusActive")}</option>
                  <option value="inactive">{t("guests.statusInactive")}</option>
                </Select>
              </Field>
            )}
          </div>

          {save.error && <InlineError error={save.error} />}
        </form>
      </Modal>

      <ConfirmDialog
        open={discardOpen}
        title={t("guests.discardTitle")}
        description={t("guests.discardDesc")}
        confirmLabel={t("guests.discardConfirm")}
        confirmVariant="danger"
        onConfirm={() => {
          setDiscardOpen(false);
          finishCloseForm();
        }}
        onCancel={() => setDiscardOpen(false)}
      />

      <ConfirmDialog
        open={duplicateToOpen !== null}
        title={t("guests.openExistingTitle", { name: duplicateToOpen?.name ?? "" })}
        description={t("guests.openExistingDesc")}
        confirmLabel={t("guests.discardAndOpen")}
        confirmVariant="danger"
        onConfirm={confirmOpenDuplicate}
        onCancel={() => setDuplicateToOpen(null)}
      />
    </div>
  );
}
