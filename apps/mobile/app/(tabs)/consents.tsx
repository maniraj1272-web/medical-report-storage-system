import React, { useEffect, useState } from "react";
import { ScrollView, View, Text, Pressable, StyleSheet, Alert } from "react-native";
import { mobileApiFetch } from "../../src/lib/secureApi";

export default function MobileConsentsScreen() {
  const [data, setData] = useState<{ requests: any[]; grants: any[] }>({ requests: [], grants: [] });

  const load = async () => {
    try {
      const res = await mobileApiFetch<{ requests: any[]; grants: any[] }>("/consents");
      setData(res);
    } catch (e: any) {
      Alert.alert("Error", e.message);
    }
  };

  useEffect(() => { load(); }, []);

  const decide = async (id: string, decision: "approve" | "reject") => {
    await mobileApiFetch(`/consents/requests/${id}/decide`, {
      method: "POST",
      body: JSON.stringify({ decision, duration_hours: 72 }),
    });
    load();
  };

  const revoke = async (id: string) => {
    await mobileApiFetch(`/consents/grants/${id}/revoke`, {
      method: "POST",
      body: JSON.stringify({ reason: "Revoked via mobile app" }),
    });
    load();
  };

  return (
    <ScrollView style={styles.page}>
      <Text style={styles.heading}>Pending Requests</Text>
      {data.requests.filter((r) => r.status === "pending").map((r) => (
        <View key={r.id} style={styles.card}>
          <Text style={styles.title}>{r.requester_name} ({r.requester_role})</Text>
          <Text style={styles.meta}>{r.purpose}</Text>
          <View style={styles.row}>
            <Pressable style={styles.approve} onPress={() => decide(r.id, "approve")}>
              <Text style={styles.btnText}>Approve 72h</Text>
            </Pressable>
            <Pressable style={styles.reject} onPress={() => decide(r.id, "reject")}>
              <Text style={styles.rejectText}>Reject</Text>
            </Pressable>
          </View>
        </View>
      ))}
      <Text style={styles.heading}>Active Grants</Text>
      {data.grants.filter((g) => g.status === "active").map((g) => (
        <View key={g.id} style={styles.card}>
          <Text style={styles.title}>{g.grantee_name}</Text>
          <Text style={styles.meta}>Purpose: {g.purpose}</Text>
          <Pressable style={styles.revoke} onPress={() => revoke(g.id)}>
            <Text style={styles.rejectText}>Revoke Immediately</Text>
          </Pressable>
        </View>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: "#f8fafc", padding: 16 },
  heading: { fontSize: 15, fontWeight: "700", color: "#0f172a", marginBottom: 8, marginTop: 10 },
  card: { backgroundColor: "#fff", borderRadius: 14, padding: 14, marginBottom: 10, borderWidth: 1, borderColor: "#e2e8f0" },
  title: { fontSize: 14, fontWeight: "700", color: "#0f172a" },
  meta: { fontSize: 12, color: "#64748b", marginTop: 3 },
  row: { flexDirection: "row", gap: 8, marginTop: 10 },
  approve: { backgroundColor: "#0d9488", paddingHorizontal: 14, paddingVertical: 8, borderRadius: 10 },
  reject: { backgroundColor: "#fff1f2", borderWidth: 1, borderColor: "#fecdd3", paddingHorizontal: 14, paddingVertical: 8, borderRadius: 10 },
  revoke: { backgroundColor: "#fff1f2", borderWidth: 1, borderColor: "#fecdd3", paddingHorizontal: 14, paddingVertical: 8, borderRadius: 10, marginTop: 10, alignSelf: "flex-start" },
  btnText: { color: "#fff", fontWeight: "700", fontSize: 12 },
  rejectText: { color: "#be123c", fontWeight: "700", fontSize: 12 },
});
