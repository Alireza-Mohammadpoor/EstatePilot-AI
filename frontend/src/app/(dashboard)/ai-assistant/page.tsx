import { AssistantPanel } from "@/components/ai/assistant-panel";
import { PendingQuestions } from "@/components/ai/pending-questions";
import { PageHeader } from "@/components/shared/page-header";
import { t } from "@/lib/i18n";

export default function Page() {
  return (
    <div className="max-w-3xl space-y-6">
      <PageHeader title={t.nav.aiAssistant} description="پاسخ‌ها را پیش از استفاده بررسی کنید." />
      <AssistantPanel />
      <section>
        <h2 className="mb-3 font-semibold">پرسش‌های منتظر تأیید مدیر</h2>
        <PendingQuestions />
      </section>
    </div>
  );
}
