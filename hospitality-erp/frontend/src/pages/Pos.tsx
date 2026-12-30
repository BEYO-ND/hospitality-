import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Minus, Plus, Printer, ShoppingBag, Trash2 } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  addPosSaleLine,
  applyPosDiscount,
  applyPosAdjustments,
  createPosRefund,
  decidePosRefund,
  closePosShift,
  createMenuItem,
  ensurePosRoles,
  getPermissions,
  getPosConfig,
  getPosSale,
  getPosShift,
  getPosShiftReport,
  holdPosSale,
  listPosRefunds,
  listFolios,
  listHeldSales,
  listOutlets,
  listPosProducts,
  listPosSales,
  listPosTerminals,
  listProperties,
  openPosSale,
  openPosShift,
  recordPosCashMovement,
  reprintPosReceipt,
  resumePosSale,
  takePosPayment,
  voidPosSale,
  type HeldSaleRow,
  type PosRefundRow,
  type PosSaleDetail,
  type PosProductRow,
  type PosSaleHistoryRow,
  type PosShiftReport,
} from "../api";
import { PageHeader } from "../components/layout/page";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Checkbox } from "../components/ui/checkbox";
import { EntitySelect } from "../components/ui/entity-select";
import { Field } from "../components/ui/field";
import { InlineError } from "../components/feedback/inline-error";
import { EmptyState } from "../components/feedback/empty-state";
import { Input } from "../components/ui/input";
import { Select } from "../components/ui/select";
import { Modal } from "../components/ui/modal";
import { Skeleton } from "../components/ui/skeleton";
import { toast } from "../components/ui/toast";
import { t } from "../i18n/messages";
import { formatMoney } from "../lib/format";
import { useDebouncedValue } from "../lib/use-debounced-value";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";
import { usePrint } from "../lib/use-print";
import { PrintSection } from "../components/ui/print-section";
import { ConfirmDialog } from "../components/ui/confirm-dialog";
import { usePropertyStore } from "../store/property";
import { useSessionStore } from "../store/session";
import {
  dequeueSale,
  enqueueSale,
  isNetworkError,
  newClientKey,
  readQueue,
  type QueuedSale,
} from "../lib/pos-offline-queue";

interface Props {
  token: string;
}

interface CartLine {
  key: string;
  productId: string;
  inventoryItemId?: string;
  description: string;
  quantity: number;
  unitPrice: string;
}

let lineCounter = 0;
let tenderCounter = 0;

interface Tender {
  key: string;
  method: string;
  amount: number;
}

function toCartLine(product: PosProductRow): CartLine {
  lineCounter += 1;
  return {
    key: `line-${lineCounter}`,
    productId: product.id,
    inventoryItemId: product.inventory_item_id ?? undefined,
    description: product.name,
    quantity: 1,
    unitPrice: product.price,
  };
}

