/** Persian digits and Jalali dates via the built-in Intl API. */
const number = new Intl.NumberFormat("fa-IR");
const date = new Intl.DateTimeFormat("fa-IR-u-ca-persian", { dateStyle: "medium", timeZone: "Asia/Tehran" });

export const formatNumber = (value: number) => number.format(value);

/** Money arrives as a decimal string; BigInt avoids float rounding on large Toman amounts. */
export function formatMoney(value: string | null | undefined, currency = "IRT") {
  if (value == null) return "—";
  const whole = BigInt(value.split(".")[0] ?? "0");
  return `${number.format(whole)} ${currency === "IRT" ? "تومان" : "ریال"}`;
}

export const formatDate = (value: string | null | undefined) => (value ? date.format(new Date(value)) : "—");
