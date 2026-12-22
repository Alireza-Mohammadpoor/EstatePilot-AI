import * as React from "react";
import { cn } from "@/lib/utils/cn";

type Div = React.HTMLAttributes<HTMLDivElement>;

export const Card = ({ className, ...p }: Div) => <div className={cn("rounded-lg border bg-card", className)} {...p} />;
export const CardHeader = ({ className, ...p }: Div) => <div className={cn("p-4 pb-2", className)} {...p} />;
export const CardTitle = ({ className, ...p }: Div) => <h2 className={cn("font-semibold", className)} {...p} />;
export const CardContent = ({ className, ...p }: Div) => <div className={cn("p-4 pt-2", className)} {...p} />;
