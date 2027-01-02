import { useEffect, useMemo, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Building2, CalendarDays, ChevronLeft, ChevronRight, Clock3, Copy, Eye, GripVertical,
  LayoutDashboard, Lock, Maximize2, Minimize2, Plus, Save, Shapes,
  Square, Unlock, ZoomIn, ZoomOut, DoorOpen, Bath, UtensilsCrossed, Waves, Dumbbell, Car, Sofa, History, RotateCcw,
} from "lucide-react";
import { Button } from "../components/ui/button";

import { Input } from "../components/ui/input";
import { Modal } from "../components/ui/modal";
import { Select } from "../components/ui/select";
import { toast } from "../components/ui/toast";
import {
  createBuilding, createFacility, createFloor, getPlannerBoard, getRoomLayout, listBuildings, listFacilities, listFloors,
  listProperties, saveRoomLayout, listLayoutVersions, restoreLayoutVersion, updateReservation, getReservation, reservationAction, updateAccommodationUnit,
  listGuestProfiles, listAccommodationCategories, quoteRate, createReservation,
  listHousekeepingTaskTypes, createHousekeepingTask, createMaintenanceRequest,
  type FacilityRow, type LayoutElementRow, type PlannerReservationRow, type PlannerRoomRow,
} from "../api";

type Mode = "layout" | "operations" | "rack" | "timeline";

const STATUS_COLORS: Record<string, { bg: string; border: string; text: string; label: string; icon: string }> = {
  available: { bg: "#f3f4f6", border: "#9ca3af", text: "#374151", label: "Available", icon: "○" },
  reserved: { bg: "#dbeafe", border: "#2563eb", text: "#1d4ed8", label: "Reserved", icon: "●" },
  confirmed: { bg: "#dbeafe", border: "#2563eb", text: "#1d4ed8", label: "Confirmed", icon: "●" },
  occupied: { bg: "#dcfce7", border: "#16a34a", text: "#166534", label: "Occupied", icon: "■" },
  checked_in: { bg: "#dcfce7", border: "#16a34a", text: "#166534", label: "Checked in", icon: "■" },
  due_out: { bg: "#ccfbf1", border: "#0f766e", text: "#115e59", label: "Due out", icon: "◐" },
  due_in: { bg: "#cffafe", border: "#0891b2", text: "#155e75", label: "Due in", icon: "◑" },
  pending: { bg: "#ffedd5", border: "#ea580c", text: "#9a3412", label: "Pending", icon: "◌" },
  tentative: { bg: "#fef9c3", border: "#ca8a04", text: "#854d0e", label: "Tentative", icon: "◔" },
  maintenance: { bg: "#f3e8ff", border: "#9333ea", text: "#6b21a8", label: "Maintenance", icon: "⚒" },
  out_of_order: { bg: "#fee2e2", border: "#dc2626", text: "#991b1b", label: "Out of order", icon: "✕" },
  cleaning: { bg: "#fef3c7", border: "#d97706", text: "#92400e", label: "Cleaning", icon: "✦" },
  dirty: { bg: "#fef3c7", border: "#d97706", text: "#92400e", label: "Needs cleaning", icon: "✦" },
  cancelled: { bg: "#e5e7eb", border: "#6b7280", text: "#4b5563", label: "Cancelled", icon: "–" },
  no_show: { bg: "#fecaca", border: "#b91c1c", text: "#7f1d1d", label: "No show", icon: "!" },
};

