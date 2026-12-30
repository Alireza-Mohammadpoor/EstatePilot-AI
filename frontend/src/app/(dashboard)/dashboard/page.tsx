// import { SummaryCards } from "@/components/dashboard/summary-cards";
// import { PageHeader } from "@/components/shared/page-header";
// import { t } from "@/lib/i18n";

// export default function Page() {
//   return (
//     <>
//       <PageHeader title={t.nav.dashboard} />
//       <SummaryCards />
//     </>
//   );
// }





import { SummaryCards } from "@/components/dashboard/summary-cards";
import { PageHeader } from "@/components/shared/page-header";

export default function Page() {
  return (
    <div className="mx-auto max-w-[1600px] space-y-8">
      <PageHeader
        title="پیشخوان مدیریت"
        description="به مرکز مدیریت هوشمند دفتر املاک خود خوش آمدید."
      />

      <SummaryCards />
    </div>
  );
}
