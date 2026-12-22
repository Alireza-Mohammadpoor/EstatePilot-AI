"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useApiQuery } from "@/hooks/use-api-query";
import { api } from "@/lib/api/client";
import type { Page, PendingQuestion } from "@/types/api";

function Item({ question }: { question: PendingQuestion }) {
  const [answer, setAnswer] = useState("");
  const queryClient = useQueryClient();
  const send = useMutation({
    mutationFn: () => api(`ai/pending-questions/${question.id}/answer`, { method: "POST", body: JSON.stringify({ answer }) }),
    onSuccess: () => queryClient.invalidateQueries(),
  });
  return (
    <li className="space-y-2 rounded-lg border bg-card p-4">
      <p className="text-sm">{question.question}</p>
      <div className="flex gap-2">
        <Input aria-label="پاسخ" value={answer} onChange={(e) => setAnswer(e.target.value)} />
        <Button disabled={!answer.trim() || send.isPending} onClick={() => send.mutate()}>ثبت پاسخ</Button>
      </div>
      {send.error && <p role="alert" className="text-sm text-destructive">ثبت پاسخ ناموفق بود.</p>}
    </li>
  );
}

export function PendingQuestions() {
  const { data, error, isPending, refetch } = useApiQuery<Page<PendingQuestion>>("ai/pending-questions");
  if (isPending) return <LoadingState rows={2} />;
  if (error) return <ErrorState error={error} onRetry={() => void refetch()} />;
  if (!data.items.length) return <EmptyState message="پرسشی در انتظار پاسخ نیست" />;
  return <ul className="space-y-3">{data.items.map((q) => <Item key={q.id} question={q} />)}</ul>;
}
