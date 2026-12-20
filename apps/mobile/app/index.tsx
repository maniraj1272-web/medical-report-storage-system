import React, { useEffect, useState } from "react";
import { ActivityIndicator, View } from "react-native";
import { Redirect } from "expo-router";
import { getAccessToken } from "../src/lib/secureApi";

export default function IndexGate() {
  const [target, setTarget] = useState<"/(tabs)" | "/(auth)/login" | null>(null);

  useEffect(() => {
    getAccessToken()
      .then((tok) => setTarget(tok ? "/(tabs)" : "/(auth)/login"))
      .catch(() => setTarget("/(auth)/login"));
  }, []);

  if (!target) {
    return (
      <View style={{ flex: 1, justifyContent: "center", alignItems: "center", backgroundColor: "#f8fafc" }}>
        <ActivityIndicator size="large" color="#0d9488" />
      </View>
    );
  }
  return <Redirect href={target} />;
}
