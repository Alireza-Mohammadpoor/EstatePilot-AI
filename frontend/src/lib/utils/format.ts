/** Persian number formatting and Jalali dates. */
const number = new Intl.NumberFormat("fa-IR");

const date = new Intl.DateTimeFormat("fa-IR-u-ca-persian", {
  dateStyle: "medium",
  timeZone: "Asia/Tehran",
});

export const formatNumber = (value: number) => {
  if (!Number.isFinite(value)) return "—";
  return number.format(value);
};

/** Handles decimal strings without converting large monetary values to floating point. */
export function formatMoney(
  value: string | number | null | undefined,
  currency = "IRT",
) {
  if (value == null || value === "") return "—";

  const normalized = String(value).trim();

  if (!/^-?\d+(?:\.\d+)?$/.test(normalized)) return "—";

  try {
    const whole = BigInt(normalized.split(".")[0]);
    const unit =
      currency === "IRT" ? "تومان" :
      currency === "IRR" ? "ریال" :
      currency;

    return `${number.format(whole)} ${unit}`;
  } catch {
    return "—";
  }
}

export function formatDate(value: string | null | undefined) {
  if (!value) return "—";

  const parsed = new Date(value);

  if (Number.isNaN(parsed.getTime())) return "—";

  return date.format(parsed);
}
