// "use client";

// import { LogOut, Menu, X } from "lucide-react";
// import { useState } from "react";
// import { Button } from "@/components/ui/button";
// import { useCurrentUser } from "@/hooks/use-current-user";
// import { t } from "@/lib/i18n";
// import { SidebarNav } from "./sidebar-nav";

// export function AppShell({ children }: { children: React.ReactNode }) {
//   const [open, setOpen] = useState(false);
//   const { data: me } = useCurrentUser();

//   async function logout() {
//     await fetch("/api/auth/logout", { method: "POST" });
//     window.location.assign("/login"); // full reload also clears cached queries
//   }

//   return (
//     <div className="min-h-screen md:grid md:grid-cols-[15rem_minmax(0,1fr)]">
//       <aside className="sticky top-0 hidden h-screen md:block"><SidebarNav /></aside>
//       {open && (
//         <div className="fixed inset-0 z-40 flex md:hidden">
//           <div className="w-64"><SidebarNav onNavigate={() => setOpen(false)} /></div>
//           <button className="flex-1 bg-black/40" aria-label={t.actions.closeMenu} onClick={() => setOpen(false)}>
//             <X className="m-4 h-6 w-6 text-white" />
//           </button>
//         </div>
//       )}
//       <div>
//         <header className="flex h-14 items-center justify-between border-b bg-card px-4">
//           <Button className="md:hidden" variant="ghost" size="icon" aria-label={t.actions.openMenu} onClick={() => setOpen(true)}>
//             <Menu className="h-5 w-5" />
//           </Button>
//           <span className="ms-auto text-sm">{me?.full_name}</span>
//           <Button variant="ghost" size="sm" className="ms-3" onClick={() => void logout()}>
//             <LogOut className="h-4 w-4" />{t.actions.logout}
//           </Button>
//         </header>
//         <main className="p-4 md:p-6">{children}</main>
//       </div>
//     </div>
//   );
// }











"use client";

import { LogOut, Menu, Moon, Sun, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { useCurrentUser } from "@/hooks/use-current-user";
import { t } from "@/lib/i18n";
import { SidebarNav } from "./sidebar-nav";

type Theme = "light" | "dark";

export function AppShell({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = useState(false);
  const [theme, setTheme] = useState<Theme>("light");
  const [mounted, setMounted] = useState(false);
  const { data: me } = useCurrentUser();

  useEffect(() => {
    const currentTheme = document.documentElement.classList.contains("dark")
      ? "dark"
      : "light";

    setTheme(currentTheme);
    setMounted(true);
  }, []);

  function toggleTheme() {
    const nextTheme: Theme = theme === "dark" ? "light" : "dark";

    document.documentElement.classList.toggle(
      "dark",
      nextTheme === "dark",
    );

    document.documentElement.style.colorScheme = nextTheme;

    try {
      localStorage.setItem("estatepilot-theme", nextTheme);
    } catch {
      // Theme still works for the current session.
    }

    setTheme(nextTheme);
  }

  async function logout() {
    await fetch("/api/auth/logout", { method: "POST" });
    window.location.assign("/login");
  }

  return (
    <div className="min-h-screen bg-background text-foreground transition-colors md:grid md:grid-cols-[15rem_minmax(0,1fr)]">
      <aside className="sticky top-0 hidden h-screen md:block">
        <SidebarNav />
      </aside>

      {open && (
        <div className="fixed inset-0 z-40 flex md:hidden">
          <div className="w-64">
            <SidebarNav onNavigate={() => setOpen(false)} />
          </div>

          <button
            className="flex-1 bg-black/40"
            aria-label={t.actions.closeMenu}
            onClick={() => setOpen(false)}
          >
            <X className="m-4 h-6 w-6 text-white" />
          </button>
        </div>
      )}

      <div className="min-w-0">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-border bg-card px-4 text-card-foreground">
          <Button
            className="md:hidden"
            variant="ghost"
            size="icon"
            aria-label={t.actions.openMenu}
            onClick={() => setOpen(true)}
          >
            <Menu className="h-5 w-5" />
          </Button>

          <span className="ms-auto truncate text-sm font-medium">
            {me?.full_name}
          </span>

          <Button
            variant="ghost"
            size="icon"
            className="ms-3"
            onClick={toggleTheme}
            disabled={!mounted}
            aria-label={
              theme === "dark"
                ? "فعال کردن حالت روشن"
                : "فعال کردن حالت تاریک"
            }
            title={
              theme === "dark"
                ? "حالت روشن"
                : "حالت تاریک"
            }
          >
            {mounted && theme === "dark" ? (
              <Sun className="h-5 w-5" />
            ) : (
              <Moon className="h-5 w-5" />
            )}
          </Button>

          <Button
            variant="ghost"
            size="sm"
            className="ms-2"
            onClick={() => void logout()}
          >
            <LogOut className="h-4 w-4" />
            {t.actions.logout}
          </Button>
        </header>

        <main className="p-4 md:p-6">{children}</main>
      </div>
    </div>
  );
}
