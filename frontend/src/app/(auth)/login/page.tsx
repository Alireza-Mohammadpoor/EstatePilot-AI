import { LoginForm } from "@/features/auth/login-form";
import { t } from "@/lib/i18n";

export default function LoginPage() {
  return (
    <main className="grid min-h-screen place-items-center bg-sidebar p-4">
      <div className="w-full max-w-sm rounded-lg border-t-4 border-accent bg-card p-6">
        <h1 className="mb-1 text-2xl font-extrabold">{t.appName}</h1>
        <p className="mb-6 text-sm text-muted-foreground">ورود کارکنان آژانس</p>
        <LoginForm />
      </div>
    </main>
  );
}
