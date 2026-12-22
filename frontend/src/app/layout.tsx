import "@fontsource-variable/vazirmatn";
import type { Metadata } from "next";
import { direction, locale, t } from "@/lib/i18n";
import "./globals.css";
import { Providers } from "./providers";

export const metadata: Metadata = { title: t.appName, robots: { index: false, follow: false } };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang={locale} dir={direction}>
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
