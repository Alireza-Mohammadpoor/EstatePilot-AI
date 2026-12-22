import {
  BarChart3, BookOpen, Bot, Building2, CalendarDays, CheckSquare, Contact, Eye, Handshake, HandCoins,
  LayoutDashboard, MessagesSquare, Settings, Target, Users,
} from "lucide-react";
import { t } from "@/lib/i18n";

export const navigation = [
  { href: "/dashboard", label: t.nav.dashboard, icon: LayoutDashboard, permission: "properties:read" },
  { href: "/properties", label: t.nav.properties, icon: Building2, permission: "properties:read" },
  { href: "/clients", label: t.nav.clients, icon: Users, permission: "clients:read" },
  { href: "/leads", label: t.nav.leads, icon: Target, permission: "leads:read" },
  { href: "/crm", label: t.nav.crm, icon: Contact, permission: "crm:read" },
  { href: "/viewings", label: t.nav.viewings, icon: Eye, permission: "viewings:read" },
  { href: "/offers", label: t.nav.offers, icon: HandCoins, permission: "offers:read" },
  { href: "/deals", label: t.nav.deals, icon: Handshake, permission: "deals:read" },
  { href: "/tasks", label: t.nav.tasks, icon: CheckSquare, permission: "tasks:read" },
  { href: "/calendar", label: t.nav.calendar, icon: CalendarDays, permission: "viewings:read" },
  { href: "/conversations", label: t.nav.conversations, icon: MessagesSquare, permission: "conversations:read" },
  { href: "/analytics", label: t.nav.analytics, icon: BarChart3, permission: "analytics:read_all" },
  { href: "/ai-assistant", label: t.nav.aiAssistant, icon: Bot, permission: "ai:write" },
  { href: "/knowledge-base", label: t.nav.knowledgeBase, icon: BookOpen, permission: "knowledge:read" },
  { href: "/settings", label: t.nav.settings, icon: Settings, permission: "settings:manage" },
];
