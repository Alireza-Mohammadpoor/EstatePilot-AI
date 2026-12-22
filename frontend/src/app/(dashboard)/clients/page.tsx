"use client";

import { ResourceList } from "@/components/shared/resource-list";
import { resources } from "@/features/resources";
import { t } from "@/lib/i18n";

export default function Page() {
  return <ResourceList title={t.nav.clients} resource={resources.clients} rowHref={(row) => `/crm/${row.id}`} />;
}
