export type MobileLocale = "en" | "hi" | "te";

export const mobileStrings: Record<MobileLocale, Record<string, string>> = {
  en: {
    home: "Home",
    records: "Records",
    timeline: "Timeline",
    consents: "Consent",
    emergency: "SOS Card",
  },
  hi: {
    home: "होम",
    records: "रिकॉर्ड",
    timeline: "टाइमलाइन",
    consents: "सहमति",
    emergency: "आपातकालीन",
  },
  te: {
    home: "హోమ్",
    records: "రికార్డులు",
    timeline: "టైమ్‌లైన్",
    consents: "సమ్మతి",
    emergency: "అత్యవసర",
  },
};
