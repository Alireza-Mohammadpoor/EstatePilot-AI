import { cn } from "@/lib/utils/cn";

export function Badge({ className, ...props }: React.HTMLAttributes<HTMLSpanElement>) {
  return <span className={cn("inline-block rounded-full bg-secondary px-2.5 py-0.5 text-xs", className)} {...props} />;
}
