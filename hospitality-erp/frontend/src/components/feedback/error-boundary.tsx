import { Component, type ErrorInfo, type ReactNode } from "react";
import { Button } from "../ui/button";
import { t } from "../../i18n/messages";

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
          <p className="text-lg font-semibold text-danger">{t("ui.unexpectedError")}</p>
          <p className="text-sm text-muted">{t("ui.errorKeepsPlace")}</p>
          <details className="max-w-full text-left text-xs text-muted">
            <summary className="cursor-pointer">{t("ui.technicalDetails")}</summary>
            <pre className="mt-2 overflow-x-auto whitespace-pre-wrap break-words">{this.state.error.message}</pre>
          </details>
          <div className="flex flex-wrap items-center justify-center gap-2">
            {/* Retrying resets this boundary only: the route in the URL is untouched. */}
            <Button onClick={() => this.setState({ error: null })}>{t("ui.tryAgain")}</Button>
            <Button variant="secondary" onClick={() => window.location.reload()}>
              {t("ui.reload")}
            </Button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