export function Pos({ token }: Props) {
  const queryClient = useQueryClient();
  const storedPropertyId = usePropertyStore((state) => state.propertyId);
  const [terminalId, setTerminalId] = useState("");
  const [openingFloat, setOpeningFloat] = useState("0");
  const [cart, setCart] = useState<CartLine[]>([]);
  const [paymentMethod, setPaymentMethod] = useState("cash");
  const [lastSale, setLastSale] = useState<{
    number: string;
    total: string;
    method: string;
    lines: CartLine[];
    queued?: boolean;
  } | null>(null);
  const { printing, print, close: closePrint } = usePrint();
  const reportPrint = usePrint();
  const [search, setSearch] = useState("");
  const [scan, setScan] = useState("");
  const [tenders, setTenders] = useState<Tender[]>([]);
  const [tenderAmount, setTenderAmount] = useState("");
  const [showKeypad, setShowKeypad] = useState(false);
  const [cashType, setCashType] = useState("in");
  const [cashAmount, setCashAmount] = useState("");
  const [cashReason, setCashReason] = useState("");
  const [countedCash, setCountedCash] = useState("");
  const [report, setReport] = useState<PosShiftReport | null>(null);
  const session = useSessionStore((state) => state.session);
  const scope = `${session?.tenant_id ?? "anonymous"}:${session?.membership_id ?? "anonymous"}`;
  const [queue, setQueue] = useState<QueuedSale[]>(() => readQueue(scope));
  const [online, setOnline] = useState(() => (typeof navigator === "undefined" ? true : navigator.onLine));
  const [syncing, setSyncing] = useState(false);
  const [taxInclusive, setTaxInclusive] = useState(false);
  useUnsavedChanges(
    cart.length > 0 ||
      tenders.length > 0 ||
      tenderAmount.trim() !== "" ||
      cashAmount.trim() !== "" ||
      cashReason.trim() !== "" ||
      countedCash.trim() !== "",
  );
  const [folioId, setFolioId] = useState("");
  const [discountAmount, setDiscountAmount] = useState("");
  const [saleToVoid, setSaleToVoid] = useState<HeldSaleRow | null>(null);
  const [tipAmount, setTipAmount] = useState("");
  const [serviceCharge, setServiceCharge] = useState("");
  const [returnSale, setReturnSale] = useState<PosSaleDetail | null>(null);
  const [returnQuantities, setReturnQuantities] = useState<Record<string, string>>({});
  const [returnReason, setReturnReason] = useState("");
  const [showNewItem, setShowNewItem] = useState(false);
  const [newItem, setNewItem] = useState({ code: "", name: "", price: "", property_id: "", outlet_id: "" });
  const scanRef = useRef<HTMLInputElement>(null);
  const debouncedSearch = useDebouncedValue(search, 200);

  const properties = useQuery({ queryKey: ["properties"], queryFn: () => listProperties(token) });
  const outlets = useQuery({ queryKey: ["outlets"], queryFn: () => listOutlets(token) });
  const terminals = useQuery({
    queryKey: ["pos-terminals"],
    queryFn: () => listPosTerminals(token),
    refetchInterval: 30_000,
  });
  const products = useQuery({
    queryKey: ["pos-products"],
    queryFn: () => listPosProducts(token),
    refetchInterval: 60_000,
  });
  const createItemMutation = useMutation({
    mutationFn: () =>
      createMenuItem(token, {
        code: newItem.code.trim(),
        name: newItem.name.trim(),
        property_id: newItem.property_id,
        outlet_id: newItem.outlet_id,
        price: newItem.price.trim() || undefined,
      }),
    onSuccess: () => {
      setNewItem({ code: "", name: "", price: "", property_id: propertyId ?? "", outlet_id: "" });
      setShowNewItem(false);
      toast(t("pos.itemCreated"), "success");
      void queryClient.invalidateQueries({ queryKey: ["pos-products"] });
      void queryClient.invalidateQueries({ queryKey: ["menu-items"] });
    },
  });
  const permissions = useQuery({ queryKey: ["permissions"], queryFn: () => getPermissions(token) });
  const can = (code: string) => (permissions.data ?? []).includes(code);

  const propertyId = storedPropertyId ?? properties.data?.[0]?.id ?? null;
  const propertyName = (properties.data ?? []).find((p) => p.id === propertyId)?.name;
  const terminal = (terminals.data ?? []).find((row) => row.id === terminalId) ?? terminals.data?.[0] ?? null;
  const shiftId = terminal?.open_shift_id ?? null;

  const shift = useQuery({
    queryKey: ["pos-shift", shiftId],
    queryFn: () => getPosShift(token, shiftId!),
    enabled: Boolean(shiftId),
    refetchInterval: 15_000,
  });

  const recentSales = useQuery({
    queryKey: ["pos-sales", terminal?.id],
    queryFn: () => listPosSales(token, terminal?.id, 8),
    enabled: Boolean(terminal),
    refetchInterval: 30_000,
  });
  const posConfig = useQuery({ queryKey: ["pos-config"], queryFn: () => getPosConfig(token) });
  const heldSales = useQuery({
    queryKey: ["pos-held-sales", terminal?.id],
    queryFn: () => listHeldSales(token, terminal?.id),
    enabled: Boolean(terminal),
    refetchInterval: 15_000,
  });
  const canReadFolios = (permissions.data ?? []).includes("guests.folio.read");
  const folios = useQuery({
    queryKey: ["folios"],
    queryFn: () => listFolios(token),
    enabled: canReadFolios,
    refetchInterval: 60_000,
  });
  const openFolios = useMemo(
    () => (folios.data ?? []).filter((row) => row.status === "open" && (!propertyId || row.property_id === propertyId)),
    [folios.data, propertyId],
  );
  const pendingRefunds = useQuery({
    queryKey: ["pos-refunds", "pending"],
    queryFn: () => listPosRefunds(token, "pending"),
    refetchInterval: 30_000,
  });

  useEffect(() => {
    if (!folioId || !folios.data) {
      return;
    }
    if (!openFolios.some((row) => row.id === folioId)) {
      setFolioId("");
    }
  }, [openFolios, folios.data, folioId]);

  const subtotal = useMemo(() => cart.reduce((sum, line) => sum + Number(line.unitPrice) * line.quantity, 0), [cart]);
  const paid = tenders.reduce((sum, tender) => sum + tender.amount, 0);
  const due = Math.max(
    0,
    subtotal + (Number(tipAmount) || 0) + (Number(serviceCharge) || 0) - (Number(discountAmount) || 0),
  );
  const remaining = Math.max(0, due - paid);
  const roomChargeNeedsFolio =
    tenders.length > 0 ? tenders.some((tender) => tender.method === "room_charge") : paymentMethod === "room_charge";
  const roomChargeBlocked = roomChargeNeedsFolio && !folioId;

  const filteredProducts = useMemo(() => {
    const needle = debouncedSearch.trim().toLowerCase();
    const rows = products.data ?? [];
    if (!needle) {
      return rows;
    }
    return rows.filter((row) => row.name.toLowerCase().includes(needle) || row.code.toLowerCase().includes(needle));
  }, [products.data, debouncedSearch]);

  const openShift = useMutation({
    mutationFn: () => openPosShift(token, terminal!.id, openingFloat || "0"),
    onSuccess: () => {
      toast(t("pos.shiftOpened"), "success");
      void queryClient.invalidateQueries({ queryKey: ["pos-terminals"] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  async function submitSale(sale: QueuedSale): Promise<{ number: string; total: string }> {
    // The client key makes every replay step idempotent: the sale via the
    // Idempotency-Key header, lines and payments via their own keys.
    const created = await openPosSale(
      token,
      {
        terminal_id: sale.terminalId,
        shift_id: sale.shiftId,
        property_id: sale.propertyId,
        tax_inclusive: sale.taxInclusive,
        ...(sale.guestFolioId ? { guest_folio_id: sale.guestFolioId } : {}),
      },
      sale.clientKey,
    );
    for (const [index, line] of sale.lines.entries()) {
      await addPosSaleLine(token, created.id, {
        description: line.description,
        quantity: String(line.quantity),
        unit_price: line.unitPrice,
        idempotency_key: `${sale.clientKey}-l${index}`,
        ...(line.menuItemId ? { menu_item_id: line.menuItemId } : {}),
        ...(line.inventoryItemId ? { inventory_item_id: line.inventoryItemId } : {}),
      });
    }
    if (sale.discount > 0) {
      await applyPosDiscount(token, created.id, sale.discount.toFixed(2));
    }
    if (sale.tipAmount > 0 || sale.serviceCharge > 0) {
      await applyPosAdjustments(token, created.id, {
        ...(sale.tipAmount > 0 ? { tip_amount: sale.tipAmount.toFixed(2) } : {}),
        ...(sale.serviceCharge > 0 ? { service_charge_amount: sale.serviceCharge.toFixed(2) } : {}),
      });
    }
    let outstanding =
      sale.lines.reduce((sum, line) => sum + Number(line.unitPrice) * line.quantity, 0) +
      sale.tipAmount +
      sale.serviceCharge;
    const total = outstanding.toFixed(2);
    for (const [index, tender] of sale.tenders.entries()) {
      const amount = Math.min(tender.amount, outstanding);
      if (amount <= 0) {
        break;
      }
      await takePosPayment(token, created.id, {
        method: tender.method,
        amount: amount.toFixed(2),
        idempotency_key: `${sale.clientKey}-p${index}`,
      });
      outstanding -= amount;
    }
    return { number: created.sale_number, total };
  }

  const checkout = useMutation({
    mutationFn: async () => {
      if (!terminal) {
        throw new Error(t("pos.needTerminal"));
      }
      if (!shiftId) {
        throw new Error(t("pos.needShift"));
      }
      if (!propertyId) {
        throw new Error(t("pos.needProperty"));
      }
      const sale: QueuedSale = {
        clientKey: newClientKey(),
        createdAt: new Date().toISOString(),
        terminalId: terminal.id,
        shiftId,
        propertyId,
        lines: cart.map((line) => ({
          description: line.description,
          quantity: line.quantity,
          unitPrice: line.unitPrice,
          menuItemId: line.productId || undefined,
          inventoryItemId: line.inventoryItemId,
        })),
        tenders:
          tenders.length > 0
            ? tenders.map((tender) => ({ method: tender.method, amount: tender.amount }))
            : [{ method: paymentMethod, amount: due }],
        taxInclusive,
        guestFolioId: folioId || null,
        discount: Number(discountAmount) || 0,
        tipAmount: Number(tipAmount) || 0,
        serviceCharge: Number(serviceCharge) || 0,
      };
      const method = sale.tenders.map((tender) => tender.method).join(" + ");
      const queuedResult = {
        number: t("pos.queuedLocal"),
        total: due.toFixed(2),
        method,
        lines: cart,
        queued: true,
      };
      if (!online) {
        setQueue(enqueueSale(scope, sale));
        return queuedResult;
      }
      try {
        return { ...(await submitSale(sale)), method, lines: cart, queued: false };
      } catch (error) {
        if (isNetworkError(error)) {
          setQueue(enqueueSale(scope, sale));
          return queuedResult;
        }
        throw error;
      }
    },
    onSuccess: (result) => {
      setCart([]);
      setTenders([]);
      setFolioId("");
      setTenderAmount("");
      setTipAmount("");
      setServiceCharge("");
      setLastSale(result);
      toast(
        result.queued ? t("pos.queuedOffline") : t("pos.saleComplete", { number: result.number }),
        result.queued ? "info" : "success",
      );
      void queryClient.invalidateQueries({ queryKey: ["pos-sales"] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  async function syncQueue() {
    if (syncing || queue.length === 0) {
      return;
    }
    setSyncing(true);
    try {
      for (const sale of [...queue]) {
        try {
          const result = await submitSale(sale);
          setQueue(dequeueSale(scope, sale.clientKey));
          toast(t("pos.synced", { number: result.number }), "success");
        } catch (error) {
          if (!isNetworkError(error)) {
            toast(error instanceof Error ? error.message : t("ui.somethingWrong"), "error");
          }
          break;
        }
      }
      void queryClient.invalidateQueries({ queryKey: ["pos-sales"] });
    } finally {
      setSyncing(false);
    }
  }

  useEffect(() => {
    function goOnline() {
      setOnline(true);
      void syncQueue();
    }
    function goOffline() {
      setOnline(false);
    }
    window.addEventListener("online", goOnline);
    window.addEventListener("offline", goOffline);
    return () => {
      window.removeEventListener("online", goOnline);
      window.removeEventListener("offline", goOffline);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [queue, syncing, online]);

  const recordCash = useMutation({
    mutationFn: () =>
      recordPosCashMovement(token, shiftId!, {
        movement_type: cashType,
        amount: cashAmount,
        reason: cashReason,
      }),
    onSuccess: () => {
      setCashAmount("");
      setCashReason("");
      toast(t("pos.cashRecorded"), "success");
      void queryClient.invalidateQueries({ queryKey: ["pos-shift", shiftId] });
      void loadReport("z");
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  const closeShift = useMutation({
    mutationFn: () => closePosShift(token, shiftId!, countedCash),
    onSuccess: (row) => {
      setCountedCash("");
      toast(t("pos.shiftClosed", { variance: formatMoney(row.cash_variance ?? "0") }), "success");
      void queryClient.invalidateQueries({ queryKey: ["pos-terminals"] });
      void queryClient.invalidateQueries({ queryKey: ["pos-shift", shiftId] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  const voidSale = useMutation({
    mutationFn: (saleId: string) => voidPosSale(token, saleId),
    onSuccess: () => {
      toast(t("pos.saleVoided"), "success");
      void queryClient.invalidateQueries({ queryKey: ["pos-held-sales"] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  async function reprintSale(row: PosSaleHistoryRow) {
    if (!row.receipt_id) {
      return;
    }
    try {
      const payload = await reprintPosReceipt(token, row.receipt_id);
      setLastSale({
        number: payload.sale_number,
        total: payload.total,
        method: payload.payments.map((payment) => payment.method).join(" + "),
        lines: payload.lines.map((line) => ({
          key: line.id,
          productId: "",
          description: line.description,
          quantity: Number(line.quantity),
          unitPrice: line.unit_price,
        })),
      });
      print();
    } catch (error) {
      toast(error instanceof Error ? error.message : t("ui.somethingWrong"), "error");
    }
  }

  async function loadReport(kind: "x" | "z") {
    try {
      setReport(await getPosShiftReport(token, shiftId!, kind));
    } catch (error) {
      toast(error instanceof Error ? error.message : t("ui.somethingWrong"), "error");
    }
  }

  const setupRoles = useMutation({
    mutationFn: () => ensurePosRoles(token),
    onSuccess: (rows) => toast(t("pos.rolesReady", { count: rows.length }), "success"),
    onError: (error: Error) => toast(error.message, "error"),
  });

  const holdSale = useMutation({
    mutationFn: async () => {
      if (!terminal || !shiftId || !propertyId) {
        throw new Error(t("pos.needShift"));
      }
      const sale = await openPosSale(
        token,
        { terminal_id: terminal.id, shift_id: shiftId, property_id: propertyId, tax_inclusive: taxInclusive },
        newClientKey(),
      );
      for (const [index, line] of cart.entries()) {
        await addPosSaleLine(token, sale.id, {
          description: line.description,
          quantity: String(line.quantity),
          unit_price: line.unitPrice,
          idempotency_key: `${sale.id}-l${index}`,
          ...(line.inventoryItemId ? { inventory_item_id: line.inventoryItemId } : {}),
        });
      }
      return holdPosSale(token, sale.id, { label: sale.sale_number });
    },
    onSuccess: () => {
      setCart([]);
      setTenders([]);
      toast(t("pos.heldSale"), "success");
      void queryClient.invalidateQueries({ queryKey: ["pos-held-sales"] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  async function resumeHeld(row: HeldSaleRow) {
    if (!terminal || !shiftId) {
      toast(t("pos.needShift"), "error");
      return;
    }
    try {
      await resumePosSale(token, row.held_sale_id, { terminal_id: terminal.id, shift_id: shiftId });
      const detail = await getPosSale(token, row.sale_id);
      setCart(
        detail.lines
          .filter((line) => line.status === "active")
          .map((line) => ({
            key: line.id,
            productId: "",
            description: line.description,
            quantity: Number(line.quantity),
            unitPrice: line.unit_price,
          })),
      );
      toast(t("pos.resumed"), "success");
      void queryClient.invalidateQueries({ queryKey: ["pos-held-sales"] });
    } catch (error) {
      toast(error instanceof Error ? error.message : t("ui.somethingWrong"), "error");
    }
  }

  const requestRefund = useMutation({
    mutationFn: async () => {
      if (!returnSale) {
        throw new Error(t("pos.noReturnSelected"));
      }
      const lines = returnSale.lines
        .map((line) => ({ sale_line_id: line.id, quantity: Number(returnQuantities[line.id]) || 0 }))
        .filter((line) => line.quantity > 0)
        .map((line) => ({ sale_line_id: line.sale_line_id, quantity: line.quantity.toFixed(4) }));
      if (lines.length === 0) {
        throw new Error(t("pos.noReturnQuantity"));
      }
      return createPosRefund(token, returnSale.id, {
        reason: returnReason,
        receipt_id: returnSale.receipt_id ?? undefined,
        lines,
      });
    },
    onSuccess: () => {
      setReturnSale(null);
      setReturnQuantities({});
      setReturnReason("");
      toast(t("pos.refundRequested"), "success");
      void queryClient.invalidateQueries({ queryKey: ["pos-refunds"] });
    },
  });

  const decideRefund = useMutation({
    mutationFn: ({ id, approve }: { id: string; approve: boolean }) => decidePosRefund(token, id, approve),
    onSuccess: (_data, variables) => {
      toast(variables.approve ? t("pos.refundApproved") : t("pos.refundRejected"), "success");
      void queryClient.invalidateQueries({ queryKey: ["pos-refunds"] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  async function openReturn(row: PosSaleHistoryRow) {
    try {
      setReturnSale(await getPosSale(token, row.id));
      setReturnQuantities({});
      setReturnReason("");
    } catch (error) {
      toast(error instanceof Error ? error.message : t("ui.somethingWrong"), "error");
    }
  }

  // Counter-speed keys: F2 scan, Ctrl/Cmd+Enter charge, +/- last line quantity.
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
        event.preventDefault();
        if (cart.length > 0 && !checkout.isPending) {
          checkout.mutate();
        }
        return;
      }
      if (event.key === "F2") {
        event.preventDefault();
        scanRef.current?.focus();
        return;
      }
      const target = event.target as HTMLElement | null;
      const typing = ["INPUT", "TEXTAREA", "SELECT"].includes(target?.tagName ?? "");
      if (!typing && cart.length > 0 && (event.key === "+" || event.key === "-")) {
        event.preventDefault();
        changeQuantity(cart[cart.length - 1].key, event.key === "+" ? 1 : -1);
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cart, checkout.isPending]);

  function addToCart(product: PosProductRow) {
    setCart((current) => {
      const existing = current.find((line) => line.productId === product.id);
      if (existing) {
        return current.map((line) => (line.productId === product.id ? { ...line, quantity: line.quantity + 1 } : line));
      }
      return [...current, toCartLine(product)];
    });
  }

  function changeQuantity(key: string, delta: number) {
    setCart((current) =>
      current
        .map((line) => (line.key === key ? { ...line, quantity: line.quantity + delta } : line))
        .filter((line) => line.quantity > 0),
    );
  }

  function submitScan(event: React.FormEvent) {
    event.preventDefault();
    const code = scan.trim().toLowerCase();
    if (!code) {
      return;
    }
    // Barcode/QR scanners behave like a keyboard: the code arrives, then Enter.
    const product = (products.data ?? []).find((row) => row.code.toLowerCase() === code);
    if (product) {
      addToCart(product);
      setScan("");
    } else {
      toast(t("pos.scanUnknown", { code: scan.trim() }), "error");
    }
    scanRef.current?.focus();
  }

  function pressKeypad(key: string) {
    if (key === "back") {
      setTenderAmount((value) => value.slice(0, -1));
      return;
    }
    if (key === "clear") {
      setTenderAmount("");
      return;
    }
    if (key === "exact") {
      setTenderAmount(remaining.toFixed(2));
      return;
    }
    if (key === ".") {
      setTenderAmount((value) => (value.includes(".") ? value : `${value || "0"}.`));
      return;
    }
    setTenderAmount((value) => `${value}${key}`);
  }

  function addTender() {
    const amount = Number(tenderAmount || remaining);
    if (!Number.isFinite(amount) || amount <= 0) {
      toast(t("pos.tenderPositive"), "error");
      return;
    }
    if (amount > remaining + 0.0001) {
      toast(t("pos.tenderTooMuch", { amount: formatMoney(remaining) }), "error");
      return;
    }
    tenderCounter += 1;
    setTenders((current) => [...current, { key: `tender-${tenderCounter}`, method: paymentMethod, amount }]);
    setTenderAmount("");
  }

  const terminalError = terminals.error;
  const productError = products.error;

  return (
    <div className="grid gap-4">
      <PageHeader title={t("pos.title")} subtitle={t("pos.subtitle")} />

      {(!online || queue.length > 0) && (
        <div
          role="status"
          className="flex flex-wrap items-center gap-3 rounded-card border border-accent/40 bg-accent-soft px-3 py-2 text-sm text-ink"
        >
          <span className="font-medium">{online ? t("pos.online") : t("pos.offline")}</span>
          <span>{t("pos.queueCount", { count: queue.length })}</span>
          {queue.length > 0 && (
            <Button
              variant="secondary"
              className="min-h-10"
              disabled={syncing || !online}
              onClick={() => void syncQueue()}
            >
              {syncing ? t("pos.syncing") : t("pos.syncNow")}
            </Button>
          )}
        </div>
      )}

      <div className="flex flex-wrap items-end gap-3 rounded-card border border-line bg-surface p-3 shadow-card">
        <label className="grid gap-1 text-sm font-medium">
          {t("pos.terminal")}
          <Select
            className="min-h-11 min-w-52"
            value={terminal?.id ?? ""}
            onChange={(event) => setTerminalId(event.target.value)}
          >
            {(terminals.data ?? []).map((row) => (
              <option key={row.id} value={row.id}>
                {row.name} ({row.code})
              </option>
            ))}
          </Select>
        </label>
        <Badge variant="success" className="mb-2.5">{t("pos.live")}</Badge>
        {terminal && !shiftId && (
          <>
            <label className="grid gap-1 text-sm font-medium">
              {t("pos.openingFloat")}
              <Input
                className="min-h-11 w-32"
                inputMode="decimal"
                value={openingFloat}
                onChange={(event) => setOpeningFloat(event.target.value)}
              />
            </label>
            <Button
              className="min-h-11"
              variant="secondary"
              disabled={openShift.isPending}
              onClick={() => openShift.mutate()}
            >
              {t("pos.openShift")}
            </Button>
          </>
        )}
        {terminal && shiftId && (
          <span className="rounded-full bg-brand-soft px-3 py-1.5 text-xs font-medium text-brand-strong">
            {t("pos.shiftOpen")}
          </span>
        )}
        <label className="flex min-h-11 cursor-pointer items-center gap-2.5 text-sm text-muted">
          <Checkbox
            checked={taxInclusive}
            onChange={(event) => setTaxInclusive(event.target.checked)}
          />
          {t("pos.taxInclusive")}
        </label>
        {can("pos.terminal.manage") && (
          <Button variant="ghost" disabled={setupRoles.isPending} onClick={() => setupRoles.mutate()}>
            {t("pos.setupRoles")}
          </Button>
        )}
        {terminalError && <InlineError error={terminalError} onRetry={() => void terminals.refetch()} />}
      </div>

      {terminal && shiftId && (
        <div className="grid gap-2 rounded-card border border-line bg-surface p-3 shadow-card">
          <div className="flex flex-wrap items-center gap-3 text-sm">
            <span className="font-medium text-ink">{t("pos.drawer")}</span>
            <span className="text-muted">
              {t("pos.expectedCash")}{" "}
              <strong className="tabular-nums text-ink">{formatMoney(shift.data?.expected_cash ?? "0")}</strong>
            </span>
            <span className="text-xs text-muted">
              {t("pos.cashBreakdown", {
                payments: formatMoney(shift.data?.cash_payments ?? "0"),
                cashIn: formatMoney(shift.data?.cash_in ?? "0"),
                cashOut: formatMoney(shift.data?.cash_out ?? "0"),
              })}
            </span>
          </div>
          {can("pos.shift.close") && (
            <div className="flex flex-wrap items-end gap-3">
              <div className="w-full sm:w-36">
                <Field label={t("pos.cashMovementType")}>
                  <Select
                    value={cashType}
                    onChange={(event) => setCashType(event.target.value)}
                  >
                    <option value="in">{t("pos.cashIn")}</option>
                    <option value="out">{t("pos.cashOut")}</option>
                    <option value="drop">{t("pos.cashDrop")}</option>
                    <option value="payout">{t("pos.cashPayout")}</option>
                  </Select>
                </Field>
              </div>
              <div className="w-full sm:w-28">
                <Field label={t("pos.cashAmount")}>
                  <Input
                    inputMode="decimal"
                    value={cashAmount}
                    onChange={(event) => setCashAmount(event.target.value)}
                  />
                </Field>
              </div>
              <div className="w-full sm:w-52">
                <Field label={t("pos.cashReason")}>
                  <Input
                    value={cashReason}
                    onChange={(event) => setCashReason(event.target.value)}
                  />
                </Field>
              </div>
              <Button
                variant="secondary"
                disabled={!cashAmount || !cashReason || recordCash.isPending}
                onClick={() => recordCash.mutate()}
              >
                {t("pos.recordCash")}
              </Button>
              <span className="mx-1 hidden h-11 self-end border-l border-line lg:block" aria-hidden="true" />
              <div className="w-full sm:w-32">
                <Field label={t("pos.countedCash")}>
                  <Input
                    inputMode="decimal"
                    value={countedCash}
                    onChange={(event) => setCountedCash(event.target.value)}
                  />
                </Field>
              </div>
              <Button
                variant="secondary"
                disabled={countedCash === "" || closeShift.isPending}
                onClick={() => closeShift.mutate()}
              >
                {t("pos.closeShift")}
              </Button>
              <Button variant="secondary" onClick={() => void loadReport("x")}>
                {t("pos.xReport")}
              </Button>
              <Button
                variant="secondary"
                disabled={shift.data?.status !== "closed"}
                onClick={() => void loadReport("z")}
              >
                {t("pos.zReport")}
              </Button>
            </div>
          )}
          {recordCash.error && <InlineError error={recordCash.error} />}
          {closeShift.error && <InlineError error={closeShift.error} />}
          {shift.error && <InlineError error={shift.error} onRetry={() => void shift.refetch()} />}
        </div>
      )}

      {report && (
        <div className="grid gap-2 rounded-card border border-line bg-surface p-3 text-sm shadow-card">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <strong>{t("pos.reportTitle", { kind: report.kind, terminal: report.terminal_code ?? "" })}</strong>
            <Button variant="secondary" onClick={reportPrint.print}>
              <Printer size={14} aria-hidden="true" /> {t("pos.printReport")}
            </Button>
          </div>
          <dl className="grid grid-cols-2 gap-x-4 gap-y-1 sm:grid-cols-4">
            {(
              [
                [t("pos.salesCount"), String(report.sales_count)],
                [t("pos.netSales"), formatMoney(report.net_sales)],
                [t("pos.taxTotal"), formatMoney(report.tax)],
                [t("pos.paymentTotal"), formatMoney(report.payment_total)],
                [t("pos.refundsTotal"), formatMoney(report.refunds_amount)],
                [t("pos.expectedCash"), formatMoney(report.expected_cash)],
                [t("pos.countedCash"), report.counted_cash ? formatMoney(report.counted_cash) : "—"],
                [t("pos.variance"), report.cash_variance ? formatMoney(report.cash_variance) : "—"],
              ] as [string, string][]
            ).map(([label, value]) => (
              <div key={label} className="grid">
                <dt className="text-xs text-muted">{label}</dt>
                <dd className="tabular-nums">{value}</dd>
              </div>
            ))}
          </dl>
          <div>
            <p className="text-xs text-muted">{t("pos.paymentMix")}</p>
            {Object.entries(report.payments).map(([method, entry]) => (
              <div key={method} className="flex justify-between text-xs">
                <span className="capitalize">{method.replace("_", " ")}</span>
                <span className="tabular-nums">
                  {entry.count} × {formatMoney(entry.amount)}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-[1fr_22rem]">
        <section className="grid content-start gap-2" aria-label={t("pos.products")}>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="type-heading text-ink">{t("pos.products")}</h2>
            <Button
              variant="secondary"
              className="min-h-10 px-4 text-xs"
              aria-expanded={showNewItem}
              onClick={() => {
                if (!showNewItem) {
                  setNewItem({ code: "", name: "", price: "", property_id: propertyId ?? "", outlet_id: "" });
                }
                setShowNewItem((value) => !value);
              }}
            >
              {t("pos.newItem")}
            </Button>
          </div>
          {showNewItem && (
            <div id="pos-new-item" className="grid max-w-2xl gap-3 rounded-card border border-line bg-surface p-4">
              <div className="grid gap-3 sm:grid-cols-2">
                <Field label={t("common.code")}>
                  <Input
                    value={newItem.code}
                    onChange={(event) => setNewItem({ ...newItem, code: event.target.value })}
                  />
                </Field>
                <Field label={t("common.name")}>
                  <Input
                    value={newItem.name}
                    onChange={(event) => setNewItem({ ...newItem, name: event.target.value })}
                  />
                </Field>
                <Field label={t("common.price")}>
                  <Input
                    type="number"
                    min="0"
                    step="0.01"
                    inputMode="decimal"
                    value={newItem.price}
                    onChange={(event) => setNewItem({ ...newItem, price: event.target.value })}
                  />
                </Field>
              </div>
              {properties.error && <InlineError error={properties.error} onRetry={() => void properties.refetch()} />}
              {outlets.error && <InlineError error={outlets.error} onRetry={() => void outlets.refetch()} />}
              <div className="grid gap-3 sm:grid-cols-2">
                <EntitySelect
                  label={t("common.property")}
                  options={(properties.data ?? []).map((p) => ({ value: p.id, label: p.name, description: p.code }))}
                  value={newItem.property_id}
                  onChange={(property_id) => setNewItem({ ...newItem, property_id, outlet_id: "" })}
                  disabled={properties.isLoading || Boolean(properties.error)}
                  emptyMessage={properties.isLoading ? t("common.loading") : "No properties found."}
                  emptyAction={properties.error ? undefined : <a href="#properties" className="font-medium text-brand-strong underline">Create a property</a>}
                />
                <EntitySelect
                  label={t("restaurant.outlet")}
                  options={(outlets.data ?? [])
                    .filter((o) => !newItem.property_id || o.property_id === newItem.property_id)
                    .map((o) => ({ value: o.id, label: o.name, description: o.code }))}
                  value={newItem.outlet_id}
                  onChange={(outlet_id) => setNewItem({ ...newItem, outlet_id })}
                  disabled={outlets.isLoading || !newItem.property_id || Boolean(outlets.error)}
                  emptyMessage={
                    outlets.isLoading
                      ? t("common.loading")
                      : newItem.property_id
                        ? "No outlets configured for this property yet. Ask an administrator to add an outlet."
                        : "Select a property first."
                  }
                />
              </div>
              <div className="flex flex-wrap items-center gap-3">
                <Button
                  disabled={createItemMutation.isPending || !newItem.code.trim() || !newItem.name.trim() || !newItem.property_id || !newItem.outlet_id}
                  onClick={() => createItemMutation.mutate()}
                >
                  {t("pos.createItem")}
                </Button>
              </div>
              {createItemMutation.error && <InlineError error={createItemMutation.error} />}
            </div>
          )}
          {products.isLoading ? (
            <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
              {Array.from({ length: 6 }).map((_, index) => (
                <Skeleton key={index} className="h-20" />
              ))}
            </div>
          ) : productError ? (
            <InlineError error={productError} onRetry={() => void products.refetch()} />
          ) : (products.data ?? []).length === 0 ? (
            <EmptyState title={t("pos.emptyProducts")} description={t("pos.emptyProductsDesc")} />
          ) : (
            <div className="grid gap-2">
              <div className="flex flex-wrap gap-2">
                <Input
                  aria-label={t("pos.searchProducts")}
                  placeholder={t("pos.searchProducts")}
                  className="max-w-xs"
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                />
                <form onSubmit={submitScan} className="flex min-w-52 flex-1 gap-2">
                  <Input
                    ref={scanRef}
                    aria-label={t("pos.scan")}
                    placeholder={t("pos.scan")}
                    value={scan}
                    onChange={(event) => setScan(event.target.value)}
                  />
                </form>
              </div>
              {filteredProducts.length === 0 ? (
                <p className="py-6 text-center text-sm text-muted">{t("pos.noMatches", { query: debouncedSearch })}</p>
              ) : (
                <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
                  {filteredProducts.map((product) => (
                    <button
                      key={product.id}
                      type="button"
                      onClick={() => addToCart(product)}
                      className="grid min-h-20 content-between gap-2 rounded-card border border-line bg-surface p-3 text-left shadow-card transition-all hover:border-brand/40 hover:bg-brand-soft/30 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand active:scale-[0.99]"
                    >
                      <span className="font-medium text-ink">{product.name}</span>
                      <span className="text-sm font-semibold tabular-nums text-brand-strong">
                        {formatMoney(product.price)}
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}
        </section>

        <aside className="grid content-start gap-3 rounded-card border border-line bg-surface p-3 shadow-card">
          <header className="flex items-center gap-2">
            <ShoppingBag size={16} aria-hidden="true" className="text-brand-strong" />
            <h2 className="font-display text-lg font-semibold text-ink">{t("pos.cart")}</h2>
            <span className="ml-auto rounded-full bg-canvas px-2 py-0.5 text-xs font-medium text-muted">
              {cart.length}
            </span>
          </header>

          {cart.length === 0 ? (
            <p className="py-6 text-center text-sm text-muted">{t("pos.emptyCart")}</p>
          ) : (
            <ul className="grid gap-5 border-b border-line pb-2">
              {cart.map((line) => (
                <li key={line.key} className="grid grid-cols-[1fr_auto] gap-2">
                  <span className="min-w-0">
                    <span className="block truncate text-sm font-medium text-ink">{line.description}</span>
                    <span className="text-xs text-muted">
                      {line.quantity} × {formatMoney(line.unitPrice)}
                    </span>
                  </span>
                  <span className="flex items-center gap-1">
                    <Button
                      variant="secondary"
                      className="h-11 w-11 p-0"
                      aria-label={t("pos.decrease", { name: line.description })}
                      onClick={() => changeQuantity(line.key, -1)}
                    >
                      <Minus size={16} aria-hidden="true" />
                    </Button>
                    <span className="w-6 text-center text-sm tabular-nums">{line.quantity}</span>
                    <Button
                      variant="secondary"
                      className="h-11 w-11 p-0"
                      aria-label={t("pos.increase", { name: line.description })}
                      onClick={() => changeQuantity(line.key, 1)}
                    >
                      <Plus size={16} aria-hidden="true" />
                    </Button>
                    <Button
                      variant="ghost"
                      className="h-11 w-11 p-0 text-danger"
                      aria-label={t("pos.remove", { name: line.description })}
                      onClick={() => setCart((current) => current.filter((item) => item.key !== line.key))}
                    >
                      <Trash2 size={15} aria-hidden="true" />
                    </Button>
                  </span>
                </li>
              ))}
            </ul>
          )}

          <div className="flex items-center justify-between text-sm">
            <span className="text-muted">{t("pos.total")}</span>
            <strong className="font-display text-xl tabular-nums text-ink">{formatMoney(subtotal)}</strong>
          </div>

          {tenders.length > 0 && (
            <ul className="grid gap-1 border-b border-line pb-2 text-sm">
              {tenders.map((tender) => (
                <li key={tender.key} className="flex items-center justify-between gap-2">
                  <span className="capitalize text-muted">{tender.method.replace("_", " ")}</span>
                  <span className="tabular-nums">{formatMoney(tender.amount)}</span>
                  <Button
                    variant="ghost"
                    className="h-10 min-h-10 w-10 p-0 text-danger"
                    aria-label={t("pos.removeTender", { method: tender.method })}
                    onClick={() => setTenders((current) => current.filter((item) => item.key !== tender.key))}
                  >
                    <Trash2 size={14} aria-hidden="true" />
                  </Button>
                </li>
              ))}
            </ul>
          )}

          <div className="grid grid-cols-2 gap-2">
            <label className="grid gap-1 text-xs text-muted">
              {t("pos.discount")}
              <Input
                aria-label={t("pos.discount")}
                inputMode="decimal"
                className="min-h-11"
                disabled={!can("pos.discount.apply")}
                value={discountAmount}
                onChange={(event) => setDiscountAmount(event.target.value)}
              />
            </label>
            <label className="grid gap-1 text-xs text-muted">
              {t("pos.tip")}
              <Input
                aria-label={t("pos.tip")}
                inputMode="decimal"
                className="min-h-11"
                value={tipAmount}
                onChange={(event) => setTipAmount(event.target.value)}
              />
            </label>
            <label className="col-span-2 grid gap-1 text-xs text-muted">
              {t("pos.serviceCharge")}
              <span className="flex min-w-0 gap-1.5">
                <Input
                  aria-label={t("pos.serviceCharge")}
                  inputMode="decimal"
                  className="min-w-0 flex-1"
                  value={serviceCharge}
                  onChange={(event) => setServiceCharge(event.target.value)}
                />
                {[5, 10].map((percent) => (
                  <Button
                    key={percent}
                    variant="secondary"
                    className="shrink-0 px-3"
                    onClick={() => setServiceCharge(((subtotal * percent) / 100).toFixed(2))}
                  >
                    {percent}%
                  </Button>
                ))}
              </span>
            </label>
          </div>
          {posConfig.data && (
            <p className="text-xs text-muted">
              {t("pos.distributionNote", {
                tip: posConfig.data.tip_distribution,
                service: posConfig.data.service_charge_distribution,
              })}
            </p>
          )}

          <div className="flex items-center justify-between text-sm">
            <span className="text-muted">{tenders.length > 0 ? t("pos.remaining") : t("pos.total")}</span>
            <strong className="font-display text-xl tabular-nums text-ink">{formatMoney(remaining)}</strong>
          </div>

          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            <Field label={t("pos.tenderAmount")}>
              <Input
                inputMode="decimal"
                placeholder={formatMoney(remaining)}
                value={tenderAmount}
                onChange={(event) => setTenderAmount(event.target.value)}
              />
            </Field>
            <Field label={t("pos.paymentMethod")}>
              <Select
                value={paymentMethod}
                onChange={(event) => setPaymentMethod(event.target.value)}
              >
                <option value="cash">{t("pos.cash")}</option>
                <option value="card">{t("pos.card")}</option>
                <option value="room_charge">{t("pos.roomCharge")}</option>
                <option value="wallet">{t("pos.wallet")}</option>
              </Select>
            </Field>
          </div>
          <div className="grid gap-2">
            <Button
              variant="secondary"
              className="min-h-10 justify-self-start px-3 text-xs"
              aria-expanded={showKeypad}
              onClick={() => setShowKeypad((value) => !value)}
            >
              {t("pos.keypad")}
            </Button>
            {showKeypad && (
              <div
                role="group"
                aria-label={t("pos.keypad")}
                className="grid grid-cols-3 gap-1.5 rounded-card border border-line bg-surface p-2"
              >
                {["1", "2", "3", "4", "5", "6", "7", "8", "9", ".", "0", "back"].map((key) => (
                  <Button
                    key={key}
                    variant="secondary"
                    className="min-h-11 text-base tabular-nums"
                    aria-label={key === "back" ? t("pos.keypadBackspace") : key}
                    onClick={() => pressKeypad(key)}
                  >
                    {key === "back" ? "⌫" : key}
                  </Button>
                ))}
                <Button
                  variant="secondary"
                  className="min-h-11 text-xs"
                  onClick={() => pressKeypad("clear")}
                >
                  {t("pos.keypadClear")}
                </Button>
                <Button
                  variant="secondary"
                  className="col-span-2 min-h-11 text-xs"
                  onClick={() => pressKeypad("exact")}
                >
                  {t("pos.keypadExact")}
                </Button>
              </div>
            )}
          </div>
          <div className="grid gap-1">
            <span className="text-sm font-medium">{t("pos.guestFolio")}</span>
            {canReadFolios ? (
              <>
                {folios.isLoading && (
                  <p role="status" className="text-xs text-muted">
                    {t("pos.guestFolioLoading")}
                  </p>
                )}
                {folios.error && <InlineError error={folios.error} onRetry={() => void folios.refetch()} />}
                {folios.data && openFolios.length === 0 && (
                  <p className="text-xs text-muted">{t("pos.guestFolioEmpty")}</p>
                )}
                {openFolios.length > 0 && (
                  <EntitySelect
                    label={t("pos.guestFolio")}
                    options={openFolios.map((row) => ({
                      value: row.id,
                      label: `${row.code} · ${row.guest_name}`,
                      description: `${row.reservation_code ? `${row.reservation_code} · ` : ""}${t("common.balance", {
                        amount: formatMoney(row.balance),
                      })}`,
                    }))}
                    value={folioId}
                    onChange={setFolioId}
                    placeholder={t("pos.guestFolioPlaceholder")}
                  />
                )}
              </>
            ) : (
              <p className="text-xs text-muted">{t("pos.guestFolioNoAccess")}</p>
            )}
            <p className="text-xs text-muted">{t("pos.guestFolioHint")}</p>
            {roomChargeBlocked && (
              <p role="alert" className="text-xs text-danger">
                {t("pos.guestFolioRequired")}
              </p>
            )}
          </div>
          <Button
            variant="secondary"
            className="min-h-11"
            disabled={remaining <= 0 || !can("pos.payment.take") || (paymentMethod === "room_charge" && !folioId)}
            onClick={addTender}
          >
            {t("pos.addTender")}
          </Button>

          <Button
            className="min-h-12 text-base"
            disabled={
              cart.length === 0 ||
              checkout.isPending ||
              !can("pos.sale.create") ||
              !can("pos.payment.take") ||
              roomChargeBlocked ||
              (tenders.length > 0 && remaining > 0.0001)
            }
            onClick={() => checkout.mutate()}
          >
            {checkout.isPending
              ? t("pos.charging")
              : t("pos.charge", { amount: formatMoney(tenders.length > 0 ? paid : due) })}
          </Button>
          <Button
            variant="secondary"
            className="min-h-11"
            disabled={cart.length === 0 || !shiftId || holdSale.isPending}
            onClick={() => holdSale.mutate()}
          >
            {t("pos.holdSale")}
          </Button>
          <p className="text-xs text-muted">{t("pos.keyboardHint")}</p>

          {lastSale && (
            <div className="grid gap-2 rounded-control bg-brand-soft px-3 py-2 text-xs text-brand-strong">
              <p role="status">{t("pos.lastSale", { number: lastSale.number, total: formatMoney(lastSale.total) })}</p>
              <Button variant="secondary" className="min-h-10" onClick={print}>
                <Printer size={14} aria-hidden="true" /> {t("pos.printReceipt")}
              </Button>
            </div>
          )}

          <div className="grid gap-1 border-t border-line pt-2">
            <p className="text-xs font-medium text-muted">{t("pos.recentSales")}</p>
            {recentSales.error ? (
              <InlineError error={recentSales.error} onRetry={() => void recentSales.refetch()} />
            ) : recentSales.isLoading && !recentSales.data ? (
              <p role="status" className="px-2 py-1 text-xs text-muted">{t("common.loading")}</p>
            ) : (recentSales.data ?? []).length === 0 ? (
              <p className="px-2 text-xs text-muted">{t("pos.noSales")}</p>
            ) : (
              (recentSales.data ?? []).map((row) => (
                <div key={row.id} className="flex items-center gap-1">
                  <button
                    type="button"
                    disabled={!row.receipt_id}
                    onClick={() => void reprintSale(row)}
                    className="flex min-h-10 min-w-0 flex-1 items-center justify-between gap-2 rounded-control px-2 py-1.5 text-left text-xs transition-colors hover:bg-canvas focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand disabled:opacity-50"
                  >
                    <span className="truncate font-mono">{row.sale_number}</span>
                    <span className="shrink-0 tabular-nums text-muted">{formatMoney(row.total_amount)}</span>
                  </button>
                  <Button
                    variant="ghost"
                    className="min-h-10 px-2 text-xs"
                    disabled={row.status !== "completed"}
                    onClick={() => void openReturn(row)}
                  >
                    {t("pos.return")}
                  </Button>
                </div>
              ))
            )}
          </div>

          <div className="grid gap-1 border-t border-line pt-2">
            <p className="text-xs font-medium text-muted">{t("pos.held")}</p>
            {heldSales.error ? (
              <InlineError error={heldSales.error} onRetry={() => void heldSales.refetch()} />
            ) : heldSales.isLoading && !heldSales.data ? (
              <p role="status" className="px-2 py-1 text-xs text-muted">{t("common.loading")}</p>
            ) : (heldSales.data ?? []).length === 0 ? (
              <p className="px-2 text-xs text-muted">{t("pos.noHeld")}</p>
            ) : (
              (heldSales.data ?? []).map((row) => (
                <div key={row.held_sale_id} className="flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() => void resumeHeld(row)}
                    className="flex min-h-10 min-w-0 flex-1 items-center justify-between gap-2 rounded-control px-2 py-1.5 text-left text-xs transition-colors hover:bg-canvas focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
                  >
                    <span className="truncate" title={row.label}>{row.label}</span>
                    <span className="shrink-0 tabular-nums text-muted">{formatMoney(row.total_amount)}</span>
                  </button>
                  {can("pos.sale.void") && (
                    <Button variant="ghost" className="min-h-10 px-2 text-xs text-danger" onClick={() => setSaleToVoid(row)}>
                      {t("pos.void")}
                    </Button>
                  )}
                </div>
              ))
            )}
          </div>

          {((pendingRefunds.data ?? []).length > 0 || pendingRefunds.error) && (
            <div className="grid gap-1 border-t border-line pt-2">
              <p className="text-xs font-medium text-muted">{t("pos.pendingRefunds")}</p>
              {pendingRefunds.error && (
                <InlineError error={pendingRefunds.error} onRetry={() => void pendingRefunds.refetch()} />
              )}
              {(pendingRefunds.data ?? []).map((row: PosRefundRow) => (
                <div key={row.id} className="flex items-center gap-1 text-xs">
                  <span className="min-w-0 flex-1 truncate">
                    {row.sale_number} · {formatMoney(row.amount)}
                  </span>
                  {can("pos.refund.approve") && (
                    <>
                      <Button
                        variant="ghost"
                        className="min-h-10 px-2 text-xs"
                        disabled={decideRefund.isPending}
                        onClick={() => decideRefund.mutate({ id: row.id, approve: true })}
                      >
                        {t("pos.approve")}
                      </Button>
                      <Button
                        variant="ghost"
                        className="min-h-10 px-2 text-xs text-danger"
                        disabled={decideRefund.isPending}
                        onClick={() => decideRefund.mutate({ id: row.id, approve: false })}
                      >
                        {t("pos.reject")}
                      </Button>
                    </>
                  )}
                </div>
              ))}
            </div>
          )}
          {decideRefund.error && <InlineError error={decideRefund.error} />}
        </aside>
      </div>

      {printing && lastSale && (
        <PrintSection
          onClose={closePrint}
          title={t("pos.receiptTitle", { number: lastSale.number })}
          subtitle={terminal?.name ?? t("pos.sale")}
          documentNumber={lastSale.number}
          propertyName={propertyName}
          propertyDetail={terminal?.name ? `Terminal: ${terminal.name}` : undefined}
          meta={[
            { label: t("pos.sale"), value: lastSale.number },
            { label: t("pos.paymentMethod"), value: lastSale.method.replaceAll("_", " ") },
            { label: t("common.total"), value: formatMoney(lastSale.total) },
            { label: t("pos.items"), value: String(lastSale.lines.reduce((count, line) => count + line.quantity, 0)) },
          ]}
          footer={<span>Customer receipt — thank you for your visit.</span>}
        >
          <div className="mx-auto max-w-2xl overflow-x-auto rounded-xl border border-line">
            <table className="w-full border-collapse text-xs sm:text-sm">
              <thead className="bg-canvas/60">
                <tr>
                  <th className="px-2.5 py-3 text-left text-xs font-semibold uppercase tracking-[0.08em] text-muted sm:px-4">Item</th>
                  <th className="px-2.5 py-3 text-right text-xs font-semibold uppercase tracking-[0.08em] text-muted sm:px-4">Qty</th>
                  <th className="px-2.5 py-3 text-right text-xs font-semibold uppercase tracking-[0.08em] text-muted sm:px-4">Amount</th>
                </tr>
              </thead>
              <tbody>
                {lastSale.lines.map((line) => (
                  <tr key={line.key} className="border-t border-line">
                    <td className="px-2.5 py-3 text-ink sm:px-4">{line.description}</td>
                    <td className="px-2.5 py-3 text-right tabular-nums text-muted sm:px-4">{line.quantity}</td>
                    <td className="px-2.5 py-3 text-right font-medium tabular-nums text-ink sm:px-4">
                      {formatMoney(Number(line.unitPrice) * line.quantity)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="grid gap-2 border-t border-line bg-canvas/30 px-4 py-4">
              <div className="flex items-center justify-between gap-4 text-sm">
                <span className="text-muted">{t("pos.paymentMethod")}</span>
                <span className="font-medium capitalize text-ink">{lastSale.method.replaceAll("_", " ")}</span>
              </div>
              <div className="flex items-center justify-between gap-4 border-t border-line pt-2">
                <span className="text-sm font-semibold text-ink">{t("pos.total")}</span>
                <span className="font-display text-2xl font-semibold tabular-nums text-ink">{formatMoney(lastSale.total)}</span>
              </div>
            </div>
          </div>
        </PrintSection>
      )}

      <Modal
        open={returnSale !== null}
        onClose={() => setReturnSale(null)}
        title={t("pos.returnTitle", { number: returnSale?.sale_number ?? "" })}
      >
        {returnSale && (
          <div className="grid gap-3">
            <ul className="grid gap-2 text-sm">
              {returnSale.lines.map((line) => (
                <li key={line.id} className="grid gap-1">
                  <span>
                    {line.description}
                    <span className="block text-xs text-muted">
                      {t("pos.soldQuantity", { quantity: line.quantity })} · {formatMoney(line.unit_price)}
                    </span>
                  </span>
                  <Field label={t("pos.returnQuantityFor", { name: line.description })}>
                    <Input
                      inputMode="numeric"
                      className="w-20 text-right"
                      value={returnQuantities[line.id] ?? ""}
                      onChange={(event) =>
                        setReturnQuantities((current) => ({ ...current, [line.id]: event.target.value }))
                      }
                    />
                  </Field>
                </li>
              ))}
            </ul>
            <Field label={t("pos.returnReason")}>
              <Input
                value={returnReason}
                onChange={(event) => setReturnReason(event.target.value)}
              />
            </Field>
            {requestRefund.error && <InlineError error={requestRefund.error} />}
            <Button disabled={requestRefund.isPending || !returnReason.trim()} onClick={() => requestRefund.mutate()}>
              {t("pos.requestRefund")}
            </Button>
          </div>
        )}
      </Modal>

      <ConfirmDialog
        open={saleToVoid !== null}
        title={t("pos.voidTitle", { number: saleToVoid?.sale_number ?? "" })}
        description={t("pos.voidDescription")}
        confirmLabel={t("pos.void")}
        confirmVariant="danger"
        busy={voidSale.isPending}
        onCancel={() => setSaleToVoid(null)}
        onConfirm={() => {
          if (saleToVoid) {
            voidSale.mutate(saleToVoid.sale_id, { onSettled: () => setSaleToVoid(null) });
          }
        }}
      />

      {reportPrint.printing && !printing && report && (
        <PrintSection
          onClose={reportPrint.close}
          title={t("pos.reportTitle", { kind: report.kind, terminal: report.terminal_code ?? "" })}
          subtitle={report.terminal_code ? `Terminal ${report.terminal_code}` : "Shift report"}
          documentNumber={`${report.kind}-${report.terminal_code ?? "shift"}`}
          propertyName={propertyName}
          propertyDetail={report.terminal_code ? `Terminal: ${report.terminal_code}` : undefined}
          meta={[
            { label: t("pos.netSales"), value: formatMoney(report.net_sales) },
            { label: t("pos.expectedCash"), value: formatMoney(report.expected_cash) },
            { label: t("pos.countedCash"), value: report.counted_cash ? formatMoney(report.counted_cash) : "—" },
            { label: t("pos.variance"), value: report.cash_variance ? formatMoney(report.cash_variance) : "—" },
          ]}
          footer={<span>Point of sale report — internal use.</span>}
        >
          <div className="grid gap-4">
            <div className="overflow-x-auto rounded-xl border border-line">
              <table className="w-full border-collapse text-xs sm:text-sm">
                <thead className="bg-canvas/60">
                  <tr>
                    <th className="px-2.5 py-3 text-left text-xs font-semibold uppercase tracking-[0.08em] text-muted sm:px-4">Payment method</th>
                    <th className="px-2.5 py-3 text-right text-xs font-semibold uppercase tracking-[0.08em] text-muted sm:px-4">Count</th>
                    <th className="px-2.5 py-3 text-right text-xs font-semibold uppercase tracking-[0.08em] text-muted sm:px-4">Amount</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(report.payments).map(([method, entry]) => (
                    <tr key={method} className="border-t border-line">
                      <td className="px-2.5 py-3 font-medium capitalize text-ink sm:px-4">{method.replaceAll("_", " ")}</td>
                      <td className="px-2.5 py-3 text-right tabular-nums text-muted sm:px-4">{entry.count}</td>
                      <td className="px-2.5 py-3 text-right tabular-nums text-ink sm:px-4">{formatMoney(entry.amount)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="grid gap-2 rounded-xl border border-line bg-canvas/30 p-4 sm:max-w-sm sm:justify-self-end">
              <div className="flex items-center justify-between gap-4 text-sm"><span className="text-muted">{t("pos.netSales")}</span><span className="font-medium tabular-nums text-ink">{formatMoney(report.net_sales)}</span></div>
              <div className="flex items-center justify-between gap-4 text-sm"><span className="text-muted">{t("pos.expectedCash")}</span><span className="tabular-nums text-ink">{formatMoney(report.expected_cash)}</span></div>
              <div className="flex items-center justify-between gap-4 text-sm"><span className="text-muted">{t("pos.countedCash")}</span><span className="tabular-nums text-ink">{report.counted_cash ? formatMoney(report.counted_cash) : "—"}</span></div>
              <div className="flex items-center justify-between gap-4 border-t border-line pt-2 text-sm"><span className="font-semibold text-ink">{t("pos.variance")}</span><span className="font-semibold tabular-nums text-ink">{report.cash_variance ? formatMoney(report.cash_variance) : "—"}</span></div>
            </div>
          </div>
        </PrintSection>
      )}
    </div>
  );
}
