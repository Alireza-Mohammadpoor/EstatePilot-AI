import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { Table, Td, Th } from "@/components/ui/table";
import type { Column } from "@/features/resources";
import { enumLabel } from "@/lib/i18n";
import { formatDate, formatMoney, formatNumber } from "@/lib/utils/format";
import type { Row } from "@/types/api";

function statusClass(value: string) {
  const positive = ["available", "completed", "done", "accepted", "won", "confirmed", "indexed", "sold", "rented"];
  const negative = ["cancelled", "rejected", "failed", "lost", "withdrawn"];
  const warning = ["pending", "draft", "todo", "scheduled", "negotiation", "in_progress", "countered"];
  const info = ["open", "ai_handling", "escalated", "reserved"];

  if (positive.includes(value)) return "bg-emerald-100 text-emerald-800";
  if (negative.includes(value)) return "bg-rose-100 text-rose-800";
  if (warning.includes(value)) return "bg-amber-100 text-amber-800";
  if (info.includes(value)) return "bg-sky-100 text-sky-800";

  return "bg-secondary text-secondary-foreground";
}

function cell(row: Row, column: Column) {
  const { key, type = "text" } = column;
  const value = row[key];

  if (value == null || value === "") return "—";

  if (type === "enum") {
    const raw = String(value);

    return (
      <Badge className={statusClass(raw)}>
        {enumLabel(raw)}
      </Badge>
    );
  }

  if (type === "money") {
    return formatMoney(
      String(value),
      typeof row.currency === "string" ? row.currency : undefined,
    );
  }

  if (type === "date") return formatDate(String(value));

  if (type === "number") {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? formatNumber(parsed) : "—";
  }

  if (Array.isArray(value)) {
    return value.map((item) => enumLabel(String(item))).join("، ");
  }

  if (typeof value === "boolean") {
    return value ? "فعال" : "غیرفعال";
  }

  return String(value);
}

export function DataTable({
  columns,
  rows,
  rowHref,
}: {
  columns: Column[];
  rows: Row[];
  rowHref?: (row: Row) => string;
}) {
  return (
    <Table>
      <thead>
        <tr>
          {columns.map((column) => (
            <Th key={column.key}>{column.label}</Th>
          ))}
        </tr>
      </thead>

      <tbody>
        {rows.map((row) => (
          <tr
            key={row.id}
            className="transition-colors hover:bg-muted/50"
          >
            {columns.map((column, index) => (
              <Td key={column.key}>
                {index === 0 && rowHref ? (
                  <Link
                    className="font-medium text-primary underline-offset-4 hover:underline"
                    href={rowHref(row)}
                  >
                    {cell(row, column)}
                  </Link>
                ) : (
                  cell(row, column)
                )}
              </Td>
            ))}
          </tr>
        ))}
      </tbody>
    </Table>
  );
}