function fmtDate(d: Date) { return d.toISOString().slice(0, 10); }
function addDays(s: string, n: number) { const d = new Date(s + "T00:00:00"); d.setDate(d.getDate() + n); return fmtDate(d); }
function niceDate(s: string) { return new Date(s + "T00:00:00").toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long", year: "numeric" }); }
function daysBetween(a: string, b: string) { return Math.round((+new Date(b+"T00:00:00") - +new Date(a+"T00:00:00")) / 86400000); }
function shortDate(s: string) { return new Date(s + "T00:00:00").toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" }); }

function statusForRoom(room: PlannerRoomRow, date: string, reservations: PlannerReservationRow[]) {
  const dayRes = reservations.filter(r => r.accommodation_unit_id === room.id && r.check_in_date <= date && r.check_out_date > date && !["cancelled","no_show"].includes(r.status_code));
  const primary = dayRes.find(r => r.status_code === "checked_in") || dayRes.find(r => r.status_code === "confirmed") || dayRes[0];
  if (room.maintenance_status === "open" || room.maintenance_status === "in_progress") return { key: "maintenance", reservation: primary };
  if (primary?.status_code === "checked_in") {
    if (primary.check_out_date === addDays(date, 1)) return { key: "due_out", reservation: primary };
    return { key: "checked_in", reservation: primary };
  }
  if (primary?.status_code === "confirmed") {
    if (primary.check_in_date === date) return { key: "due_in", reservation: primary };
    return { key: "confirmed", reservation: primary };
  }
  if (primary?.status_code === "tentative") return { key: "tentative", reservation: primary };
  if (room.housekeeping_status === "dirty") return { key: "dirty", reservation: undefined };
  if (room.housekeeping_status === "cleaning" || room.housekeeping_status === "in_progress") return { key: "cleaning", reservation: undefined };
  return { key: "available", reservation: undefined };
}

const FACILITY_ICONS: Record<string, any> = { pool: Waves, restaurant: UtensilsCrossed, spa: Bath, gym: Dumbbell, parking: Car, reception: Sofa, lobby: Sofa };

function newElement(partial: Partial<LayoutElementRow>): LayoutElementRow {
  return { element_type: "shape", ref_type: "none", ref_id: null, label: "Element", x: 40, y: 40, width: 120, height: 80, rotation: 0, z_index: 1, shape: "rect", style: {}, points: null, locked: false, visible: true, ...partial };
}

export function RoomPlanner({ token }: { token: string }) {
  const qc = useQueryClient();
  const today = fmtDate(new Date());
  const [propertyId, setPropertyId] = useState("");
  const [buildingId, setBuildingId] = useState<string>("");
  const [floorId, setFloorId] = useState<string>("");
  const [mode, setMode] = useState<Mode>("operations");
  const [date, setDate] = useState(today);
  const [rackFrom, setRackFrom] = useState(today);
  const [rackDays, setRackDays] = useState(14);
  const [zoom, setZoom] = useState(1);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const selectedId = selectedIds[0] ?? null;
  const setSelectedId = (id: string | null) => setSelectedIds(id ? [id] : []);
  const toggleSelectId = (id: string) => setSelectedIds(prev => prev.includes(id) ? (prev.length === 1 ? [] : prev.filter(x=>x!==id)) : [...prev, id]);
  const [elements, setElements] = useState<LayoutElementRow[]>([]);
  const [layoutName, setLayoutName] = useState("Floor layout");
  const [layoutId, setLayoutId] = useState<string | null>(null);
  const [dirty, setDirty] = useState(false);
  const [showRoomModal, setShowRoomModal] = useState<PlannerRoomRow | null>(null);
  const [drag, setDrag] = useState<{ id: string; ids: string[]; ox: number; oy: number; sx: number; sy: number; mode: "move"|"resize"; starts: Record<string,{x:number;y:number;w:number;h:number}> } | null>(null);
  const [pendingMove, setPendingMove] = useState<{ reservation: PlannerReservationRow; toRoomId: string; toRoomCode: string; newCheckIn: string; newCheckOut: string } | null>(null);
  const [versionsOpen, setVersionsOpen] = useState(false);
  const [editRes, setEditRes] = useState<{id:string; roomId:string; checkIn:string; checkOut:string; version?:number} | null>(null);
  const [undoStack, setUndoStack] = useState<LayoutElementRow[][]>([]);
  const [redoStack, setRedoStack] = useState<LayoutElementRow[][]>([]);
  const [createOpen, setCreateOpen] = useState<{room: PlannerRoomRow; checkIn:string; checkOut:string} | null>(null);
  const [newRes, setNewRes] = useState({guest_profile_id:"", accommodation_category_id:"", status_code:"confirmed", base_amount:"0", adults:"1", children:"0"});
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [hkTaskTypeId, setHkTaskTypeId] = useState("");
  const [maintTitle, setMaintTitle] = useState("");
  const [maintPriority, setMaintPriority] = useState("medium");
  const canvasRef = useRef<SVGSVGElement | null>(null);
  const selectedIdsRef = useRef<string[]>([]);
  useEffect(() => { selectedIdsRef.current = selectedIds; }, [selectedIds]);
  const saveDraftRef = useRef<() => void>(() => {});
  useEffect(() => { saveDraftRef.current = () => { if (propertyId && !saveMut.isPending) saveMut.mutate("draft"); }; });
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [roomPlaceFilter, setRoomPlaceFilter] = useState<"all"|"placed"|"unplaced">("all");

  const propsQ = useQuery({ queryKey: ["properties"], queryFn: () => listProperties(token) });
  useEffect(() => { if (!propertyId && propsQ.data?.[0]) setPropertyId(propsQ.data[0].id); }, [propsQ.data, propertyId]);

  const buildingsQ = useQuery({ queryKey: ["buildings", propertyId], queryFn: () => listBuildings(token, propertyId), enabled: !!propertyId });
  const floorsQ = useQuery({ queryKey: ["floors", propertyId, buildingId], queryFn: () => listFloors(token, propertyId, buildingId || undefined), enabled: !!propertyId });
  const facilitiesQ = useQuery({ queryKey: ["facilities", propertyId, buildingId, floorId], queryFn: () => listFacilities(token, propertyId, buildingId || undefined, floorId || undefined), enabled: !!propertyId });

  useEffect(() => { if (buildingId && buildingsQ.data && !buildingsQ.data.find(b=>b.id===buildingId)) setBuildingId(""); }, [buildingsQ.data, buildingId]);
  useEffect(() => { if (floorId && floorsQ.data && !floorsQ.data.find(f=>f.id===floorId)) setFloorId(""); }, [floorsQ.data, floorId]);

  const boardQ = useQuery({
    queryKey: ["planner-board", propertyId, date, buildingId, floorId],
    queryFn: () => getPlannerBoard(token, { property_id: propertyId, date_from: addDays(date, -1), date_to: addDays(date, 2), building_id: buildingId || undefined, floor_id: floorId || undefined }),
    enabled: !!propertyId,
    refetchInterval: mode === "layout" ? false : 30000,
    refetchIntervalInBackground: false,
    refetchOnWindowFocus: true,
  });
  const rackQ = useQuery({
    queryKey: ["planner-rack", propertyId, rackFrom, rackDays, buildingId, floorId],
    queryFn: () => getPlannerBoard(token, { property_id: propertyId, date_from: rackFrom, date_to: addDays(rackFrom, rackDays), building_id: buildingId || undefined, floor_id: floorId || undefined }),
    enabled: !!propertyId && (mode === "rack" || mode === "timeline"),
    refetchInterval: mode === "layout" ? false : 30000,
    refetchIntervalInBackground: false,
    refetchOnWindowFocus: true,
  });

  const layoutScope = floorId ? { scope_type: "floor", building_id: buildingId || undefined, floor_id: floorId } : buildingId ? { scope_type: "building", building_id: buildingId, floor_id: undefined } : { scope_type: "property", building_id: undefined, floor_id: undefined };
  const layoutQ = useQuery({
    queryKey: ["room-layout", propertyId, layoutScope.scope_type, layoutScope.building_id, layoutScope.floor_id],
    queryFn: () => getRoomLayout(token, { property_id: propertyId, ...layoutScope } as any),
    enabled: !!propertyId,
  });
  useEffect(() => {
    if (layoutQ.data) { setElements(layoutQ.data.elements || []); setLayoutName(layoutQ.data.name || "Floor layout"); setLayoutId(layoutQ.data.id); setDirty(false); }
    else if (layoutQ.isFetched) { setElements([]); setLayoutName(floorId ? "Floor layout" : buildingId ? "Building layout" : "Property layout"); setLayoutId(null); setDirty(false); }
  }, [layoutQ.data, layoutQ.isFetched, floorId, buildingId]);

  const saveMut = useMutation({
    mutationFn: (status: "draft" | "published") => saveRoomLayout(token, { property_id: propertyId, ...layoutScope, name: layoutName, status, canvas_width: 1600, canvas_height: 900, grid_size: 10, elements }),
    onSuccess: (_d, status) => { toast(status === "published" ? "Layout published" : "Layout saved"); setDirty(false); qc.invalidateQueries({ queryKey: ["room-layout"] }); qc.invalidateQueries({ queryKey: ["layout-versions"] }); },
    onError: (e: any) => toast(e.message || "Could not save layout", "error"),
  });

  const versionsQ = useQuery({ queryKey: ["layout-versions", layoutId], queryFn: () => listLayoutVersions(token, layoutId!), enabled: !!layoutId && versionsOpen });
  const restoreMut = useMutation({
    mutationFn: (versionNo: number) => restoreLayoutVersion(token, layoutId!, versionNo),
    onSuccess: () => { toast("Layout version restored as draft"); setVersionsOpen(false); qc.invalidateQueries({ queryKey: ["room-layout"] }); qc.invalidateQueries({ queryKey: ["layout-versions"] }); },
    onError: (e: any) => toast(e.message || "Could not restore version", "error"),
  });

  const moveReservationMut = useMutation({
    mutationFn: async (move: { reservation: PlannerReservationRow; toRoomId: string; newCheckIn: string; newCheckOut: string }) => {
      const current = await getReservation(token, move.reservation.id);
      return updateReservation(token, move.reservation.id, {
        accommodation_unit_id: move.toRoomId,
        check_in_date: move.newCheckIn,
        check_out_date: move.newCheckOut,
        version: (current as any).version,
      });
    },
    onSuccess: () => { toast("Reservation updated"); setPendingMove(null); setEditRes(null); qc.invalidateQueries({ queryKey: ["planner-board"] }); qc.invalidateQueries({ queryKey: ["planner-rack"] }); },
    onError: (e: any) => toast(e.message || "Could not move reservation (conflict or invalid dates)", "error"),
  });

  const actionMut = useMutation({
    mutationFn: ({ id, action }: { id: string; action: "confirm"|"check-in"|"check-out"|"cancel"|"no-show" }) => reservationAction(token, id, action),
    onSuccess: () => { toast("Reservation updated"); qc.invalidateQueries({ queryKey: ["planner-board"] }); qc.invalidateQueries({ queryKey: ["planner-rack"] }); },
    onError: (e: any) => toast(e.message || "Action failed", "error"),
  });

  const assignRoomMut = useMutation({
    mutationFn: ({ roomId, building_id, floor_id }: { roomId: string; building_id: string | null; floor_id: string | null }) => updateAccommodationUnit(token, roomId, { building_id, floor_id }),
    onSuccess: () => { toast("Room assignment updated"); qc.invalidateQueries({ queryKey: ["planner-board"] }); qc.invalidateQueries({ queryKey: ["planner-rack"] }); },
    onError: (e: any) => toast(e.message || "Could not update room assignment", "error"),
  });

  const guestsQ = useQuery({ queryKey: ["guest-profiles", "planner"], queryFn: () => listGuestProfiles(token, { limit: 100 }), enabled: !!createOpen });
  const catsQ = useQuery({ queryKey: ["accom-cats"], queryFn: () => listAccommodationCategories(token), enabled: !!createOpen });
  const quoteQ = useQuery({
    queryKey: ["rate-quote", propertyId, newRes.accommodation_category_id, createOpen?.checkIn, createOpen?.checkOut],
    queryFn: () => quoteRate(token, { property_id: propertyId, accommodation_category_id: newRes.accommodation_category_id, check_in: createOpen!.checkIn, check_out: createOpen!.checkOut }),
    enabled: !!createOpen && !!propertyId && !!newRes.accommodation_category_id && !!createOpen?.checkIn && !!createOpen?.checkOut && createOpen.checkOut > createOpen.checkIn,
  });
  useEffect(() => { if (quoteQ.data?.total) setNewRes(r => ({...r, base_amount: String(quoteQ.data.total)})); }, [quoteQ.data?.total]);

  const createResMut = useMutation({
    mutationFn: () => {
      if (!createOpen) throw new Error("No room selected");
      if (!newRes.guest_profile_id) throw new Error("Select a guest");
      const catId = newRes.accommodation_category_id || createOpen.room.category_id;
      return createReservation(token, {
        property_id: propertyId,
        guest_profile_id: newRes.guest_profile_id,
        accommodation_category_id: catId,
        accommodation_unit_id: createOpen.room.id,
        status_code: newRes.status_code,
        check_in_date: createOpen.checkIn,
        check_out_date: createOpen.checkOut,
        base_amount: newRes.base_amount || "0",
      } as any);
    },
    onSuccess: () => { toast("Reservation created"); setCreateOpen(null); qc.invalidateQueries({ queryKey: ["planner-board"] }); qc.invalidateQueries({ queryKey: ["planner-rack"] }); },
    onError: (e: any) => toast(e.message || "Could not create reservation", "error"),
  });

  const taskTypesQ = useQuery({ queryKey: ["hk-task-types"], queryFn: () => listHousekeepingTaskTypes(token), enabled: !!showRoomModal });
  useEffect(() => { if (!hkTaskTypeId && taskTypesQ.data?.[0]) setHkTaskTypeId(taskTypesQ.data[0].id); }, [taskTypesQ.data, hkTaskTypeId]);
  useEffect(() => { if (showRoomModal) { setMaintTitle(""); setMaintPriority("medium"); } }, [showRoomModal?.id]);

  const createHkTaskMut = useMutation({
    mutationFn: (room: PlannerRoomRow) => {
      if (!hkTaskTypeId) throw new Error("Select a housekeeping task type");
      return createHousekeepingTask(token, { property_id: room.property_id, accommodation_unit_id: room.id, task_type_id: hkTaskTypeId });
    },
    onSuccess: () => { toast("Housekeeping task created"); qc.invalidateQueries({ queryKey: ["planner-board"] }); qc.invalidateQueries({ queryKey: ["planner-rack"] }); },
    onError: (e: any) => toast(e.message || "Could not create housekeeping task", "error"),
  });
  const createMaintMut = useMutation({
    mutationFn: (room: PlannerRoomRow) => {
      if (!maintTitle.trim()) throw new Error("Enter a maintenance issue title");
      return createMaintenanceRequest(token, { property_id: room.property_id, accommodation_unit_id: room.id, title: maintTitle.trim(), priority: maintPriority });
    },
    onSuccess: () => { toast("Maintenance request created"); setMaintTitle(""); qc.invalidateQueries({ queryKey: ["planner-board"] }); qc.invalidateQueries({ queryKey: ["planner-rack"] }); },
    onError: (e: any) => toast(e.message || "Could not create maintenance request", "error"),
  });

  // Autosave draft when editing layout (debounced).
  useEffect(() => {
    if (mode !== "layout" || !dirty || !propertyId) return;
    const timer = setTimeout(() => { if (!saveMut.isPending) saveMut.mutate("draft"); }, 1500);
    return () => clearTimeout(timer);
  }, [elements, layoutName, mode, dirty, propertyId]);

  useEffect(() => {
    if (!isFullscreen) return;
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setIsFullscreen(false); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [isFullscreen]);

  useEffect(() => {
    if (mode !== "layout") return;
    const onKey = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName?.toLowerCase();
      if (tag === "input" || tag === "textarea" || tag === "select" || (e.target as HTMLElement)?.isContentEditable) return;
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") { e.preventDefault(); saveDraftRef.current(); return; }
      const ids = selectedIdsRef.current;
      if (!ids.length) return;
      const step = e.shiftKey ? 10 : 1;
      let dx = 0, dy = 0;
      if (e.key === "ArrowLeft") dx = -step;
      else if (e.key === "ArrowRight") dx = step;
      else if (e.key === "ArrowUp") dy = -step;
      else if (e.key === "ArrowDown") dy = step;
      else return;
      e.preventDefault();
      setElements(els => els.map(el => (ids.includes(el.id||"") && !el.locked) ? { ...el, x: el.x + dx, y: el.y + dy } : el));
      setDirty(true);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [mode]);

  const createBuildingMut = useMutation({ mutationFn: () => createBuilding(token, { property_id: propertyId, code: `BLD-${(buildingsQ.data?.length||0)+1}`, name: `Building ${(buildingsQ.data?.length||0)+1}` }), onSuccess: () => { qc.invalidateQueries({queryKey:["buildings"]}); toast("Building created"); } });
  const createFloorMut = useMutation({ mutationFn: () => buildingId ? createFloor(token, { property_id: propertyId, building_id: buildingId, code: `FL-${(floorsQ.data?.length||0)+1}`, name: `Floor ${(floorsQ.data?.length||0)+1}`, level: floorsQ.data?.length||0, sort_order: floorsQ.data?.length||0 }) : Promise.reject(new Error("Select a building first")), onSuccess: () => { qc.invalidateQueries({queryKey:["floors"]}); toast("Floor created"); }, onError: (e:any)=>toast(e.message,"error") });
  const createFacilityMut = useMutation({ mutationFn: (kind: string) => createFacility(token, { property_id: propertyId, building_id: buildingId || null, floor_id: floorId || null, code: `${kind.slice(0,3).toUpperCase()}-${Date.now().toString().slice(-4)}`, name: kind.charAt(0).toUpperCase()+kind.slice(1), kind }), onSuccess: () => { qc.invalidateQueries({queryKey:["facilities"]}); toast("Facility created"); } });

  const board = boardQ.data;
  useMemo(() => {
    let list = board?.rooms || [];
    if (search) { const s = search.toLowerCase(); list = list.filter(r => r.code.toLowerCase().includes(s) || (r.name||"").toLowerCase().includes(s) || (r.category_name||"").toLowerCase().includes(s)); }
    if (statusFilter !== "all") list = list.filter(r => statusForRoom(r, date, board?.reservations||[]).key === statusFilter);
    return list;
  }, [board, search, statusFilter, date]);
  const reservations = board?.reservations || [];

  const summary = useMemo(() => {
    const all = board?.rooms || [];
    let available=0, occupied=0, reserved=0, maintenance=0, dirty=0, arrivals=0, departures=0, adults=0, children=0;
    for (const r of all) {
      const st = statusForRoom(r, date, reservations);
      if (st.key === "available") available++;
      if (st.key === "checked_in" || st.key === "due_out") { occupied++; adults += st.reservation?.adults||0; children += st.reservation?.children||0; }
      if (["confirmed","due_in","tentative","reserved"].includes(st.key)) { reserved++; if (st.key !== "tentative") { adults += 0; } }
      if (st.key === "maintenance" || st.key === "out_of_order") maintenance++;
      if (st.key === "dirty" || st.key === "cleaning") dirty++;
      if (st.reservation?.check_in_date === date && ["confirmed","tentative","due_in"].includes(st.key)) arrivals++;
      if (st.reservation?.check_out_date === addDays(date,1) && (st.key==="checked_in"||st.key==="due_out")) departures++;
    }
    const occ = all.length ? Math.round(((occupied + reserved) / all.length) * 100) : 0;
    return { total: all.length, available, occupied, reserved, maintenance, dirty, arrivals, departures, adults, children, occupancy: occ };
  }, [board, reservations, date]);

  function roomStatus(room: PlannerRoomRow) { return statusForRoom(room, date, reservations); }

  // canvas interactions
  function canvasPoint(e: React.PointerEvent) {
    const svg = canvasRef.current; if (!svg) return { x: 0, y: 0 };
    const pt = svg.createSVGPoint(); pt.x = e.clientX; pt.y = e.clientY;
    const ctm = svg.getScreenCTM(); if (!ctm) return { x: 0, y: 0 };
    const p = pt.matrixTransform(ctm.inverse()); return { x: p.x / zoom, y: p.y / zoom };
  }
  function onPointerDownEl(e: React.PointerEvent, el: LayoutElementRow, mode: "move"|"resize") {
    if (mode === "move" && el.locked) return;
    e.stopPropagation(); (e.target as HTMLElement).setPointerCapture?.(e.pointerId);
    if (mode === "move" && (e.shiftKey || e.ctrlKey || e.metaKey)) { toggleSelectId(el.id!); return; }
    pushUndo();
    const p = canvasPoint(e);
    const ids = (mode === "move" && selectedIds.includes(el.id!)) ? selectedIds : [el.id!];
    if (!(mode === "move" && selectedIds.includes(el.id!))) setSelectedId(el.id || null);
    const starts: Record<string,{x:number;y:number;w:number;h:number}> = {};
    for (const it of elements) { if (it.id && ids.includes(it.id)) starts[it.id] = {x: it.x, y: it.y, w: it.width, h: it.height}; }
    setDrag({ id: el.id!, ids, ox: el.x, oy: el.y, sx: p.x, sy: p.y, mode, starts });
  }
  function onPointerMove(e: React.PointerEvent) {
    if (!drag) return;
    const p = canvasPoint(e); const dx = p.x - drag.sx; const dy = p.y - drag.sy;
    setElements(els => els.map(el => {
      if (drag.mode === "resize") {
        if (el.id !== drag.id) return el;
        return { ...el, width: Math.max(40, Math.round((drag.ox + dx)/10)*10), height: Math.max(30, Math.round((drag.oy + dy)/10)*10) };
      }
      if (!el.id || !drag.ids.includes(el.id)) return el;
      const s = drag.starts[el.id]; if (!s) return el;
      if (el.locked) return el;
      return { ...el, x: Math.round((s.x + dx)/10)*10, y: Math.round((s.y + dy)/10)*10 };
    }));
    setDirty(true);
  }
  function onPointerUp() { setDrag(null); }
  function onPointerDownResize(e: React.PointerEvent, el: LayoutElementRow) {
    e.stopPropagation(); (e.target as HTMLElement).setPointerCapture?.(e.pointerId);
    pushUndo();
    const p = canvasPoint(e); setSelectedId(el.id!); setDrag({ id: el.id!, ids: [el.id!], ox: el.width, oy: el.height, sx: p.x, sy: p.y, mode: "resize", starts: { [el.id!]: {x: el.x, y: el.y, w: el.width, h: el.height} } });
  }
  function pushUndo() { setUndoStack(s => [...s.slice(-30), elements.map(e=>({...e}))]); setRedoStack([]); }
  function undo() { setUndoStack(s => { if(!s.length) return s; const prev=s[s.length-1]; setRedoStack(r=>[elements.map(e=>({...e})), ...r].slice(0,30)); setElements(prev); setDirty(true); return s.slice(0,-1); }); }
  function redo() { setRedoStack(s => { if(!s.length) return s; const next=s[0]; setUndoStack(u=>[...u, elements.map(e=>({...e}))].slice(-30)); setElements(next); setDirty(true); return s.slice(1); }); }
  function addElement(partial: Partial<LayoutElementRow>) {
    pushUndo();
    const id = `tmp-${Date.now()}-${Math.random().toString(36).slice(2,7)}`;
    const el = newElement({ id, z_index: elements.length + 1, ...partial });
    setElements(prev => [...prev, el]); setSelectedId(id); setDirty(true);
  }
  function placeRoom(room: PlannerRoomRow) {
    if (elements.some(e => e.ref_type === 'room' && e.ref_id === room.id)) { toast("This room is already placed on this layout", "error"); return; }
    addElement({ element_type: 'room', ref_type: 'room', ref_id: room.id, label: room.code, width: 120, height: 80, shape: 'rect', style: { fill: '#dbeafe', stroke: '#2563eb' } });
  }
  function placeFacility(f: FacilityRow) {
    if (elements.some(e => e.ref_type === 'facility' && e.ref_id === f.id)) { toast("This facility is already placed", "error"); return; }
    addElement({ element_type: 'facility', ref_type: 'facility', ref_id: f.id, label: f.name, width: 140, height: 90, shape: 'rect', style: { fill: '#e0f2fe', stroke: '#0284c7' } });
  }
  function updateSelected(patch: Partial<LayoutElementRow>) {
    if (!selectedId) return; pushUndo(); setElements(els => els.map(el => el.id === selectedId ? { ...el, ...patch } : el)); setDirty(true);
  }
  function deleteSelected() { if (!selectedIds.length) return; pushUndo(); const s = new Set(selectedIds); setElements(els => els.filter(el => !s.has(el.id||""))); setSelectedIds([]); setDirty(true); }
  function duplicateSelected() { const sels = elements.filter(e=>selectedIds.includes(e.id||"")); if (!sels.length) return; pushUndo(); const copies = sels.map((el, i) => newElement({ ...el, id: `tmp-${Date.now()}-${i}-${Math.random().toString(36).slice(2,7)}`, x: el.x+20, y: el.y+20, label: (el.label||'') + ' copy', ref_type:'none', ref_id:null, z_index: elements.length + i + 1 })); setElements(prev => [...prev, ...copies]); setSelectedIds(copies.map(c=>c.id!).filter(Boolean)); setDirty(true); }
  function bringForward() { if(!selectedIds.length) return; pushUndo(); setElements(els=>{ const max=Math.max(...els.map(e=>e.z_index||0),0); const s=new Set(selectedIds); return els.map(e=>s.has(e.id||"")?{...e,z_index:max+1}:e); }); setDirty(true); }
  function sendBackward() { if(!selectedIds.length) return; pushUndo(); setElements(els=>{ const min=Math.min(...els.map(e=>e.z_index||0),0); const s=new Set(selectedIds); return els.map(e=>s.has(e.id||"")?{...e,z_index:min-1}:e); }); setDirty(true); }
  function alignSelected(where: 'left'|'center'|'right'|'top'|'middle'|'bottom') {
    if(!selectedIds.length) return; pushUndo();
    const W=1600,H=900; const s=new Set(selectedIds);
    setElements(els=>els.map(el=>{
      if(!s.has(el.id||"")) return el;
      const patch: Partial<LayoutElementRow> = {};
      if(where==='left') patch.x=20; if(where==='center') patch.x=Math.round((W-el.width)/2); if(where==='right') patch.x=W-el.width-20;
      if(where==='top') patch.y=20; if(where==='middle') patch.y=Math.round((H-el.height)/2); if(where==='bottom') patch.y=H-el.height-20;
      return {...el,...patch};
    })); setDirty(true);
  }
  function distributeSelected(axis: 'x'|'y') {
    if (selectedIds.length < 3) return;
    pushUndo();
    const sels = elements.filter(e=>selectedIds.includes(e.id||""));
    const sorted = [...sels].sort((a,b)=> axis==='x' ? a.x-b.x : a.y-b.y);
    const first = sorted[0], last = sorted[sorted.length-1];
    const span = axis==='x' ? (last.x - first.x) : (last.y - first.y);
    const step = span / (sorted.length - 1);
    const pos = new Map(sorted.map((el,i)=>[el.id!, Math.round((axis==='x'?first.x:first.y) + step*i)]));
    setElements(els=>els.map(el=>{
      if(!el.id || !pos.has(el.id)) return el;
      return axis==='x' ? {...el, x: pos.get(el.id)!} : {...el, y: pos.get(el.id)!};
    }));
    setDirty(true);
  }

  const selected = elements.find(e => e.id === selectedId);

  const rackDates = useMemo(() => Array.from({length: rackDays}, (_,i)=>addDays(rackFrom,i)), [rackFrom, rackDays]);
  const rackBoard = rackQ.data;
  const rackRooms = rackBoard?.rooms || board?.rooms || [];
  const rackReservations = rackBoard?.reservations || [];

  const statusLegend = ["available","checked_in","confirmed","tentative","dirty","maintenance","out_of_order"];
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold text-ink">Room Planner</h1>
          <p className="text-sm text-muted">Design your hotel layout and manage reservations by room, date, and building.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Select value={propertyId} onChange={e=>{setPropertyId(e.target.value); setBuildingId(""); setFloorId("");}} className="min-w-[220px]">
            <option value="">Select property</option>
            {(propsQ.data||[]).map((p:any)=><option key={p.id} value={p.id}>{p.name} ({p.code})</option>)}
          </Select>
        </div>
      </div>

      {/* navigation / mode */}
      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-line bg-surface p-3">
        <div className="flex items-center gap-2">
          <Building2 className="h-4 w-4 text-muted" />
          <Select value={buildingId} onChange={e=>{setBuildingId(e.target.value); setFloorId("");}} className="min-w-[170px]">
            <option value="">All buildings</option>
            {(buildingsQ.data||[]).map(b=><option key={b.id} value={b.id}>{b.name}</option>)}
          </Select>
          <Select value={floorId} onChange={e=>setFloorId(e.target.value)} className="min-w-[150px]">
            <option value="">All floors</option>
            {(floorsQ.data||[]).filter(f=>!buildingId || f.building_id===buildingId).map(f=><option key={f.id} value={f.id}>{f.name}</option>)}
          </Select>
        </div>
        <div className="ml-auto flex flex-wrap gap-1">
          {([["operations","Operations",Eye],["layout","Layout editor",LayoutDashboard],["rack","Room rack",CalendarDays],["timeline","Day timeline",Clock3]] as const).map(([k,label,Icon]) => (
            <button key={k} onClick={()=>setMode(k)} className={`inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm ${mode===k?"bg-accent text-white":"bg-surface2 text-ink hover:bg-line/60"}`}><Icon className="h-4 w-4"/>{label}</button>
          ))}
        </div>
      </div>

      {/* date nav + summary */}
      <div className="grid gap-3 lg:grid-cols-[1.2fr_2fr]">
        <div className="rounded-xl border border-line bg-surface p-4">
          <div className="flex items-center justify-between gap-2">
            <div>
              <div className="text-xs uppercase tracking-wide text-muted">Selected date</div>
              <div className="mt-1 text-lg font-semibold text-ink">{niceDate(date)}</div>
            </div>
            <div className="flex items-center gap-1">
              <Button variant="ghost" onClick={()=>setDate(addDays(date,-1))}><ChevronLeft className="h-4 w-4"/></Button>
              <Button variant="ghost" onClick={()=>setDate(today)}>Today</Button>
              <Button variant="ghost" onClick={()=>setDate(addDays(date,1))}><ChevronRight className="h-4 w-4"/></Button>
              <Button variant="ghost" onClick={()=>{ qc.invalidateQueries({queryKey:["planner-board"]}); qc.invalidateQueries({queryKey:["planner-rack"]}); }} title="Refresh planner data">Refresh</Button>
              {boardQ.dataUpdatedAt ? <span className="hidden sm:inline text-[11px] text-muted">Updated {new Date(boardQ.dataUpdatedAt).toLocaleTimeString()}</span> : null}
            </div>
          </div>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <Input type="date" value={date} onChange={e=>e.target.value && setDate(e.target.value)} className="max-w-[170px]" />
            <Input placeholder="Search room or guest..." value={search} onChange={e=>setSearch(e.target.value)} className="max-w-[220px]" />
            <Select value={statusFilter} onChange={e=>setStatusFilter(e.target.value)}>
              <option value="all">All statuses</option>
              {statusLegend.map(s=><option key={s} value={s}>{STATUS_COLORS[s].label}</option>)}
            </Select>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-2 md:grid-cols-4 xl:grid-cols-6">
          {[
            ["Total rooms", summary.total], ["Available", summary.available], ["Occupied", summary.occupied], ["Reserved", summary.reserved],
            ["Arrivals", summary.arrivals], ["Departures", summary.departures], ["Maintenance", summary.maintenance], ["Needs cleaning", summary.dirty],
            ["Adults in house", summary.adults], ["Children in house", summary.children], ["Occupancy", `${summary.occupancy}%`], ["In-house guests", summary.adults+summary.children],
          ].map(([label, value]) => (
            <button key={String(label)} onClick={()=>{ if(label==="Available") setStatusFilter("available"); else if(label==="Occupied") setStatusFilter("checked_in"); else if(label==="Reserved") setStatusFilter("confirmed"); else if(label==="Maintenance") setStatusFilter("maintenance"); }} className="rounded-xl border border-line bg-surface p-3 text-left hover:border-accent/40">
              <div className="text-[11px] uppercase tracking-wide text-muted">{label}</div>
              <div className="mt-1 text-xl font-semibold text-ink">{value}</div>
            </button>
          ))}
        </div>
      </div>
      {(mode === "layout" || mode === "operations") && (
        <div className="grid gap-3 xl:grid-cols-[280px_minmax(0,1fr)_280px]">
          {/* left */}
          <div className="rounded-xl border border-line bg-surface p-3">
            <div className="mb-3 flex items-center justify-between">
              <div className="font-medium text-ink">Hotel items</div>
              {mode==="layout" && <span className="text-xs text-muted">{elements.filter(e=>e.ref_type==='room').length}/{(board?.rooms||[]).length} rooms placed</span>}
            </div>
            {mode === "layout" && (
              <div className="space-y-3">
                <div>
                  <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">Buildings / Floors</div>
                  <div className="flex gap-2">
                    <Button variant="ghost" onClick={()=>createBuildingMut.mutate()} disabled={!propertyId || createBuildingMut.isPending}><Plus className="h-3.5 w-3.5 mr-1"/>Building</Button>
                    <Button variant="ghost" onClick={()=>createFloorMut.mutate()} disabled={!buildingId || createFloorMut.isPending}><Plus className="h-3.5 w-3.5 mr-1"/>Floor</Button>
                  </div>
                </div>
                <div>
                  <div className="mb-1 flex items-center justify-between gap-2">
                    <div className="text-xs font-semibold uppercase tracking-wide text-muted">Rooms (click to place)</div>
                    <select className="rounded border border-line bg-surface px-1 py-0.5 text-[11px]" value={roomPlaceFilter} onChange={e=>setRoomPlaceFilter(e.target.value as any)}>
                      <option value="all">All</option><option value="unplaced">Unplaced</option><option value="placed">Placed</option>
                    </select>
                  </div>
                  <div className="max-h-48 space-y-1 overflow-auto pr-1">
                    {(board?.rooms||[]).filter(r=>{ const placed=elements.some(e=>e.ref_type==='room'&&e.ref_id===r.id); return roomPlaceFilter==='all' ? true : roomPlaceFilter==='placed'?placed:!placed; }).map(r => {
                      const placed = elements.some(e=>e.ref_type==='room' && e.ref_id===r.id);
                      return (
                        <button key={r.id} onClick={()=>placeRoom(r)} className={`flex w-full items-center justify-between rounded-lg border px-2 py-1.5 text-left text-sm ${placed?"border-emerald-300 bg-emerald-50 text-emerald-800":"border-line bg-surface hover:bg-surface2"}`}>
                          <span className="flex items-center gap-2"><GripVertical className="h-3.5 w-3.5 text-muted"/><span className="font-medium">{r.code}</span><span className="text-xs text-muted">{r.category_name||""}</span></span>
                          <span className="text-[10px]">{placed?"Placed":"Add"}</span>
                        </button>
                      );
                    })}
                    {(!board?.rooms || board.rooms.length===0) && <div className="text-xs text-muted">No rooms found for this property.</div>}
                  </div>
                </div>
                <div>
                  <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">Facilities</div>
                  <div className="flex flex-wrap gap-1 mb-2">
                    {["pool","restaurant","spa","gym","reception","parking"].map(k=> <Button key={k} variant="ghost" onClick={()=>createFacilityMut.mutate(k)} className="px-2 py-1 text-xs">+ {k}</Button>)}
                  </div>
                  <div className="max-h-32 space-y-1 overflow-auto pr-1">
                    {(facilitiesQ.data||[]).map(f => {
                      const placed = elements.some(e=>e.ref_type==='facility' && e.ref_id===f.id);
                      const Icon = FACILITY_ICONS[f.kind] || Building2;
                      return <button key={f.id} onClick={()=>placeFacility(f)} className={`flex w-full items-center justify-between rounded-lg border px-2 py-1.5 text-sm ${placed?"border-sky-300 bg-sky-50":"border-line hover:bg-surface2"}`}><span className="flex items-center gap-2"><Icon className="h-3.5 w-3.5 text-muted"/>{f.name}</span><span className="text-[10px]">{placed?"Placed":"Add"}</span></button>;
                    })}
                  </div>
                </div>
                <div>
                  <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">Layout elements</div>
                  <div className="flex flex-wrap gap-2">
                    <Button variant="ghost" onClick={()=>addElement({element_type:'shape', ref_type:'none', label:'Area', width:200, height:120, style:{fill:'#f8fafc',stroke:'#94a3b8'}})}><Square className="h-3.5 w-3.5 mr-1"/>Shape</Button>
                    <Button variant="ghost" onClick={()=>addElement({element_type:'corridor', ref_type:'none', label:'Corridor', width:300, height:50, style:{fill:'#e5e7eb',stroke:'#9ca3af'}})}><GripVertical className="h-3.5 w-3.5 mr-1"/>Corridor</Button>
                    <Button variant="ghost" onClick={()=>addElement({element_type:'label', ref_type:'none', label:'Label', width:120, height:36, style:{fill:'transparent',stroke:'transparent'}})}><Shapes className="h-3.5 w-3.5 mr-1"/>Label</Button>
                    <Button variant="ghost" onClick={()=>addElement({element_type:'wall', ref_type:'none', label:'', width:200, height:12, style:{fill:'#64748b',stroke:'#475569'}})}>Wall</Button>
                    <Button variant="ghost" onClick={()=>addElement({element_type:'door', ref_type:'none', label:'Door', width:50, height:12, style:{fill:'#f59e0b',stroke:'#b45309'}})}><DoorOpen className="h-3.5 w-3.5 mr-1"/>Door</Button>
                  </div>
                </div>
                <div>
                  <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">Selected element{selectedIds.length>1 ? `s (${selectedIds.length})` : ""}</div>
                  {selected ? (
                    <div className="space-y-2">
                      <div className="text-xs text-muted truncate">{selected.label || selected.element_type} · z {selected.z_index ?? 0}</div>
                      <div className="flex flex-wrap gap-1">
                        <Button variant="ghost" className="px-2 py-1 text-xs" onClick={bringForward}>Bring forward</Button>
                        <Button variant="ghost" className="px-2 py-1 text-xs" onClick={sendBackward}>Send back</Button>
                        <Button variant="ghost" className="px-2 py-1 text-xs" onClick={()=>updateSelected({locked: !selected.locked})}>{selected.locked ? "Unlock" : "Lock"}</Button>
                        <Button variant="ghost" className="px-2 py-1 text-xs" onClick={()=>updateSelected({visible: selected.visible === false ? true : false})}>{selected.visible === false ? "Show" : "Hide"}</Button>
                      </div>
                      <div className="flex flex-wrap gap-1">
                        <Button variant="ghost" className="px-2 py-1 text-xs" onClick={()=>alignSelected('left')}>Left</Button>
                        <Button variant="ghost" className="px-2 py-1 text-xs" onClick={()=>alignSelected('center')}>Center</Button>
                        <Button variant="ghost" className="px-2 py-1 text-xs" onClick={()=>alignSelected('right')}>Right</Button>
                        <Button variant="ghost" className="px-2 py-1 text-xs" onClick={()=>alignSelected('top')}>Top</Button>
                        <Button variant="ghost" className="px-2 py-1 text-xs" onClick={()=>alignSelected('middle')}>Middle</Button>
                        <Button variant="ghost" className="px-2 py-1 text-xs" onClick={()=>alignSelected('bottom')}>Bottom</Button>
                        <Button variant="ghost" className="px-2 py-1 text-xs" onClick={()=>distributeSelected('x')} disabled={selectedIds.length<3}>Distribute H</Button>
                        <Button variant="ghost" className="px-2 py-1 text-xs" onClick={()=>distributeSelected('y')} disabled={selectedIds.length<3}>Distribute V</Button>
                      </div>
                    </div>
                  ) : <div className="text-xs text-muted">Select an element on the canvas to align or reorder.</div>}
                </div>
                <div>
                  <div className="mb-1 flex items-center justify-between gap-2">
                    <div className="text-xs font-semibold uppercase tracking-wide text-muted">Layers ({elements.length})</div>
                    {elements.length>0 && <div className="flex gap-1">
                      <button className="text-[10px] text-muted hover:text-ink" onClick={()=>{ pushUndo(); setElements(els=>els.map(e=>({...e,visible:true}))); setDirty(true); }}>Show all</button>
                      <button className="text-[10px] text-muted hover:text-ink" onClick={()=>{ pushUndo(); setElements(els=>els.map(e=>({...e,locked:false}))); setDirty(true); }}>Unlock all</button>
                    </div>}
                  </div>
                  <div className="max-h-40 space-y-1 overflow-auto pr-1">
                    {[...elements].sort((a,b)=>(b.z_index||0)-(a.z_index||0)).map(el => (
                      <button key={el.id} onClick={(e)=>{ if(e.shiftKey || e.ctrlKey || e.metaKey) toggleSelectId(el.id!); else setSelectedId(el.id||null); }} className={`flex w-full items-center justify-between rounded border px-2 py-1 text-left text-xs ${selectedIds.includes(el.id||"")?"border-accent bg-accent/5":"border-line hover:bg-surface2"}`}>
                        <span className="truncate">{el.label || el.element_type}{el.ref_type==='room' ? ' (room)' : el.ref_type==='facility' ? ' (facility)' : ''}</span>
                        <span className="ml-2 shrink-0 text-muted">{el.visible===false ? 'hidden' : ''}{el.locked ? '🔒' : ''}</span>
                      </button>
                    ))}
                    {elements.length===0 && <div className="text-xs text-muted">No elements yet.</div>}
                  </div>
                </div>
              </div>
            )}
            {mode === "operations" && (
              <div className="space-y-2">
                <div className="text-xs font-semibold uppercase tracking-wide text-muted">Status legend</div>
                {statusLegend.map(k=>{ const s=STATUS_COLORS[k]; return <div key={k} className="flex items-center gap-2 text-sm"><span className="inline-flex h-5 w-5 items-center justify-center rounded border text-[10px]" style={{background:s.bg,borderColor:s.border,color:s.text}}>{s.icon}</span><span>{s.label}</span></div>; })}
                {(() => {
                  const unassigned = (reservations||[]).filter(r => !r.accommodation_unit_id && r.check_in_date <= date && r.check_out_date > date && !['cancelled','no_show'].includes(r.status_code));
                  if (unassigned.length === 0) return null;
                  return (
                    <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 p-3">
                      <div className="text-xs font-semibold uppercase tracking-wide text-amber-800">Unassigned reservations ({unassigned.length})</div>
                      <div className="mt-2 space-y-1">
                        {unassigned.slice(0,8).map(r => (
                          <div key={r.id} className="text-xs text-amber-900"><span className="font-medium">{r.guest_name || r.code}</span> · {r.check_in_date}→{r.check_out_date}</div>
                        ))}
                      </div>
                      <div className="mt-2 text-[11px] text-amber-800">Assign from Reservations / Front Desk.</div>
                    </div>
                  );
                })()}
                <div className="mt-4 rounded-lg bg-surface2 p-3 text-xs text-muted">Click a room on the layout to see reservation details, guest info, and actions. Use date navigation to view past and future occupancy.</div>
              </div>
            )}
          </div>

          {/* canvas */}
          <div className={isFullscreen ? "fixed inset-4 z-50 flex flex-col rounded-xl border border-line bg-surface p-3 shadow-2xl" : "rounded-xl border border-line bg-surface p-3"}>
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <div className="font-medium text-ink">{buildingId ? (buildingsQ.data||[]).find(b=>b.id===buildingId)?.name : "All buildings"} {floorId ? ` / ${(floorsQ.data||[]).find(f=>f.id===floorId)?.name}` : ""}</div>
                <span className="text-xs text-muted">{mode==="layout" ? "Layout editor" : `Operational view · ${shortDate(date)}`}</span>
                {isFullscreen && <span className="text-xs text-muted">(Esc to exit)</span>}
              </div>
              <div className="flex items-center gap-1">
                <Button variant="ghost" onClick={()=>setZoom(z=>Math.max(0.4, +(z-0.1).toFixed(2)))}><ZoomOut className="h-4 w-4"/></Button>
                <span className="w-12 text-center text-xs text-muted">{Math.round(zoom*100)}%</span>
                <Button variant="ghost" onClick={()=>setZoom(z=>Math.min(2, +(z+0.1).toFixed(2)))}><ZoomIn className="h-4 w-4"/></Button>
                <Button variant="ghost" onClick={()=>setIsFullscreen(v=>!v)} title={isFullscreen ? "Exit fullscreen" : "Fullscreen"}>{isFullscreen ? <Minimize2 className="h-4 w-4"/> : <Maximize2 className="h-4 w-4"/>}</Button>
                {mode==="layout" && <>
                  <Button variant="ghost" onClick={undo} disabled={!undoStack.length}>Undo</Button>
                  <Button variant="ghost" onClick={redo} disabled={!redoStack.length}>Redo</Button>
                  <Button variant="ghost" onClick={()=>saveMut.mutate("draft")} disabled={saveMut.isPending || !propertyId}><Save className="h-4 w-4 mr-1"/>Save draft</Button>
                  <Button variant="ghost" onClick={()=>setVersionsOpen(v=>!v)} disabled={!layoutId}><History className="h-4 w-4 mr-1"/>Versions</Button>
                  <Button onClick={()=>saveMut.mutate("published")} disabled={saveMut.isPending || !propertyId}>Publish</Button>
                </>}
              </div>
            </div>
            {mode==="layout" && versionsOpen && (
              <div className="mb-3 rounded-lg border border-line bg-surface2 p-3">
                <div className="mb-2 flex items-center justify-between"><div className="text-sm font-medium text-ink">Layout versions</div><div className="text-xs text-muted">{layoutId ? "Select a version to restore as draft" : "Save layout first"}</div></div>
                {versionsQ.isLoading && <div className="text-xs text-muted">Loading versions...</div>}
                <div className="max-h-40 space-y-1 overflow-auto">
                  {(versionsQ.data||[]).map(v => (
                    <div key={v.id} className="flex items-center justify-between rounded border border-line bg-surface px-2 py-1.5 text-sm">
                      <div><span className="font-medium">v{v.version_no}</span> <span className="text-muted">· {v.status}</span> <span className="text-xs text-muted">{new Date(v.created_at).toLocaleString()}</span>{v.note ? <span className="text-xs text-muted"> · {v.note}</span> : null}</div>
                      <Button variant="ghost" onClick={()=>restoreMut.mutate(v.version_no)} disabled={restoreMut.isPending}><RotateCcw className="h-3.5 w-3.5 mr-1"/>Restore</Button>
                    </div>
                  ))}
                  {!versionsQ.isLoading && (versionsQ.data||[]).length===0 && <div className="text-xs text-muted">No saved versions yet.</div>}
                </div>
              </div>
            )}
            {mode === "layout" && elements.length > 0 && (
              <div className="mb-2 flex justify-end">
                <div className="rounded border border-line bg-white p-1 shadow-sm">
                  <div className="mb-1 text-[10px] text-muted">Minimap</div>
                  <svg width={180} height={101} viewBox="0 0 1600 900" className="block">
                    <rect x={0} y={0} width={1600} height={900} fill="#fafafa" stroke="#e5e7eb" />
                    {elements.filter(e=>e.visible!==false).map(el => (
                      <rect key={el.id || `${el.ref_type}-${el.ref_id}-${el.x}-${el.y}`} x={el.x} y={el.y} width={el.width} height={el.height} fill={selectedIds.includes(el.id||"")?"#93c5fd":"#d1d5db"} stroke={selectedIds.includes(el.id||"")?"#2563eb":"#9ca3af"} strokeWidth={8} />
                    ))}
                  </svg>
                </div>
              </div>
            )}
            <div className={(isFullscreen ? "min-h-0 flex-1 overflow-auto rounded-xl border border-line bg-[#fbfbfc]" : "overflow-auto rounded-xl border border-line bg-[#fbfbfc]") + " relative"}>
              <svg ref={canvasRef} viewBox={`0 0 ${1600*zoom} ${900*zoom}`} style={{width: 1600*zoom, height: 900*zoom, minWidth: 800}} onPointerMove={onPointerMove} onPointerUp={onPointerUp} onPointerLeave={onPointerUp} onPointerDown={()=>setSelectedId(null)}>
                <defs>
                  <pattern id="gridp" width={20*zoom} height={20*zoom} patternUnits="userSpaceOnUse">
                    <path d={`M ${20*zoom} 0 L 0 0 0 ${20*zoom}`} fill="none" stroke="#e5e7eb" strokeWidth="1"/>
                  </pattern>
                </defs>
                <rect x={0} y={0} width={1600*zoom} height={900*zoom} fill="url(#gridp)" />
                {elements.filter(e=>e.visible !== false).sort((a,b)=>(a.z_index||0)-(b.z_index||0)).map(el => {
                  const room = el.ref_type==='room' ? (board?.rooms||[]).find(r=>r.id===el.ref_id) : null;
                  const st = room ? roomStatus(room) : null;
                  const colors = st ? STATUS_COLORS[st.key] || STATUS_COLORS.available : null;
                  const fill = mode==='operations' && colors ? colors.bg : (el.style?.fill as string) || '#e5e7eb';
                  const stroke = mode==='operations' && colors ? colors.border : (el.style?.stroke as string) || '#94a3b8';
                  const text = mode==='operations' && colors ? colors.text : '#1f2937';
                  const isSel = selectedIds.includes(el.id || "");
                  const x=el.x*zoom, y=el.y*zoom, w=el.width*zoom, h=el.height*zoom;
                  return (
                    <g key={el.id} transform={`rotate(${el.rotation||0} ${x+w/2} ${y+h/2})`} onPointerDown={(e)=>{ if(mode==='layout') onPointerDownEl(e,el,'move'); else { e.stopPropagation(); if(room) setShowRoomModal(room); setSelectedId(el.id||null); } }} style={{cursor: mode==='layout' ? (el.locked?'not-allowed':'move') : (room?'pointer':'default')}}>
                      <rect x={x} y={y} width={w} height={h} rx={6*zoom} fill={fill} stroke={isSel?"#111827":stroke} strokeWidth={isSel?2.5:1.5} opacity={el.locked?0.85:1} />
                      {el.element_type !== 'wall' && (
                        <>
                          <text x={x+w/2} y={y+h/2 - (room&&st&&mode==='operations'?6*zoom:0)} textAnchor="middle" fontSize={13*zoom} fontWeight={700} fill={text}>{el.label || room?.code || ''}</text>
                          {room && mode==='operations' && st && (
                            <>
                              <text x={x+w/2} y={y+h/2+10*zoom} textAnchor="middle" fontSize={9*zoom} fill={text}>{STATUS_COLORS[st.key]?.label}</text>
                              {st.reservation?.guest_name && <text x={x+w/2} y={y+h/2+22*zoom} textAnchor="middle" fontSize={8*zoom} fill={text}>{st.reservation.guest_name.slice(0,18)}</text>}
                            </>
                          )}
                          {room && mode==='layout' && <text x={x+w/2} y={y+h/2+14*zoom} textAnchor="middle" fontSize={9*zoom} fill="#6b7280">{room.category_name||''}</text>}
                        </>
                      )}
                      {isSel && mode==='layout' && !el.locked && (
                        <rect x={x+w-10*zoom} y={y+h-10*zoom} width={10*zoom} height={10*zoom} fill="#111827" rx={2} style={{cursor:'nwse-resize'}} onPointerDown={(e)=>onPointerDownResize(e, el)} />
                      )}
                      {el.locked && <text x={x+8*zoom} y={y+14*zoom} fontSize={10*zoom} fill="#6b7280">🔒</text>}
                    </g>
                  );
                })}
              </svg>
            </div>
            {mode==='layout' && <div className="mt-2 text-xs text-muted">Tip: click a room/facility in the left panel to place it. Drag items on the canvas to move. Drag the dark handle to resize. Use the properties panel to fine-tune. {dirty ? <span className="text-amber-600 font-medium">Unsaved changes.</span> : <span>All changes saved.</span>}</div>}
          </div>
          {/* right */}
          <div className="rounded-xl border border-line bg-surface p-3">
            <div className="mb-3 font-medium text-ink">{mode==='layout' ? 'Properties' : 'Room details'}</div>
            {mode==='layout' && selected ? (
              <div className="space-y-2 text-sm">
                <label className="block"><div className="mb-1 text-xs text-muted">Label</div><Input value={selected.label||''} onChange={e=>updateSelected({label:e.target.value})} /></label>
                <div className="grid grid-cols-2 gap-2">
                  <label><div className="mb-1 text-xs text-muted">X</div><Input type="number" value={selected.x} onChange={e=>updateSelected({x:Number(e.target.value)})} /></label>
                  <label><div className="mb-1 text-xs text-muted">Y</div><Input type="number" value={selected.y} onChange={e=>updateSelected({y:Number(e.target.value)})} /></label>
                  <label><div className="mb-1 text-xs text-muted">Width</div><Input type="number" value={selected.width} onChange={e=>updateSelected({width:Number(e.target.value)})} /></label>
                  <label><div className="mb-1 text-xs text-muted">Height</div><Input type="number" value={selected.height} onChange={e=>updateSelected({height:Number(e.target.value)})} /></label>
                  <label><div className="mb-1 text-xs text-muted">Rotation</div><Input type="number" value={selected.rotation} onChange={e=>updateSelected({rotation:Number(e.target.value)})} /></label>
                  <label><div className="mb-1 text-xs text-muted">Layer</div><Input type="number" value={selected.z_index} onChange={e=>updateSelected({z_index:Number(e.target.value)})} /></label>
                </div>
                <label><div className="mb-1 text-xs text-muted">Shape</div>
                  <Select value={selected.shape} onChange={e=>updateSelected({shape:e.target.value})}>
                    <option value="rect">Rectangle</option><option value="round">Rounded</option><option value="pill">Pill</option>
                  </Select>
                </label>
                <div className="flex flex-wrap gap-2 pt-2">
                  <Button variant="ghost" onClick={()=>updateSelected({locked: !selected.locked})}>{selected.locked ? <><Unlock className="h-4 w-4 mr-1"/>Unlock</> : <><Lock className="h-4 w-4 mr-1"/>Lock</>}</Button>
                  <Button variant="ghost" onClick={duplicateSelected}><Copy className="h-4 w-4 mr-1"/>Duplicate</Button>
                  <Button variant="ghost" onClick={deleteSelected} className="text-red-600">Delete</Button>
                </div>
                <div className="mt-2 rounded-lg bg-surface2 p-2 text-xs text-muted">
                  Type: {selected.element_type}{selected.ref_type !== 'none' ? ` · linked ${selected.ref_type}` : ' · decorative'}
                </div>
                {selected.ref_type === 'room' && selected.ref_id && (() => {
                  const room = (board?.rooms||[]).find(r=>r.id===selected.ref_id);
                  if (!room) return null;
                  return (
                    <div className="mt-3 border-t border-line pt-3 space-y-2">
                      <div className="text-xs font-semibold uppercase tracking-wide text-muted">Physical room assignment</div>
                      <label className="block text-sm"><div className="mb-1 text-xs text-muted">Building</div>
                        <select className="w-full rounded-lg border border-line bg-surface px-3 py-2" value={room.building_id || ""} onChange={e=>assignRoomMut.mutate({roomId: room.id, building_id: e.target.value || null, floor_id: room.floor_id || null})}>
                          <option value="">Unassigned</option>
                          {(buildingsQ.data||[]).map(b=><option key={b.id} value={b.id}>{b.name}</option>)}
                        </select>
                      </label>
                      <label className="block text-sm"><div className="mb-1 text-xs text-muted">Floor</div>
                        <select className="w-full rounded-lg border border-line bg-surface px-3 py-2" value={room.floor_id || ""} onChange={e=>assignRoomMut.mutate({roomId: room.id, building_id: room.building_id || null, floor_id: e.target.value || null})}>
                          <option value="">Unassigned</option>
                          {(floorsQ.data||[]).filter(f=>!room.building_id || f.building_id===room.building_id).map(f=><option key={f.id} value={f.id}>{f.name}</option>)}
                        </select>
                      </label>
                      <div className="text-xs text-muted">This changes the room's actual building/floor assignment (not just layout position).</div>
                    </div>
                  );
                })()}
              </div>
            ) : mode==='layout' ? (
              <div className="text-sm text-muted">Select an element on the canvas to edit its properties. You can place rooms and facilities from the left panel, then arrange them to match the real building.</div>
            ) : (
              <div className="space-y-2 text-sm text-muted">
                <p>Select a room on the layout to see details.</p>
                <div className="rounded-lg bg-surface2 p-3">
                  <div className="font-medium text-ink mb-1">Operational tips</div>
                  <ul className="list-disc pl-4 space-y-1">
                    <li>Use date navigation to inspect past/future occupancy.</li>
                    <li>Switch to Room rack for date-range planning.</li>
                    <li>Switch to Day timeline for hourly arrivals/departures.</li>
                  </ul>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
      {mode === "rack" && (
        <div className="rounded-xl border border-line bg-surface p-3">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="font-medium text-ink">Room rack planner</div>
              <div className="text-xs text-muted">Rooms on the left, dates across the top. Drag a reservation block to move it. Drag from the last day of a stay to extend/shorten checkout. Changes are confirmed before saving.</div>
            </div>
            <div className="flex items-center gap-2">
              <Button variant="ghost" onClick={()=>setRackFrom(addDays(rackFrom,-7))}>Prev week</Button>
              <Button variant="ghost" onClick={()=>setRackFrom(today)}>Today</Button>
              <Button variant="ghost" onClick={()=>setRackFrom(addDays(rackFrom,7))}>Next week</Button>
              <Input type="date" value={rackFrom} onChange={e=>e.target.value&&setRackFrom(e.target.value)} className="max-w-[160px]" />
              <Select value={String(rackDays)} onChange={e=>setRackDays(Number(e.target.value))}><option value="7">7 days</option><option value="14">14 days</option><option value="30">30 days</option></Select>
            </div>
          </div>
          <div className="overflow-auto border border-line rounded-xl">
            <div className="min-w-[900px]">
              <div className="grid" style={{gridTemplateColumns: `180px repeat(${rackDates.length}, minmax(52px,1fr))`}}>
                <div className="sticky left-0 z-10 border-b border-r border-line bg-surface2 px-3 py-2 text-xs font-semibold text-muted">Room</div>
                {rackDates.map(d => (
                  <div key={d} className={`border-b border-r border-line px-1 py-2 text-center text-[11px] ${d===today?"bg-blue-50 font-semibold text-blue-700":"bg-surface2 text-muted"}`}>
                    <div>{new Date(d+"T00:00:00").toLocaleDateString(undefined,{weekday:"short"})}</div>
                    <div>{new Date(d+"T00:00:00").getDate()}</div>
                  </div>
                ))}
                {rackRooms.map(room => {
                  const rowRes = rackReservations.filter(r => r.accommodation_unit_id===room.id && !["cancelled","no_show"].includes(r.status_code));
                  return (
                    <div key={room.id} className="contents">
                      <div className="sticky left-0 z-10 border-b border-r border-line bg-surface px-3 py-2">
                        <div className="text-sm font-medium text-ink">{room.code}</div>
                        <div className="text-[11px] text-muted">{room.category_name || room.floor || ''}</div>
                      </div>
                      {rackDates.map(d => {
                        const dayRes = rowRes.find(r => r.check_in_date <= d && r.check_out_date > d);
                        const isStart = dayRes?.check_in_date === d;
                        const isEnd = dayRes && dayRes.check_out_date === addDays(d,1);
                        const color = dayRes ? (STATUS_COLORS[dayRes.status_code] || STATUS_COLORS.confirmed) : null;
                        return (
                          <div key={d} className={`relative h-12 border-b border-r border-line ${d===today?"bg-blue-50/30":""}`}
                            onDragOver={(e)=>{ if (e.dataTransfer.types.includes("text/reservation")) e.preventDefault(); }}
                            onDrop={(e)=>{
                              const raw = e.dataTransfer.getData("text/reservation"); if(!raw) return;
                              e.preventDefault();
                              try {
                                const payload = JSON.parse(raw) as {id:string; check_in_date:string; check_out_date:string; room_id:string; pickup_date:string; mode?: "move"|"resize_end"|"resize_start"};
                                const reservation = rackReservations.find(r=>r.id===payload.id);
                                if (!reservation) return;
                                let newCheckIn = payload.check_in_date;
                                let newCheckOut = payload.check_out_date;
                                let toRoomId = room.id;
                                if (payload.mode === "resize_end") {
                                  // Extend/shorten by dropping the end on a new day (same room).
                                  toRoomId = reservation.accommodation_unit_id || room.id;
                                  newCheckOut = addDays(d, 1);
                                  if (newCheckOut <= newCheckIn) return; // invalid
                                } else if (payload.mode === "resize_start") {
                                  toRoomId = reservation.accommodation_unit_id || room.id;
                                  newCheckIn = d;
                                  if (newCheckIn >= newCheckOut) return;
                                } else {
                                  const shift = daysBetween(payload.pickup_date, d);
                                  newCheckIn = addDays(payload.check_in_date, shift);
                                  newCheckOut = addDays(payload.check_out_date, shift);
                                }
                                if ((reservation.accommodation_unit_id || toRoomId) === toRoomId && newCheckIn === reservation.check_in_date && newCheckOut === reservation.check_out_date) return;
                                const toRoom = (board?.rooms||rackRooms||[]).find(r=>r.id===toRoomId) || room;
                                setPendingMove({ reservation, toRoomId, toRoomCode: toRoom.code, newCheckIn, newCheckOut });
                              } catch {}
                            }}
                            onClick={()=>{ setDate(d); if(dayRes) { setShowRoomModal(room); } }}>
                            {dayRes && (
                              <div className="absolute inset-y-1 left-0 right-0 flex items-center px-1" style={{left: isStart?2:0, right: isEnd?2:0}}>
                                <div draggable
                                  onDragStart={(e)=>{ const mode = (d === addDays(dayRes.check_out_date, -1)) ? "resize_end" : (d === dayRes.check_in_date ? "move" : "move"); e.dataTransfer.setData("text/reservation", JSON.stringify({id: dayRes.id, check_in_date: dayRes.check_in_date, check_out_date: dayRes.check_out_date, room_id: room.id, pickup_date: d, mode})); e.dataTransfer.effectAllowed = "move"; }}
                                  className="flex h-full w-full items-center overflow-hidden rounded px-1 text-[10px] font-medium text-white cursor-grab active:cursor-grabbing" style={{background: color?.border || '#3b82f6', borderTopLeftRadius: isStart?6:0, borderBottomLeftRadius: isStart?6:0, borderTopRightRadius: isEnd?6:0, borderBottomRightRadius: isEnd?6:0}} title={`${dayRes.guest_name || dayRes.code} (${dayRes.status_code}, ${dayRes.check_in_date}→${dayRes.check_out_date}). ${d === addDays(dayRes.check_out_date,-1) ? "Drag this end cell to extend/shorten checkout." : "Drag to move."}`}>
                                  {isStart ? (dayRes.guest_name || dayRes.code) : ''}
                                  {isEnd && <span className="ml-auto pl-1 opacity-80">↔</span>}
                                </div>
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      )}

      {mode === "timeline" && (
        <div className="rounded-xl border border-line bg-surface p-3">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="font-medium text-ink">Day timeline</div>
              <div className="text-xs text-muted">{niceDate(date)} · Hourly room schedule (00:00–24:00)</div>
            </div>
            <div className="flex items-center gap-2">
              <Button variant="ghost" onClick={()=>setDate(addDays(date,-1))}>Previous day</Button>
              <Button variant="ghost" onClick={()=>setDate(today)}>Today</Button>
              <Button variant="ghost" onClick={()=>setDate(addDays(date,1))}>Next day</Button>
            </div>
          </div>
          <div className="overflow-auto rounded-xl border border-line">
            <div style={{minWidth: 1200}}>
              <div className="grid" style={{gridTemplateColumns: '160px repeat(24, minmax(38px,1fr))'}}>
                <div className="sticky left-0 z-10 border-b border-r border-line bg-surface2 px-3 py-2 text-xs font-semibold text-muted">Room</div>
                {Array.from({length:24},(_,h)=><div key={h} className="border-b border-r border-line bg-surface2 px-1 py-2 text-center text-[10px] text-muted">{String(h).padStart(2,'0')}:00</div>)}
                {rackRooms.map(room => {
                  const dayRes = rackReservations.filter(r=>r.accommodation_unit_id===room.id && r.check_in_date <= date && r.check_out_date > addDays(date,-1) && !['cancelled','no_show'].includes(r.status_code));
                  return (
                    <div key={room.id} className="contents">
                      <div className="sticky left-0 z-10 border-b border-r border-line bg-surface px-3 py-2 text-sm"><div className="font-medium text-ink">{room.code}</div><div className="text-[10px] text-muted">{room.category_name||''}</div></div>
                      {Array.from({length:24},(_,h)=>{
                        const inHouse = dayRes.find(r => r.check_in_date < date && r.check_out_date > addDays(date,1));
                        const arriving = dayRes.find(r => r.check_in_date === date);
                        const departing = dayRes.find(r => r.check_out_date === addDays(date,1));
                        let cellRes: PlannerReservationRow | undefined;
                        let label = "";
                        if (inHouse) { cellRes = inHouse; label = h===0 ? (inHouse.guest_name||inHouse.code) : ""; }
                        else if (arriving && departing && arriving.id===departing.id) { cellRes = arriving; if (h===14) label = `In: ${arriving.guest_name||""}`; if (h===10) label = `Out 11:00`; }
                        else {
                          if (departing && h < 11) { cellRes = departing; label = h===0 ? `Out: ${departing.guest_name||""}` : ""; }
                          if (arriving && h >= 14) { cellRes = arriving; label = h===14 ? `In: ${arriving.guest_name||""}` : ""; }
                        }
                        const color = cellRes ? (STATUS_COLORS[cellRes.status_code] || STATUS_COLORS.confirmed) : null;
                        const isArriveHour = arriving && h===14;
                        const isDepartHour = departing && h===11;
                        return (
                          <div key={h} className={`relative h-10 border-b border-r border-line ${isArriveHour||isDepartHour?"bg-amber-50/50":""}`} title={cellRes?`${cellRes.guest_name||cellRes.code} (${cellRes.status_code})`:""}>
                            {cellRes && <div className="absolute inset-y-1 left-0 right-0" style={{background: color?.border || '#3b82f6', opacity:0.78, borderRadius: (h===0||h===14)?4:0}} />}
                            {label && <div className="absolute inset-0 flex items-center px-1 text-[10px] font-medium text-white overflow-hidden whitespace-nowrap">{label}</div>}
                          </div>
                        );
                      })}
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
          <div className="mt-2 text-xs text-muted">Check-in is shown from 14:00 and check-out until 11:00 by default. Reservation bars are positioned by day occupancy; use Room rack for multi-day planning and the room popup for exact details.</div>
        </div>
      )}

      {createOpen && (
        <Modal open={true} onClose={()=>setCreateOpen(null)} title={`Create reservation · Room ${createOpen.room.code}`} panelClassName="max-w-3xl">
          <div className="space-y-4 text-sm">
            <div className="grid gap-3 md:grid-cols-2">
              <label className="block"><div className="mb-1 text-xs text-muted">Guest</div>
                <select className="w-full rounded-lg border border-line bg-surface px-3 py-2" value={newRes.guest_profile_id} onChange={e=>setNewRes({...newRes, guest_profile_id:e.target.value})}>
                  <option value="">Select guest...</option>
                  {(guestsQ.data||[]).map((g:any)=> <option key={g.id} value={g.id}>{(g.first_name||"") + " " + (g.last_name||"") || g.email || g.id}</option>)}
                </select>
              </label>
              <label className="block"><div className="mb-1 text-xs text-muted">Room category</div>
                <select className="w-full rounded-lg border border-line bg-surface px-3 py-2" value={newRes.accommodation_category_id || createOpen.room.category_id} onChange={e=>setNewRes({...newRes, accommodation_category_id:e.target.value})}>
                  <option value={createOpen.room.category_id}>{createOpen.room.category_name || "Room category"}</option>
                  {(catsQ.data||[]).filter((c:any)=>c.id!==createOpen.room.category_id).map((c:any)=><option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              </label>
              <label className="block"><div className="mb-1 text-xs text-muted">Check-in</div><Input type="date" value={createOpen.checkIn} onChange={e=>setCreateOpen({...createOpen, checkIn:e.target.value})} /></label>
              <label className="block"><div className="mb-1 text-xs text-muted">Check-out</div><Input type="date" value={createOpen.checkOut} onChange={e=>setCreateOpen({...createOpen, checkOut:e.target.value})} /></label>
              <label className="block"><div className="mb-1 text-xs text-muted">Status</div>
                <select className="w-full rounded-lg border border-line bg-surface px-3 py-2" value={newRes.status_code} onChange={e=>setNewRes({...newRes, status_code:e.target.value})}>
                  <option value="confirmed">Confirmed</option>
                  <option value="tentative">Tentative</option>
                  <option value="checked_in">Checked in</option>
                </select>
              </label>
              <label className="block"><div className="mb-1 text-xs text-muted">Total/base amount</div><Input value={newRes.base_amount} onChange={e=>setNewRes({...newRes, base_amount:e.target.value})} /></label>
            </div>
            <div className="rounded-lg bg-surface2 p-3 text-xs text-muted">
              Property: {(propsQ.data||[]).find((p:any)=>p.id===propertyId)?.name || propertyId} · Room: {createOpen.room.code} ({createOpen.room.category_name || "Room"}) · Capacity: {createOpen.room.capacity_adults} adults, {createOpen.room.capacity_children} children
              {quoteQ.data?.total ? <span> · Rate quote: {quoteQ.data.total}</span> : null}
            </div>
            {(Number(newRes.adults||0) > (createOpen.room.capacity_adults||0) || Number(newRes.children||0) > (createOpen.room.capacity_children||0)) && (
              <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">Guest count exceeds room capacity. The server may reject this reservation.</div>
            )}
            <div className="flex justify-end gap-2">
              <Button variant="ghost" onClick={()=>setCreateOpen(null)}>Cancel</Button>
              <Button onClick={()=>createResMut.mutate()} disabled={createResMut.isPending || !newRes.guest_profile_id}>{createResMut.isPending?"Creating...":"Create reservation"}</Button>
            </div>
          </div>
        </Modal>
      )}

      {pendingMove && (
        <Modal open={true} onClose={()=>setPendingMove(null)} title="Confirm reservation move" panelClassName="max-w-2xl">
          <div className="space-y-4 text-sm">
            <p className="text-muted">Review the change before saving. The reservation will only be updated after confirmation.</p>
            <div className="grid gap-3 md:grid-cols-2">
              <div className="rounded-lg border border-line p-3">
                <div className="text-xs uppercase tracking-wide text-muted mb-1">Current</div>
                <div><span className="text-muted">Guest:</span> <span className="font-medium text-ink">{pendingMove.reservation.guest_name || pendingMove.reservation.code}</span></div>
                <div><span className="text-muted">Room:</span> { (board?.rooms||rackRooms||[]).find(r=>r.id===pendingMove.reservation.accommodation_unit_id)?.code || 'Unassigned' }</div>
                <div><span className="text-muted">Check-in:</span> {pendingMove.reservation.check_in_date}</div>
                <div><span className="text-muted">Check-out:</span> {pendingMove.reservation.check_out_date}</div>
              </div>
              <div className="rounded-lg border border-line p-3">
                <div className="text-xs uppercase tracking-wide text-muted mb-1">New</div>
                <div><span className="text-muted">Guest:</span> <span className="font-medium text-ink">{pendingMove.reservation.guest_name || pendingMove.reservation.code}</span></div>
                <div><span className="text-muted">Room:</span> {pendingMove.toRoomCode}</div>
                <div><span className="text-muted">Check-in:</span> {pendingMove.newCheckIn}</div>
                <div><span className="text-muted">Check-out:</span> {pendingMove.newCheckOut}</div>
              </div>
            </div>
            {(() => {
              const allRes = [...(reservations || []), ...(rackReservations || [])];
              const conflicts = allRes.filter(r => r.id !== pendingMove.reservation.id && r.accommodation_unit_id === pendingMove.toRoomId && !["cancelled","no_show"].includes(r.status_code) && r.check_in_date < pendingMove.newCheckOut && r.check_out_date > pendingMove.newCheckIn);
              const targetRoom = (board?.rooms||rackRooms||[]).find(r=>r.id===pendingMove.toRoomId);
              const capWarn = targetRoom ? ((pendingMove.reservation.adults > targetRoom.capacity_adults) || (pendingMove.reservation.children > targetRoom.capacity_children)) : false;
              return (
                <div className="space-y-2">
                  {conflicts.length > 0 && <div className="rounded-lg bg-red-50 border border-red-200 p-3 text-red-800">Possible conflict in loaded range: {conflicts.map(c=>`${c.guest_name || c.code} (${c.check_in_date}→${c.check_out_date}, ${c.status_code})`).join("; ")}. The server will also validate before saving.</div>}
                  {capWarn && <div className="rounded-lg bg-amber-50 border border-amber-200 p-3 text-amber-800">Capacity warning: guest count ({pendingMove.reservation.adults} adults, {pendingMove.reservation.children} children) exceeds target room capacity ({targetRoom?.capacity_adults} adults, {targetRoom?.capacity_children} children).</div>}
                  {conflicts.length === 0 && !capWarn && <div className="rounded-lg bg-amber-50 border border-amber-200 p-3 text-amber-800">No conflict detected in the loaded date range. The system will still validate availability/conflicts on save.</div>}
                </div>
              );
            })()}
            <div className="flex gap-2 justify-end">
              <Button variant="ghost" onClick={()=>setPendingMove(null)}>Cancel</Button>
              <Button onClick={()=>moveReservationMut.mutate({ reservation: pendingMove.reservation, toRoomId: pendingMove.toRoomId, newCheckIn: pendingMove.newCheckIn, newCheckOut: pendingMove.newCheckOut })} disabled={moveReservationMut.isPending}>{moveReservationMut.isPending ? "Saving..." : "Confirm move"}</Button>
            </div>
          </div>
        </Modal>
      )}

      {showRoomModal && (() => {
        const room = showRoomModal;
        const st = statusForRoom(room, date, reservations);
        const colors = STATUS_COLORS[st.key] || STATUS_COLORS.available;
        const roomRes = reservations.filter(r => r.accommodation_unit_id === room.id).sort((a,b)=>a.check_in_date.localeCompare(b.check_in_date));
        const current = st.reservation;
        return (
          <Modal open={true} onClose={()=>setShowRoomModal(null)} title={`Room ${room.code}`} panelClassName="max-w-5xl">
            <div className="space-y-4">
              <div className="flex flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-2 rounded-full border px-3 py-1 text-sm font-medium" style={{background:colors.bg,borderColor:colors.border,color:colors.text}}>{colors.icon} {colors.label}</span>
                <span className="text-sm text-muted">{niceDate(date)}</span>
              </div>
              <div className="grid gap-4 md:grid-cols-2">
                <div className="rounded-xl border border-line p-4">
                  <div className="mb-2 font-medium text-ink">Room information</div>
                  <dl className="grid grid-cols-2 gap-x-3 gap-y-2 text-sm">
                    <dt className="text-muted">Room</dt><dd className="text-ink font-medium">{room.code} {room.name ? `· ${room.name}`:""}</dd>
                    <dt className="text-muted">Type</dt><dd className="text-ink">{room.category_name || '—'}</dd>
                    <dt className="text-muted">Capacity</dt><dd className="text-ink">{room.capacity_adults} adults, {room.capacity_children} children</dd>
                    <dt className="text-muted">Housekeeping</dt><dd className="text-ink">{room.housekeeping_status || '—'}</dd>
                    <dt className="text-muted">Maintenance</dt><dd className="text-ink">{room.maintenance_status || 'No open issue'}</dd>
                    <dt className="text-muted">Floor</dt><dd className="text-ink">{room.floor || '—'}</dd>
                  </dl>
                </div>
                <div className="rounded-xl border border-line p-4">
                  <div className="mb-2 font-medium text-ink">Current reservation</div>
                  {current ? (
                    <dl className="grid grid-cols-2 gap-x-3 gap-y-2 text-sm">
                      <dt className="text-muted">Guest</dt><dd className="text-ink font-medium">{current.guest_name || '—'}</dd>
                      <dt className="text-muted">Reference</dt><dd className="text-ink">{current.code}</dd>
                      <dt className="text-muted">Status</dt><dd className="text-ink">{current.status_code}</dd>
                      <dt className="text-muted">Check-in</dt><dd className="text-ink">{current.check_in_date}</dd>
                      <dt className="text-muted">Check-out</dt><dd className="text-ink">{current.check_out_date}</dd>
                      <dt className="text-muted">Guests</dt><dd className="text-ink">{current.adults} adults, {current.children} children</dd>
                      <dt className="text-muted">Total</dt><dd className="text-ink">{Number(current.total_amount||0).toLocaleString()}</dd>
                      <dt className="text-muted">Source</dt><dd className="text-ink">{current.source || '—'}</dd>
                    </dl>
                  ) : <div className="text-sm text-muted">No reservation on this room for the selected date. This room is available for booking.</div>}
                </div>
              </div>

              <div className="rounded-xl border border-line p-4">
                <div className="mb-2 font-medium text-ink">Reservations for this room (visible range)</div>
                {roomRes.length === 0 ? <div className="text-sm text-muted">No reservations in the loaded date range.</div> : (
                  <div className="overflow-auto">
                    <table className="w-full text-sm">
                      <thead><tr className="text-left text-xs text-muted"><th className="py-1 pr-2">Guest</th><th className="py-1 pr-2">Status</th><th className="py-1 pr-2">Check-in</th><th className="py-1 pr-2">Check-out</th><th className="py-1 pr-2">Guests</th><th className="py-1">Ref</th></tr></thead>
                      <tbody>
                        {roomRes.map(r => (
                          <tr key={r.id} className="border-t border-line">
                            <td className="py-2 pr-2 font-medium text-ink">{r.guest_name || '—'}</td>
                            <td className="py-2 pr-2"><span className="rounded-full px-2 py-0.5 text-xs" style={{background:(STATUS_COLORS[r.status_code]?.bg||'#eee'), color:(STATUS_COLORS[r.status_code]?.text||'#333')}}>{r.status_code}</span></td>
                            <td className="py-2 pr-2">{r.check_in_date}</td>
                            <td className="py-2 pr-2">{r.check_out_date}</td>
                            <td className="py-2 pr-2">{r.adults}/{r.children}</td>
                            <td className="py-2">{r.code}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>

              {current && (
                <div className="rounded-xl border border-line p-4 space-y-3">
                  <div className="font-medium text-ink">Reservation actions</div>
                  <div className="flex flex-wrap gap-2">
                    {current.status_code === "tentative" && <Button variant="ghost" onClick={()=>actionMut.mutate({id:current.id, action:"confirm"})} disabled={actionMut.isPending}>Confirm</Button>}
                    {(current.status_code === "confirmed" || current.status_code === "tentative") && <Button variant="ghost" onClick={()=>actionMut.mutate({id:current.id, action:"check-in"})} disabled={actionMut.isPending}>Check in</Button>}
                    {current.status_code === "checked_in" && <Button variant="ghost" onClick={()=>actionMut.mutate({id:current.id, action:"check-out"})} disabled={actionMut.isPending}>Check out</Button>}
                    {(current.status_code === "confirmed" || current.status_code === "tentative") && <Button variant="ghost" onClick={()=>actionMut.mutate({id:current.id, action:"cancel"})} disabled={actionMut.isPending}>Cancel</Button>}
                    {current.status_code === "confirmed" && <Button variant="ghost" onClick={()=>actionMut.mutate({id:current.id, action:"no-show"})} disabled={actionMut.isPending}>No-show</Button>}
                    {!["cancelled","no_show","checked_out"].includes(current.status_code) && (
                      <>
                        <Button variant="ghost" onClick={()=>moveReservationMut.mutate({ reservation: current, toRoomId: current.accommodation_unit_id || room.id, newCheckIn: current.check_in_date, newCheckOut: addDays(current.check_out_date, 1) })} disabled={moveReservationMut.isPending}>Extend +1 night</Button>
                        <Button variant="ghost" onClick={()=>{ const nextOut = addDays(current.check_out_date, -1); if (nextOut <= current.check_in_date) { toast("Cannot shorten: checkout must be after check-in", "error"); return; } moveReservationMut.mutate({ reservation: current, toRoomId: current.accommodation_unit_id || room.id, newCheckIn: current.check_in_date, newCheckOut: nextOut }); }} disabled={moveReservationMut.isPending}>Shorten -1 night</Button>
                      </>
                    )}
                    <Button variant="ghost" onClick={()=>setEditRes({id: current.id, roomId: current.accommodation_unit_id || room.id, checkIn: current.check_in_date, checkOut: current.check_out_date, version: current.version})}>Change room / dates</Button>
                  </div>
                  {editRes?.id === current.id && (
                    <div className="grid gap-2 md:grid-cols-4 items-end border-t border-line pt-3">
                      <label className="text-sm"><div className="text-xs text-muted mb-1">Room</div>
                        <select className="w-full rounded-lg border border-line bg-surface px-3 py-2" value={editRes.roomId} onChange={e=>setEditRes({...editRes, roomId:e.target.value})}>
                          {(board?.rooms||[]).map(r => <option key={r.id} value={r.id}>{r.code} {r.name?`- ${r.name}`:""}</option>)}
                        </select>
                      </label>
                      <label className="text-sm"><div className="text-xs text-muted mb-1">Check-in</div><Input type="date" value={editRes.checkIn} onChange={e=>setEditRes({...editRes, checkIn:e.target.value})} /></label>
                      <label className="text-sm"><div className="text-xs text-muted mb-1">Check-out</div><Input type="date" value={editRes.checkOut} onChange={e=>setEditRes({...editRes, checkOut:e.target.value})} /></label>
                      <div className="flex gap-2"><Button onClick={()=>{ const toRoom = (board?.rooms||rackRooms||[]).find(r=>r.id===editRes.roomId); setPendingMove({ reservation: current, toRoomId: editRes.roomId, toRoomCode: toRoom?.code || editRes.roomId, newCheckIn: editRes.checkIn, newCheckOut: editRes.checkOut }); setEditRes(null); setShowRoomModal(null); }} disabled={moveReservationMut.isPending}>Review move</Button><Button variant="ghost" onClick={()=>setEditRes(null)}>Cancel</Button></div>
                    </div>
                  )}
                </div>
              )}

              <div className="grid gap-4 md:grid-cols-2">
                <div className="rounded-xl border border-line p-4 space-y-2">
                  <div className="font-medium text-ink">Housekeeping</div>
                  <div className="text-xs text-muted">Create a task for this room (uses existing housekeeping workflow).</div>
                  <div className="flex gap-2">
                    <select className="w-full rounded-lg border border-line bg-surface px-3 py-2 text-sm" value={hkTaskTypeId} onChange={e=>setHkTaskTypeId(e.target.value)}>
                      <option value="">Select task type...</option>
                      {(taskTypesQ.data||[]).map(t => <option key={t.id} value={t.id}>{t.name || t.code}</option>)}
                    </select>
                    <Button variant="ghost" onClick={()=>createHkTaskMut.mutate(room)} disabled={createHkTaskMut.isPending || !hkTaskTypeId}>Create task</Button>
                  </div>
                  {!taskTypesQ.isLoading && (taskTypesQ.data||[]).length===0 && <div className="text-xs text-amber-700">No housekeeping task types configured.</div>}
                </div>
                <div className="rounded-xl border border-line p-4 space-y-2">
                  <div className="font-medium text-ink">Maintenance</div>
                  <div className="text-xs text-muted">Report an issue for this room.</div>
                  <div className="flex gap-2">
                    <Input placeholder="Issue title (e.g. AC not cooling)" value={maintTitle} onChange={e=>setMaintTitle(e.target.value)} />
                    <select className="rounded-lg border border-line bg-surface px-3 py-2 text-sm" value={maintPriority} onChange={e=>setMaintPriority(e.target.value)}>
                      <option value="low">Low</option>
                      <option value="medium">Medium</option>
                      <option value="high">High</option>
                      <option value="urgent">Urgent</option>
                    </select>
                  </div>
                  <div><Button variant="ghost" onClick={()=>createMaintMut.mutate(room)} disabled={createMaintMut.isPending || !maintTitle.trim()}>Create maintenance request</Button></div>
                </div>
              </div>

              <div className="flex flex-wrap gap-2">
                <Button onClick={()=>{ setNewRes(r=>({...r, accommodation_category_id: room.category_id, guest_profile_id:"", status_code:"confirmed", base_amount:"0"})); setCreateOpen({room, checkIn: date, checkOut: addDays(date,1)}); }}>{current ? "New reservation" : "Create reservation"}</Button>
                <Button variant="ghost" onClick={()=>{ window.location.hash = `#/reservations?property_id=${encodeURIComponent(room.property_id)}&room_id=${encodeURIComponent(room.id)}&check_in=${encodeURIComponent(date)}`; setShowRoomModal(null); }}>Open full reservations page</Button>
                <Button variant="ghost" onClick={()=>{ window.location.hash = `#/frontdesk?property_id=${encodeURIComponent(room.property_id)}&date=${encodeURIComponent(date)}`; setShowRoomModal(null); }}>Open front desk</Button>
                <Button variant="ghost" onClick={()=>{ window.location.hash = `#/housekeeping?property_id=${encodeURIComponent(room.property_id)}`; setShowRoomModal(null); }}>Housekeeping</Button>
                <Button variant="ghost" onClick={()=>setShowRoomModal(null)}>Close</Button>
              </div>
            </div>
          </Modal>
        );
      })()}
    </div>
  );
}
