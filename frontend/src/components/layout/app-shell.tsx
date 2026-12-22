"use client";

import { LogOut, Menu, X } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { useCurrentUser } from "@/hooks/use-current-user";
import { t } from "@/lib/i18n";
import { SidebarNav } from "./sidebar-nav";

export function AppShell({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = useState(false);
  const { data: me } = useCurrentUser();

  async function logout() {
    await fetch("/api/auth/logout", { method: "POST" });
    window.location.assign("/login"); // full reload also clears cached queries
  }

  return (
    <div className="min-h-screen md:grid md:grid-cols-[15rem_minmax(0,1fr)]">
      <aside className="sticky top-0 hidden h-screen md:block"><SidebarNav /></aside>
      {open && (
        <div className="fixed inset-0 z-40 flex md:hidden">
          <div className="w-64"><SidebarNav onNavigate={() => setOpen(false)} /></div>
          <button className="flex-1 bg-black/40" aria-label={t.actions.closeMenu} onClick={() => setOpen(false)}>
            <X className="m-4 h-6 w-6 text-white" />
          </button>
        </div>
      )}
      <div>
        <header className="flex h-14 items-center justify-between border-b bg-card px-4">
          <Button className="md:hidden" variant="ghost" size="icon" aria-label={t.actions.openMenu} onClick={() => setOpen(true)}>
            <Menu className="h-5 w-5" />
          </Button>
          <span className="ms-auto text-sm">{me?.full_name}</span>
          <Button variant="ghost" size="sm" className="ms-3" onClick={() => void logout()}>
            <LogOut className="h-4 w-4" />{t.actions.logout}
          </Button>
        </header>
        <main className="p-4 md:p-6">{children}</main>
      </div>
    </div>
  );
}
