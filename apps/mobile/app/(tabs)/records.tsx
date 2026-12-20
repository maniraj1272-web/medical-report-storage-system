import React, { useEffect, useState } from "react";
import { ScrollView, View, Text, Pressable, StyleSheet, Alert } from "react-native";
import * as DocumentPicker from "expo-document-picker";
import { mobileApiFetch, API_URL, getAccessToken } from "../../src/lib/secureApi";

export default function MobileRecordsScreen() {
  const [docs, setDocs] = useState<any[]>([]);
  const [uploading, setUploading] = useState(false);

  const load = async () => {
    try {
      const data = await mobileApiFetch<any[]>("/records/documents");
      setDocs(data);
    } catch (e: any) {
      Alert.alert("Could not load records", e.message);
    }
  };

  useEffect(() => { load(); }, []);

  const pickAndUpload = async () => {
    const res = await DocumentPicker.getDocumentAsync({
      type: ["application/pdf", "image/jpeg", "image/png"],
      copyToCacheDirectory: true,
    });
    if (res.canceled || !res.assets?.[0]) return;
    const asset = res.assets[0];
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", { uri: asset.uri, name: asset.name, type: asset.mimeType || "application/pdf" } as any);
      fd.append("title", asset.name);
      fd.append("category", "lab_report");
      fd.append("run_ocr", "true");
      const token = await getAccessToken();
      const resp = await fetch(`${API_URL}/records/documents/upload`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: fd,
      });
      if (!resp.ok) throw new Error(await resp.text());
      Alert.alert("Uploaded", "Document encrypted, stored privately, and queued for OCR review.");
      load();
    } catch (e: any) {
      Alert.alert("Upload failed", e.message);
    } finally {
      setUploading(false);
    }
  };

  return (
    <ScrollView style={styles.page}>
      <Pressable style={styles.uploadBtn} onPress={pickAndUpload} disabled={uploading}>
        <Text style={styles.uploadText}>{uploading ? "Uploading..." : "+ Upload Medical Record (PDF / Image)"}</Text>
      </Pressable>
      {docs.map((d) => (
        <View key={d.id} style={styles.card}>
          <Text style={styles.title}>{d.title}</Text>
          <Text style={styles.meta}>
            {d.category} • {d.hospital_name || "Unspecified"} • {d.document_date || "Date N/A"}
          </Text>
          <Text style={styles.badge}>v{d.version_number} • {d.verification_status}</Text>
        </View>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: "#f8fafc", padding: 16 },
  uploadBtn: { backgroundColor: "#0d9488", borderRadius: 14, padding: 14, alignItems: "center", marginBottom: 16 },
  uploadText: { color: "#fff", fontWeight: "700", fontSize: 14 },
  card: { backgroundColor: "#fff", borderRadius: 14, padding: 14, marginBottom: 10, borderWidth: 1, borderColor: "#e2e8f0" },
  title: { fontSize: 15, fontWeight: "700", color: "#0f172a" },
  meta: { fontSize: 12, color: "#64748b", marginTop: 4 },
  badge: { fontSize: 11, color: "#0f766e", fontWeight: "600", marginTop: 6 },
});
