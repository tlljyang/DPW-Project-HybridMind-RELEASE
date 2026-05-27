import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "HybridMind",
  description: "DPW Project - IMDB Movie Data Analysis Tool",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
