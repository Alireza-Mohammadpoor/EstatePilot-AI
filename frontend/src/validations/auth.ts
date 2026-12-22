import { z } from "zod";

export const loginSchema = z.object({
  email: z.email("ایمیل معتبر وارد کنید"),
  password: z.string().min(1, "گذرواژه را وارد کنید").max(72, "گذرواژه بیش از حد طولانی است"),
});
export type LoginValues = z.infer<typeof loginSchema>;
