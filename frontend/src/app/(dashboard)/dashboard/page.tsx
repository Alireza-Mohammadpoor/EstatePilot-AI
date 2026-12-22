import { SummaryCards } from "@/components/dashboard/summary-cards";
import { PageHeader } from "@/components/shared/page-header";
import { t } from "@/lib/i18n";

export default function Page() {
  return (
    <>
      <PageHeader title={t.nav.dashboard} />
      <SummaryCards />
    </>
  );
}
