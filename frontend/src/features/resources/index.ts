/** Declarative list-screen configuration, one entry per backend resource. */
export type ColumnType = "text" | "enum" | "money" | "date" | "number";
export interface Column { key: string; label: string; type?: ColumnType }
export interface Filter { param: string; label: string; options: string[] }
export interface Resource { endpoint: string; columns: Column[]; filters?: Filter[]; searchable?: boolean }

export const resources = {
  properties: {
    endpoint: "properties",
    columns: [
      { key: "code", label: "کد" }, { key: "title", label: "عنوان" }, { key: "listing_type", label: "نوع آگهی", type: "enum" },
      { key: "city", label: "شهر" }, { key: "sale_price", label: "قیمت فروش", type: "money" },
      { key: "deposit_amount", label: "رهن", type: "money" }, { key: "monthly_rent", label: "اجاره", type: "money" },
      { key: "status", label: "وضعیت", type: "enum" },
    ],
    filters: [
      { param: "listing_type", label: "نوع آگهی", options: ["sale", "rent"] },
      { param: "status", label: "وضعیت", options: ["draft", "available", "reserved", "sold", "rented", "withdrawn"] },
    ],
  },
  clients: {
    endpoint: "clients", searchable: true,
    columns: [
      { key: "full_name", label: "نام" }, { key: "phone", label: "تلفن" }, { key: "source", label: "منبع", type: "enum" },
      { key: "created_at", label: "تاریخ ثبت", type: "date" },
    ],
  },
  viewings: {
    endpoint: "viewings",
    columns: [
      { key: "scheduled_at", label: "زمان بازدید", type: "date" }, { key: "duration_minutes", label: "مدت (دقیقه)", type: "number" },
      { key: "status", label: "وضعیت", type: "enum" }, { key: "notes", label: "یادداشت" },
    ],
  },
  offers: {
    endpoint: "offers",
    columns: [
      { key: "offered_price", label: "مبلغ", type: "money" }, { key: "offered_deposit", label: "رهن", type: "money" },
      { key: "offered_monthly_rent", label: "اجاره", type: "money" }, { key: "status", label: "وضعیت", type: "enum" },
      { key: "created_at", label: "تاریخ", type: "date" },
    ],
  },
  deals: {
    endpoint: "deals",
    columns: [
      { key: "deal_type", label: "نوع", type: "enum" }, { key: "stage", label: "مرحله", type: "enum" },
      { key: "agreed_price", label: "مبلغ توافقی", type: "money" }, { key: "commission_amount", label: "کمیسیون", type: "money" },
      { key: "expected_close_date", label: "تاریخ پیش‌بینی", type: "date" },
    ],
  },
  tasks: {
    endpoint: "tasks", searchable: true,
    columns: [
      { key: "title", label: "عنوان" }, { key: "priority", label: "اولویت", type: "enum" },
      { key: "status", label: "وضعیت", type: "enum" }, { key: "due_at", label: "مهلت", type: "date" },
    ],
    filters: [{ param: "status", label: "وضعیت", options: ["todo", "in_progress", "done", "cancelled"] }],
  },
  conversations: {
    endpoint: "conversations",
    columns: [
      { key: "channel", label: "کانال", type: "enum" }, { key: "status", label: "وضعیت", type: "enum" },
      { key: "last_message_at", label: "آخرین پیام", type: "date" },
    ],
  },
  knowledge: {
    endpoint: "knowledge/documents",
    columns: [
      { key: "title", label: "عنوان" }, { key: "source_type", label: "نوع", type: "enum" },
      { key: "status", label: "وضعیت نمایه", type: "enum" }, { key: "created_at", label: "تاریخ", type: "date" },
    ],
  },
} satisfies Record<string, Resource>;
