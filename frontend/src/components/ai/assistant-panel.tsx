"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { api, ApiError } from "@/lib/api/client";
import type { AgentResult } from "@/types/api";

export function AssistantPanel() {
  const [message, setMessage] = useState("");
  const queryClient = useQueryClient();
  const run = useMutation({
    mutationFn: () => api<AgentResult>("ai/agents/manager_assistant/run", { method: "POST", body: JSON.stringify({ message }) }),
    onSuccess: () => queryClient.invalidateQueries(),
  });
  return (
    <Card>
      <CardContent className="space-y-3 p-4">
        <textarea className="min-h-28 w-full rounded-md border border-input p-3 text-sm focus-visible:ring-2 focus-visible:ring-ring"
          aria-label="پرسش" placeholder="پرسش خود را بنویسید" maxLength={4000} value={message} onChange={(e) => setMessage(e.target.value)} />
        <Button disabled={!message.trim() || run.isPending} onClick={() => run.mutate()}>
          {run.isPending ? "در حال پاسخ…" : "ارسال پرسش"}
        </Button>
        {run.error && (
          <p role="alert" className="text-sm text-destructive">
            {run.error instanceof ApiError && run.error.status === 503 ? "ارائه‌دهنده هوش مصنوعی پیکربندی نشده است." : "دریافت پاسخ ناموفق بود."}
          </p>
        )}
        {run.data && <p className="whitespace-pre-wrap text-sm">{run.data.answer ?? "پاسخ مطمئنی پیدا نشد؛ پرسش برای مدیر ثبت شد."}</p>}
      </CardContent>
    </Card>
  );
}
