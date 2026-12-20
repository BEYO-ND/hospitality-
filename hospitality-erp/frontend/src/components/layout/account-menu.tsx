import { UserRound } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Button } from "../ui/button";
import { CopyButton } from "../ui/copy-button";

interface Props {
  tenantId: string;
  membershipId: string;
  onLogout: () => void;
}

export function AccountMenu({ tenantId, membershipId, onLogout }: Props) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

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
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label="Account menu"
        onClick={() => setOpen((value) => !value)}
      >
        <UserRound size={16} aria-hidden="true" />
        <span className="ml-2 hidden text-xs sm:inline">{tenantId.slice(0, 8)}</span>
      </Button>
      {open && (
        <div
          role="menu"
          className="absolute right-0 z-20 mt-2 w-72 origin-top-right animate-scale-in rounded-card border border-line bg-surface p-3 text-sm shadow-lift"
        >
          <p className="text-xs uppercase tracking-wide text-muted">Tenant</p>
          <p className="mb-2 flex items-center gap-1 break-all font-mono text-xs text-ink">
            {tenantId} <CopyButton value={tenantId} label="tenant id" />
          </p>
          <p className="text-xs uppercase tracking-wide text-muted">Membership</p>
          <p className="mb-3 flex items-center gap-1 break-all font-mono text-xs text-ink">
            {membershipId} <CopyButton value={membershipId} label="membership id" />
          </p>
          <Button variant="secondary" className="w-full" onClick={onLogout}>
            Sign out
          </Button>
        </div>
      )}
    </div>
  );
}
