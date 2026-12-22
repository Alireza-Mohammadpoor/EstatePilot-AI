import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { Table, Td, Th } from "@/components/ui/table";
import type { Column } from "@/features/resources";
import { enumLabel } from "@/lib/i18n";
import { formatDate, formatMoney, formatNumber } from "@/lib/utils/format";
import type { Row } from "@/types/api";

function cell(row: Row, { key, type = "text" }: Column) {
  const value = row[key] as string | number | null | undefined;
  if (value == null || value === "") return "—";
  if (type === "enum") return <Badge>{enumLabel(String(value))}</Badge>;
  if (type === "money") return formatMoney(String(value), row.currency as string | undefined);
  if (type === "date") return formatDate(String(value));
  if (type === "number") return formatNumber(Number(value));
  return String(value);
}

export function DataTable({ columns, rows, rowHref }: { columns: Column[]; rows: Row[]; rowHref?: (row: Row) => string }) {
  return (
    <Table>
      <thead>
        <tr>{columns.map((c) => <Th key={c.key}>{c.label}</Th>)}</tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.id} className="hover:bg-muted/50">
            {columns.map((column, i) => (
              <Td key={column.key}>
                {i === 0 && rowHref ? (
                  <Link className="font-medium text-primary underline-offset-4 hover:underline" href={rowHref(row)}>{cell(row, column)}</Link>
                ) : cell(row, column)}
              </Td>
            ))}
          </tr>
        ))}
      </tbody>
    </Table>
  );
}
