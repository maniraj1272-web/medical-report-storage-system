import React, { useState } from "react";
import { View, Text, TextInput, Pressable, StyleSheet, Alert } from "react-native";
import { useRouter } from "expo-router";
import { mobileApiFetch, saveTokens } from "../../src/lib/secureApi";

export default function MobileLoginScreen() {
  const router = useRouter();
  const [email, setEmail] = useState("ananya.rao@demo.medibridge.in");
  const [password, setPassword] = useState("MediBridge@2026!");
  const [loading, setLoading] = useState(false);

  const handleLogin = async () => {
    setLoading(true);
    try {
      const data = await mobileApiFetch<{ access_token: string; refresh_token: string }>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password, device_name: "MediBridge Expo Mobile" }),
      });
      await saveTokens(data.access_token, data.refresh_token);
      router.replace("/(tabs)");
    } catch (e: any) {
      Alert.alert("Sign in failed", e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      <Text style={styles.brand}>Medical Report Storage System</Text>
      <Text style={styles.tagline}>One Patient. One Identity. One Connected Health History.</Text>
      <TextInput style={styles.input} value={email} onChangeText={setEmail} autoCapitalize="none" placeholder="Email" />
      <TextInput style={styles.input} value={password} onChangeText={setPassword} secureTextEntry placeholder="Password" />
      <Pressable style={styles.button} onPress={handleLogin} disabled={loading}>
        <Text style={styles.buttonText}>{loading ? "Signing in..." : "Sign in Securely"}</Text>
      </Pressable>
      <Text style={styles.notice}>Synthetic demo environment. Credentials stored in SecureStore.</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, justifyContent: "center", padding: 24, backgroundColor: "#f8fafc" },
  brand: { fontSize: 32, fontWeight: "800", color: "#0f766e", textAlign: "center" },
  tagline: { fontSize: 13, color: "#475569", textAlign: "center", marginBottom: 28 },
  input: { backgroundColor: "#fff", borderWidth: 1, borderColor: "#cbd5e1", borderRadius: 12, padding: 14, marginBottom: 12 },
  button: { backgroundColor: "#0d9488", borderRadius: 12, padding: 15, alignItems: "center", marginTop: 6 },
  buttonText: { color: "#fff", fontWeight: "700", fontSize: 15 },
  notice: { fontSize: 11, color: "#64748b", textAlign: "center", marginTop: 18 },
});
