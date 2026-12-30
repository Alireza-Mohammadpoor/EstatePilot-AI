/** All UI copy. To add English, create en.ts typed as `Messages` and select it in ./index.ts. */
export const fa = {
  appName: "املاک‌یار",
  nav: {
    dashboard: "پیشخوان", properties: "ملک‌ها", clients: "مشتریان", leads: "سرنخ‌ها", crm: "ارتباط با مشتری",
    viewings: "بازدیدها", offers: "پیشنهادها", deals: "معاملات", tasks: "وظایف", calendar: "تقویم",
    conversations: "گفتگوها", analytics: "تحلیل‌ها", aiAssistant: "دستیار هوشمند",
    knowledgeBase: "پایگاه دانش", settings: "تنظیمات",
  },
  states: {
    loadError: "دریافت اطلاعات ناموفق بود", retry: "تلاش دوباره", empty: "هنوز موردی ثبت نشده است",
    forbidden: "شما به این بخش دسترسی ندارید",
  },
  actions: { logout: "خروج", login: "ورود", previous: "قبلی", next: "بعدی", openMenu: "باز کردن منو", closeMenu: "بستن منو" },
  enums: {
    sale: "فروش", rent: "رهن و اجاره", apartment: "آپارتمان", villa: "ویلا", land: "زمین", office: "اداری",
    shop: "مغازه", old_building: "کلنگی", other: "سایر", draft: "پیش‌نویس", available: "موجود",
    reserved: "رزرو شده", sold: "فروخته شده", rented: "اجاره رفته", withdrawn: "منصرف شده",
    buyer: "خریدار", seller: "فروشنده", tenant: "مستأجر", landlord: "موجر",
    new: "جدید", contacted: "تماس گرفته شد", qualified: "واجد شرایط", viewing_scheduled: "بازدید تنظیم شد",
    negotiation: "مذاکره", won: "موفق", lost: "ناموفق", scheduled: "زمان‌بندی شده", confirmed: "تأیید شده",
    completed: "انجام شده", cancelled: "لغو شده", no_show: "عدم حضور", submitted: "ارسال شده",
    countered: "پیشنهاد متقابل", accepted: "پذیرفته", rejected: "رد شده", expired: "منقضی",
    agreed: "توافق شده", contract_preparation: "تنظیم قرارداد", contract_signed: "قرارداد امضا شده",
    todo: "انجام نشده", in_progress: "در حال انجام", done: "تمام شده", low: "کم", medium: "متوسط", high: "زیاد",
    urgent: "فوری", telegram: "تلگرام", open: "باز", ai_handling: "در دست دستیار", escalated: "ارجاع شده",
    closed: "بسته", faq: "پرسش متداول", policy: "آیین‌نامه", property_description: "توضیح ملک", guide: "راهنما",
    pending: "در انتظار نمایه‌سازی", indexed: "نمایه شده", failed: "ناموفق",
    note: "یادداشت", call: "تماس", message: "پیام", meeting: "جلسه", viewing: "بازدید", email: "ایمیل",
    status_change: "تغییر وضعیت", ai_summary: "خلاصه هوشمند", system: "سیستم",
    in_app: "داخل سامانه",
    active: "فعال",
    inactive: "غیرفعال",
  } as Record<string, string>,
};

export type Messages = typeof fa;
