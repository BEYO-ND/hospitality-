import { Lock } from "lucide-react";
import { Button } from "../ui/button";

interface Props {
  onHome: () => void;
}

export function PermissionDenied({ onHome }: Props) {
  return (
    <div className="grid justify-items-center gap-3 py-20 text-center">
      <p
        aria-hidden="true"
        className="select-none font-display text-7xl font-semibold leading-none tracking-tight text-brand/30"
      >
        403
      </p>
      <p className="font-display text-2xl font-semibold tracking-tight text-ink">
        You do not have access to this page
      </p>
      <p className="flex max-w-md items-center gap-1.5 text-sm text-muted">
        <Lock size={14} aria-hidden="true" />
        Your membership does not include the permission required here. Ask a tenant administrator if you need it.
      </p>
      <Button className="mt-1" onClick={onHome}>
        Go to the dashboard
      </Button>
    </div>
  );
}
