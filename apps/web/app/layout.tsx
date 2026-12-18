import type { Metadata } from "next";
import "./globals.css";
import "./terminal.css";
import "./workspace.css";
export const metadata: Metadata = { title: "AEGIS — Financial intelligence", description: "An evidence-led research and execution workspace.", icons: { icon: "/aegis-icon.svg" } };
export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="en"><body>{children}</body></html>;
}
