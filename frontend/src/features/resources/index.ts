export type ColumnType = "text" | "enum" | "money" | "date" | "number";

export interface Column {
  key: string;
  label: string;
  type?: ColumnType;
}

export interface Filter {
  param: string;
  label: string;
  options: string[];
}

export interface Resource {
  endpoint: string;
  columns: Column[];
  filters?: Filter[];
  searchable?: boolean;
}

export const resources = {
  properties: {
    endpoint: "properties",
    searchable: true,
    columns: [
      { key: "code", label: "کد" },
      { key: "title", label: "عنوان" },
      { key: "listing_type", label: "نوع آگهی", type: "enum" },
      { key: "property_type", label: "نوع ملک", type: "enum" },
      { key: "city", label: "شهر" },
      { key: "area_sqm", label: "متراژ", type: "number" },
      { key: "bedrooms", label: "خواب", type: "number" },
      { key: "sale_price", label: "قیمت فروش", type: "money" },
      { key: "deposit_amount", label: "رهن", type: "money" },
      { key: "monthly_rent", label: "اجاره ماهانه", type: "money" },
      { key: "status", label: "وضعیت", type: "enum" },
    ],
    filters: [
      { param: "listing_type", label: "نوع آگهی", options: ["sale", "rent"] },
      {
        param: "property_type",
        label: "نوع ملک",
        options: ["apartment", "villa", "land", "office", "shop", "old_building", "other"],
      },
      {
        param: "status",
        label: "وضعیت",
        options: ["draft", "available", "reserved", "sold", "rented", "withdrawn"],
      },
    ],
  },

  clients: {
    endpoint: "clients",
    searchable: true,
    columns: [
      { key: "full_name", label: "نام مشتری" },
      { key: "phone", label: "تلفن" },
      { key: "client_types", label: "نوع مشتری" },
      { key: "source", label: "منبع", type: "enum" },
      { key: "created_at", label: "تاریخ ثبت", type: "date" },
    ],
  },

  viewings: {
    endpoint: "viewings",
    columns: [
      { key: "scheduled_at", label: "زمان بازدید", type: "date" },
      { key: "duration_minutes", label: "مدت (دقیقه)", type: "number" },
      { key: "status", label: "وضعیت", type: "enum" },
      { key: "notes", label: "یادداشت" },
    ],
    filters: [
      {
        param: "status",
        label: "وضعیت بازدید",
        options: ["scheduled", "confirmed", "completed", "cancelled", "no_show"],
      },
    ],
  },

  offers: {
    endpoint: "offers",
    columns: [
      { key: "offered_price", label: "قیمت پیشنهادی", type: "money" },
      { key: "offered_deposit", label: "مبلغ رهن", type: "money" },
      { key: "offered_monthly_rent", label: "اجاره ماهانه", type: "money" },
      { key: "status", label: "وضعیت", type: "enum" },
      { key: "expires_at", label: "مهلت پیشنهاد", type: "date" },
      { key: "created_at", label: "تاریخ ثبت", type: "date" },
    ],
    filters: [
      {
        param: "status",
        label: "وضعیت پیشنهاد",
        options: ["draft", "submitted", "countered", "accepted", "rejected", "expired"],
      },
    ],
  },

  deals: {
    endpoint: "deals",
    columns: [
      { key: "deal_type", label: "نوع معامله", type: "enum" },
      { key: "stage", label: "مرحله", type: "enum" },
      { key: "agreed_price", label: "قیمت توافقی", type: "money" },
      { key: "agreed_deposit", label: "رهن توافقی", type: "money" },
      { key: "agreed_monthly_rent", label: "اجاره توافقی", type: "money" },
      { key: "commission_amount", label: "کمیسیون", type: "money" },
      { key: "expected_close_date", label: "تاریخ پیش‌بینی", type: "date" },
    ],
    filters: [
      {
        param: "deal_type",
        label: "نوع معامله",
        options: ["sale", "rent"],
      },
      {
        param: "stage",
        label: "مرحله",
        options: ["negotiation", "agreed", "contract_preparation", "contract_signed", "completed", "cancelled"],
      },
    ],
  },

  tasks: {
    endpoint: "tasks",
    searchable: true,
    columns: [
      { key: "title", label: "عنوان وظیفه" },
      { key: "priority", label: "اولویت", type: "enum" },
      { key: "status", label: "وضعیت", type: "enum" },
      { key: "due_at", label: "مهلت انجام", type: "date" },
    ],
    filters: [
      {
        param: "status",
        label: "وضعیت",
        options: ["todo", "in_progress", "done", "cancelled"],
      },
      {
        param: "priority",
        label: "اولویت",
        options: ["low", "medium", "high", "urgent"],
      },
    ],
  },

  conversations: {
    endpoint: "conversations",
    columns: [
      { key: "channel", label: "کانال", type: "enum" },
      { key: "status", label: "وضعیت", type: "enum" },
      { key: "ai_enabled", label: "دستیار هوشمند", type: "enum" },
      { key: "last_message_at", label: "آخرین پیام", type: "date" },
    ],
    filters: [
      {
        param: "status",
        label: "وضعیت گفتگو",
        options: ["open", "ai_handling", "escalated", "closed"],
      },
    ],
  },

  knowledge: {
    endpoint: "knowledge/documents",
    columns: [
      { key: "title", label: "عنوان" },
      { key: "source_type", label: "نوع منبع", type: "enum" },
      { key: "status", label: "وضعیت نمایه", type: "enum" },
      { key: "created_at", label: "تاریخ ثبت", type: "date" },
    ],
  },
} satisfies Record<string, Resource>;
