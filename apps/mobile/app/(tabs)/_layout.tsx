import React from "react";
import { Tabs } from "expo-router";

export default function TabsLayout() {
  return (
    <Tabs screenOptions={{ tabBarActiveTintColor: "#0d9488", headerStyle: { backgroundColor: "#0f766e" }, headerTintColor: "#fff" }}>
      <Tabs.Screen name="index" options={{ title: "Home" }} />
      <Tabs.Screen name="records" options={{ title: "Records" }} />
      <Tabs.Screen name="timeline" options={{ title: "Timeline" }} />
      <Tabs.Screen name="consents" options={{ title: "Consent" }} />
      <Tabs.Screen name="emergency" options={{ title: "SOS Card" }} />
    </Tabs>
  );
}
