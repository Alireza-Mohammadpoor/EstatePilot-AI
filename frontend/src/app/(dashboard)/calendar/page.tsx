import { PlannedModule } from "@/components/shared/planned-module";
import { t } from "@/lib/i18n";

export default function Page() {
  return <PlannedModule title={t.nav.calendar} planned={["تقویم شمسی بازدیدها و وظایف", "بررسی تداخل زمان‌بندی"]} />;
}
