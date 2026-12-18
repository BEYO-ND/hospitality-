import { Component, type ErrorInfo, type ReactNode } from "react";
import { Button } from "../ui/button";

interface Props {
  children: ReactNode;
}

interface State {
  error: Error | null;
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("Uncaught UI error", error, info.componentStack);
  }

  render() {
    if (this.state.error) {
      return (
        <div
          role="alert"
          className="mx-auto mt-24 grid max-w-lg justify-items-center gap-3 rounded-card border border-danger/30 bg-surface p-8 text-center shadow-card"
        >
          <p className="text-lg font-semibold text-danger">The page hit an unexpected error</p>
          <p className="text-sm text-muted">Your session is still active. Reload to continue.</p>
          <details className="max-w-full text-left text-xs text-muted">
            <summary className="cursor-pointer">Technical details</summary>
            <pre className="mt-2 overflow-x-auto whitespace-pre-wrap break-words">{this.state.error.message}</pre>
          </details>
          <Button onClick={() => window.location.reload()}>Reload</Button>
        </div>
      );
    }
    return this.props.children;
  }
}
