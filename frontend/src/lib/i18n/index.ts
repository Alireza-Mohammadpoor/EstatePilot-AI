import { fa, type Messages } from "./fa";

export const locale = "fa";
export const direction = "rtl";
export const t: Messages = fa;
export const enumLabel = (value: string | null | undefined) => (value ? (t.enums[value] ?? value) : "—");
