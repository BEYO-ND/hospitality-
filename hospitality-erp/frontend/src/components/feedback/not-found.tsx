import { Button } from "../ui/button";

interface Props {
  onHome: () => void;
}

export function NotFound({ onHome }: Props) {
  return (
    <div className="grid justify-items-center gap-3 py-16 text-center">
      <p className="text-5xl font-bold text-muted">404</p>
      <p className="text-lg font-medium text-ink">Page not found</p>
      <p className="max-w-md text-sm text-muted">The page you tried to open does not exist in this workspace.</p>
      <Button onClick={onHome}>Go to the dashboard</Button>
    </div>
  );
}
