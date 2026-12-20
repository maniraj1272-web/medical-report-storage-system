import type { Metadata } from "next";
import "./globals.css";
import { AppProviders } from "@/components/providers";

export const metadata: Metadata = {
  title: "Medical Report Storage System — One Patient. One Identity. One Connected Health History.",
  description:
    "Unified healthcare record management system with patient-controlled consent, OCR extraction, source-linked AI Health Passport, and HL7 FHIR R4 interoperability.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-screen font-sans">
        <AppProviders>{children}</AppProviders>
      </body>
    </html>
  );
}
