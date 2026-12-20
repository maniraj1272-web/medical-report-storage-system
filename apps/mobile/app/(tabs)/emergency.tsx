import React, { useEffect, useState } from "react";
import { View, Text, StyleSheet } from "react-native";
import { getCachedEmergencyProfile } from "../../src/lib/secureApi";

/** Minimal offline-available Emergency Medical Profile (never caches full records). */
export default function EmergencyOfflineScreen() {
  const [profile, setProfile] = useState<any>(null);

  useEffect(() => {
    getCachedEmergencyProfile().then(setProfile);
  }, []);

  return (
    <View style={styles.container}>
      <View style={styles.card}>
        <Text style={styles.badge}>OFFLINE EMERGENCY PROFILE</Text>
        <Text style={styles.name}>{profile?.patient_name || "No cached profile yet"}</Text>
        <Text style={styles.meta}>Medical ID: {profile?.medical_id || "—"}</Text>
        <Text style={styles.blood}>Blood Group: {profile?.blood_group || "—"}</Text>
        <Text style={styles.label}>Allergies: {(profile?.allergies || []).join(", ") || "None shared"}</Text>
        <Text style={styles.label}>Conditions: {(profile?.conditions || []).join(", ") || "None shared"}</Text>
        <Text style={styles.label}>Emergency Contact: {profile?.emergency_contact_phone || "—"}</Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: 20, justifyContent: "center", backgroundColor: "#fff1f2" },
  card: { backgroundColor: "#fff", borderRadius: 20, padding: 22, borderWidth: 2, borderColor: "#fecdd3" },
  badge: { fontSize: 11, fontWeight: "800", color: "#be123c", letterSpacing: 1 },
  name: { fontSize: 24, fontWeight: "800", color: "#0f172a", marginTop: 6 },
  meta: { fontSize: 13, color: "#64748b", marginTop: 2 },
  blood: { fontSize: 18, fontWeight: "800", color: "#e11d48", marginVertical: 12 },
  label: { fontSize: 14, color: "#334155", marginBottom: 6 },
});
