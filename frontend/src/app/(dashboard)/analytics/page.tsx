import { PlannedModule } from "@/components/shared/planned-module";
import { t } from "@/lib/i18n";

export default function Page() {
  return <PlannedModule title={t.nav.analytics} planned={["قیف تبدیل سرنخ‌ها", "عملکرد مشاوران", "روندهای عملیاتی"]} />;
}
