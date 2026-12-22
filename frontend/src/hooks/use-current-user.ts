"use client";

import { useApiQuery } from "./use-api-query";
import type { Me } from "@/types/api";

export const useCurrentUser = () => useApiQuery<Me>("auth/me");
