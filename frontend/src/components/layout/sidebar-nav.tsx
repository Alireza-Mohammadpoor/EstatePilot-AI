"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { navigation } from "@/config/navigation";
import { useCurrentUser } from "@/hooks/use-current-user";
import { can } from "@/lib/auth/permissions";
import { t } from "@/lib/i18n";
import { cn } from "@/lib/utils/cn";

export function SidebarNav({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  const { data: me } = useCurrentUser();
  return (
    <nav className="flex h-full flex-col gap-1 overflow-y-auto bg-sidebar p-3 text-sidebar-foreground">
      <p className="px-3 py-3 text-xl font-extrabold text-white">{t.appName}</p>
      {navigation.filter((item) => can(me, item.permission)).map(({ href, label, icon: Icon }) => {
        const active = pathname === href || pathname.startsWith(`${href}/`);
        return (
          <Link key={href} href={href} onClick={onNavigate} aria-current={active ? "page" : undefined}
            className={cn("flex items-center gap-3 rounded-md border-s-4 border-transparent px-3 py-2 text-sm hover:bg-white/10",
              active && "border-accent bg-white/10 text-white")}>
            <Icon className="h-4 w-4" />
            {label}
          </Link>
        );
      })}
    </nav>
  );
}
