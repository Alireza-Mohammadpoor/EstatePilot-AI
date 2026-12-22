import * as React from "react";
import { cn } from "@/lib/utils/cn";

export const Table = (p: React.TableHTMLAttributes<HTMLTableElement>) => (
  <div className="overflow-x-auto rounded-lg border bg-card">
    <table className="w-full text-sm" {...p} />
  </div>
);
export const Th = ({ className, ...p }: React.ThHTMLAttributes<HTMLTableCellElement>) => (
  <th className={cn("whitespace-nowrap border-b bg-muted px-4 py-2 text-start font-medium", className)} {...p} />
);
export const Td = ({ className, ...p }: React.TdHTMLAttributes<HTMLTableCellElement>) => (
  <td className={cn("whitespace-nowrap border-b px-4 py-3", className)} {...p} />
);
