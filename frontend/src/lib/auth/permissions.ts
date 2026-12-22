import type { Me } from "@/types/api";

/** UI convenience only; the backend enforces permissions on every request. */
export const can = (me: Me | undefined, permission: string) => !!me?.permissions.includes(permission);
