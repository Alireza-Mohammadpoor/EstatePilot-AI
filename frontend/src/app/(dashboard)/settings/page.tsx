import { PlannedModule } from "@/components/shared/planned-module";
import { t } from "@/lib/i18n";

export default function Page() {
  return <PlannedModule title={t.nav.settings} planned={["مدیریت کاربران و نقش‌ها", "تنظیمات تلگرام و n8n"]} />;
}
