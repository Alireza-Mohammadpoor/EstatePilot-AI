import { AlertCircle, Inbox } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/client";
import { t } from "@/lib/i18n";

export function LoadingState({ rows = 4 }: { rows?: number }) {
  return (
    <div role="status" aria-label="loading" className="space-y-2">
      {Array.from({ length: rows }, (_, i) => <Skeleton key={i} className="h-12" />)}
    </div>
  );
}

export function ErrorState({ error, onRetry }: { error: unknown; onRetry: () => void }) {
  const forbidden = error instanceof ApiError && error.status === 403;
  return (
    <div role="alert" className="flex flex-col items-center gap-3 rounded-lg border bg-card p-8 text-center">
      <AlertCircle className="h-6 w-6 text-destructive" />
      <p>{forbidden ? t.states.forbidden : t.states.loadError}</p>
      {!forbidden && <Button variant="outline" onClick={onRetry}>{t.states.retry}</Button>}
    </div>
  );
}

export function EmptyState({ message = t.states.empty }: { message?: string }) {
  return (
    <div className="flex flex-col items-center gap-2 rounded-lg border border-dashed p-10 text-center text-muted-foreground">
      <Inbox className="h-6 w-6" />
      <p>{message}</p>
    </div>
  );
}
