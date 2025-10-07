import React, { useState, useEffect } from "react";
import {
  View,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Image,
  Alert,
} from "react-native";
import { Text, Button, Divider, List } from "react-native-paper";
import { SafeAreaView } from "react-native-safe-area-context";
import { useAuth } from "../context/AuthContext";
import { useRouter } from "expo-router";
import { Ionicons } from "@expo/vector-icons";
import axios from "axios";
import { format } from "date-fns";

const BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

interface Event {
  id: string;
  title: string;
  date: string;
  registered_count: number;
  registration_limit?: number;
}

export default function Profile() {
  const { user, logout } = useAuth();
  const router = useRouter();
  const [organizedEvents, setOrganizedEvents] = useState<Event[]>([]);
  const [loading, setLoading] = useState(true);
  const { token } = useAuth();

  useEffect(() => {
    fetchOrganizedEvents();
  }, []);

  const fetchOrganizedEvents = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/my-organized-events`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setOrganizedEvents(response.data);
    } catch (error) {
      console.error("Failed to fetch organized events:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    Alert.alert(
      "Logout",
      "Are you sure you want to logout?",
      [
        {
          text: "Cancel",
          style: "cancel",
        },
        {
          text: "Logout",
          onPress: async () => {
            await logout();
            router.replace("/(auth)/login");
          },
          style: "destructive",
        },
      ],
      { cancelable: true }
    );
  };

  const handleDeleteEvent = async (eventId: string, eventTitle: string) => {
    Alert.alert(
      "Delete Event",
      `Are you sure you want to delete "${eventTitle}"?`,
      [
        {
          text: "Cancel",
          style: "cancel",
        },
        {
          text: "Delete",
          onPress: async () => {
            try {
              await axios.delete(`${BACKEND_URL}/api/events/${eventId}`, {
                headers: { Authorization: `Bearer ${token}` },
              });
              fetchOrganizedEvents();
            } catch (error: any) {
              alert(error.response?.data?.detail || "Failed to delete event");
            }
          },
          style: "destructive",
        },
      ],
      { cancelable: true }
    );
  };

  return (
    <SafeAreaView style={styles.container} edges={["top"]}>
      <ScrollView style={styles.scrollView}>
        <View style={styles.header}>
          <View style={styles.avatarContainer}>
            <View style={styles.avatar}>
              <Text variant="headlineLarge" style={styles.avatarText}>
                {user?.name.charAt(0).toUpperCase()}
              </Text>
            </View>
          </View>
          
          <Text variant="headlineSmall" style={styles.userName}>
            {user?.name}
          </Text>
          <Text variant="bodyMedium" style={styles.userEmail}>
            {user?.email}
          </Text>
        </View>

        <Divider style={styles.divider} />

        <View style={styles.section}>
          <Text variant="titleMedium" style={styles.sectionTitle}>
            My Organized Events
          </Text>
          
          {organizedEvents.length > 0 ? (
            organizedEvents.map((event) => (
              <View key={event.id} style={styles.eventItem}>
                <View style={styles.eventInfo}>
                  <Text variant="titleMedium" style={styles.eventTitle}>
                    {event.title}
                  </Text>
                  <Text variant="bodySmall" style={styles.eventDate}>
                    {format(new Date(event.date), "MMM dd, yyyy")}
                  </Text>
                  <Text variant="bodySmall" style={styles.eventStats}>
                    {event.registered_count} registrations
                    {event.registration_limit ? ` / ${event.registration_limit}` : ""}
                  </Text>
                </View>
                <TouchableOpacity
                  onPress={() => handleDeleteEvent(event.id, event.title)}
                  style={styles.deleteButton}
                >
                  <Ionicons name="trash-outline" size={24} color="#d32f2f" />
                </TouchableOpacity>
              </View>
            ))
          ) : (
            <View style={styles.emptyState}>
              <Ionicons name="calendar-outline" size={48} color="#ccc" />
              <Text variant="bodyMedium" style={styles.emptyText}>
                No organized events yet
              </Text>
            </View>
          )}
        </View>

        <Divider style={styles.divider} />

        <View style={styles.section}>
          <List.Item
            title="About EventHub"
            left={(props) => <List.Icon {...props} icon="information" />}
            right={(props) => <List.Icon {...props} icon="chevron-right" />}
          />
          <List.Item
            title="Help & Support"
            left={(props) => <List.Icon {...props} icon="help-circle" />}
            right={(props) => <List.Icon {...props} icon="chevron-right" />}
          />
        </View>

        <View style={styles.footer}>
          <Button
            mode="contained"
            onPress={handleLogout}
            icon="logout"
            buttonColor="#d32f2f"
            style={styles.logoutButton}
          >
            Logout
          </Button>
        </View>

        <Text variant="bodySmall" style={styles.version}>
          EventHub v1.0.0
        </Text>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#f5f5f5",
  },
  scrollView: {
    flex: 1,
  },
  header: {
    alignItems: "center",
    paddingVertical: 32,
    backgroundColor: "#fff",
  },
  avatarContainer: {
    marginBottom: 16,
  },
  avatar: {
    width: 80,
    height: 80,
    borderRadius: 40,
    backgroundColor: "#6200ee",
    justifyContent: "center",
    alignItems: "center",
  },
  avatarText: {
    color: "#fff",
    fontWeight: "bold",
  },
  userName: {
    fontWeight: "bold",
    marginBottom: 4,
  },
  userEmail: {
    color: "#666",
  },
  divider: {
    marginVertical: 16,
  },
  section: {
    backgroundColor: "#fff",
    paddingVertical: 16,
    marginBottom: 16,
  },
  sectionTitle: {
    paddingHorizontal: 16,
    marginBottom: 16,
    fontWeight: "bold",
  },
  eventItem: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: "#f0f0f0",
  },
  eventInfo: {
    flex: 1,
  },
  eventTitle: {
    fontWeight: "600",
    marginBottom: 4,
  },
  eventDate: {
    color: "#666",
    marginBottom: 2,
  },
  eventStats: {
    color: "#999",
  },
  deleteButton: {
    padding: 8,
  },
  emptyState: {
    alignItems: "center",
    paddingVertical: 32,
  },
  emptyText: {
    marginTop: 12,
    color: "#999",
  },
  footer: {
    padding: 16,
  },
  logoutButton: {
    paddingVertical: 6,
  },
  version: {
    textAlign: "center",
    color: "#999",
    paddingBottom: 24,
  },
});
