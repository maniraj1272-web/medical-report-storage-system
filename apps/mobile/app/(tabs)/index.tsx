import React, { useEffect, useState } from "react";
import { ScrollView, View, Text, StyleSheet, RefreshControl } from "react-native";
import { mobileApiFetch, cacheMinimalEmergencyProfile } from "../../src/lib/secureApi";

export default function MobileHomeScreen() {
  const [dashboard, setDashboard] = useState<any>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = async () => {
    setRefreshing(true);
    try {
      const data = await mobileApiFetch("/patients/me/dashboard");
      setDashboard(data);
      const em = await mobileApiFetch("/emergency/profile");
      if (em?.profile) await cacheMinimalEmergencyProfile(em.profile);
    } finally {
      setRefreshing(false);
    }
  };

  useEffect(() => { load(); }, []);

  return (
    <ScrollView
      style={styles.page}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={load} />}
    >
      <View style={styles.hero}>
        <Text style={styles.medicalId}>{dashboard?.patient?.medical_id || "Loading..."}</Text>
        <Text style={styles.name}>{dashboard?.patient?.full_name || "Patient Profile"}</Text>
        <Text style={styles.meta}>Blood Group: {dashboard?.patient?.blood_group || "—"}</Text>
      </View>

      <View style={styles.grid}>
        <View style={styles.card}>
          <Text style={styles.kpi}>{dashboard?.stats?.total_documents ?? 0}</Text>
          <Text style={styles.label}>Documents</Text>
        </View>
        <View style={styles.card}>
          <Text style={styles.kpi}>{dashboard?.stats?.active_medications ?? 0}</Text>
          <Text style={styles.label}>Medications</Text>
        </View>
        <View style={styles.card}>
          <Text style={styles.kpi}>{dashboard?.stats?.pending_consent_requests ?? 0}</Text>
          <Text style={styles.label}>Consent Requests</Text>
        </View>
      </View>

      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Recent Lab Results</Text>
        {(dashboard?.recent_labs || []).slice(0, 4).map((l: any) => (
          <View key={l.id} style={styles.row}>
            <Text style={styles.rowTitle}>{l.test_name}</Text>
            <Text style={styles.rowVal}>{l.value} {l.unit}</Text>
          </View>
        ))}
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: "#f8fafc", padding: 16 },
  hero: { backgroundColor: "#0f766e", borderRadius: 20, padding: 20, marginBottom: 16 },
  medicalId: { color: "#ccfbf1", fontSize: 12, fontWeight: "700" },
  name: { color: "#fff", fontSize: 24, fontWeight: "800", marginTop: 4 },
  meta: { color: "#e0f2fe", fontSize: 13, marginTop: 4 },
  grid: { flexDirection: "row", gap: 10, marginBottom: 16 },
  card: { flex: 1, backgroundColor: "#fff", borderRadius: 16, padding: 14, borderWidth: 1, borderColor: "#e2e8f0" },
  kpi: { fontSize: 22, fontWeight: "800", color: "#0f172a" },
  label: { fontSize: 11, color: "#64748b", marginTop: 2 },
  section: { backgroundColor: "#fff", borderRadius: 16, padding: 16, borderWidth: 1, borderColor: "#e2e8f0" },
  sectionTitle: { fontSize: 15, fontWeight: "700", marginBottom: 10, color: "#0f172a" },
  row: { flexDirection: "row", justifyContent: "space-between", paddingVertical: 8, borderBottomWidth: 1, borderColor: "#f1f5f9" },
  rowTitle: { fontSize: 13, color: "#334155" },
  rowVal: { fontSize: 13, fontWeight: "700", color: "#0f766e" },
});
