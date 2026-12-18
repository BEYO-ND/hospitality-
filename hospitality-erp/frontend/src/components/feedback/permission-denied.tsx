import { Button } from "../ui/button";

interface Props {
  onHome: () => void;
}

export function PermissionDenied({ onHome }: Props) {
  return (
    <div className="grid justify-items-center gap-3 py-16 text-center">
      <p className="text-5xl font-bold text-muted">403</p>
      <p className="text-lg font-medium text-ink">You do not have access to this page</p>
      <p className="max-w-md text-sm text-muted">
        Your membership does not include the permission required here. Ask a tenant administrator if you need it.
      </p>
      <Button onClick={onHome}>Go to the dashboard</Button>
    </div>
  );
}
