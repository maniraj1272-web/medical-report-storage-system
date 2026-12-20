import React, { useEffect, useState } from "react";
import { ScrollView, View, Text, StyleSheet } from "react-native";
import { mobileApiFetch } from "../../src/lib/secureApi";

export default function MobileTimelineScreen() {
  const [events, setEvents] = useState<any[]>([]);

  useEffect(() => {
    mobileApiFetch<any[]>("/records/timeline").then(setEvents).catch(() => setEvents([]));
  }, []);

  return (
    <ScrollView style={styles.page}>
      {events.map((ev) => (
        <View key={ev.id} style={styles.card}>
          <Text style={styles.date}>{ev.event_date} • {ev.event_type.replace("_", " ")}</Text>
          <Text style={styles.title}>{ev.title}</Text>
          <Text style={styles.meta}>{ev.hospital_name || "Clinic"} {ev.doctor_name ? `• ${ev.doctor_name}` : ""}</Text>
        </View>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: "#f8fafc", padding: 16 },
  card: { backgroundColor: "#fff", borderRadius: 14, padding: 14, marginBottom: 10, borderLeftWidth: 4, borderLeftColor: "#0d9488", borderWidth: 1, borderColor: "#e2e8f0" },
  date: { fontSize: 11, fontWeight: "700", color: "#0f766e", textTransform: "uppercase" },
  title: { fontSize: 15, fontWeight: "700", color: "#0f172a", marginTop: 4 },
  meta: { fontSize: 12, color: "#64748b", marginTop: 3 },
});
