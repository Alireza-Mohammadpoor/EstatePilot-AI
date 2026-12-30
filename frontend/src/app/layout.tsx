// import "@fontsource-variable/vazirmatn";
// import type { Metadata } from "next";
// import { direction, locale, t } from "@/lib/i18n";
// import "./globals.css";
// import { Providers } from "./providers";

// export const metadata: Metadata = { title: t.appName, robots: { index: false, follow: false } };

// export default function RootLayout({ children }: { children: React.ReactNode }) {
//   return (
//     <html lang={locale} dir={direction}>
//       <body>
//         <Providers>{children}</Providers>
//       </body>
//     </html>
//   );
// }




import "@fontsource-variable/vazirmatn";
import type { Metadata } from "next";
import { direction, locale, t } from "@/lib/i18n";
import "./globals.css";
import { Providers } from "./providers";

export const metadata: Metadata = {
  title: t.appName,
  robots: { index: false, follow: false },
};

const themeScript = `
(function () {
  try {
    var savedTheme = localStorage.getItem("estatepilot-theme");
    var prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    var isDark = savedTheme ? savedTheme === "dark" : prefersDark;

    document.documentElement.classList.toggle("dark", isDark);
    document.documentElement.style.colorScheme = isDark ? "dark" : "light";
  } catch (error) {
    document.documentElement.classList.remove("dark");
    document.documentElement.style.colorScheme = "light";
  }
})();
`;

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang={locale} dir={direction} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
