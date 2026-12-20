import { AlertTriangle } from "lucide-react";
import { Button } from "../ui/button";

interface ErrorStateProps {
  message: string;
  onRetry?: () => void;
}

export function ErrorState({ message, onRetry }: ErrorStateProps) {
  return (
    <div
      role="alert"
      className="grid justify-items-center gap-3 rounded-card border border-danger/25 bg-danger/5 px-6 py-10 text-center"
    >
      <span className="grid h-11 w-11 place-items-center rounded-full bg-danger/10 text-danger">
        <AlertTriangle size={18} aria-hidden="true" />
      </span>
      <div className="grid gap-1">
        <p className="font-medium text-ink">Something went wrong</p>
        <p className="max-w-md break-words text-sm text-muted">{message}</p>
      </div>
      {onRetry && (
        <Button variant="secondary" onClick={onRetry}>
          Try again
        </Button>
      )}
    </div>
  );
}
