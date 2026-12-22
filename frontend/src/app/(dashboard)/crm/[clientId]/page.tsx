import { ClientProfile } from "@/components/crm/client-profile";

export default async function Page({ params }: { params: Promise<{ clientId: string }> }) {
  const { clientId } = await params;
  return <ClientProfile clientId={clientId} />;
}
