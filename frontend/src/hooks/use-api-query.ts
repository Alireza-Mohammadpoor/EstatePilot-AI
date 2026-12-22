"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api/client";

export function useApiQuery<T>(path: string) {
  return useQuery({ queryKey: [path], queryFn: () => api<T>(path) });
}
