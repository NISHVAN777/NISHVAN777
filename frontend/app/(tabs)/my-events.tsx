import React, { useState, useEffect, useCallback } from "react";
import {
  View,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  Image,
  RefreshControl,
} from "react-native";
import { Text, SegmentedButtons, Button } from "react-native-paper";
import { SafeAreaView } from "react-native-safe-area-context";
import { useAuth } from "../context/AuthContext";
import { Ionicons } from "@expo/vector-icons";
import axios from "axios";
import { format } from "date-fns";

const BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

interface Event {
  id: string;
  title: string;
  description: string;
  category: string;
  date: string;
  time: string;
  location: string;
  image?: string;
  organizer_name: string;
  registered_count: number;
  registration_limit?: number;
}

export default function MyEvents() {
  const [activeTab, setActiveTab] = useState("upcoming");
  const [upcomingEvents, setUpcomingEvents] = useState<Event[]>([]);
  const [pastEvents, setPastEvents] = useState<Event[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const { token } = useAuth();

  useEffect(() => {
    fetchMyEvents();
  }, []);

  const fetchMyEvents = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/my-events`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setUpcomingEvents(response.data.upcoming);
      setPastEvents(response.data.past);
    } catch (error) {
      console.error("Failed to fetch my events:", error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const onRefresh = useCallback(() => {
    setRefreshing(true);
    fetchMyEvents();
  }, []);

  const handleUnregister = async (eventId: string) => {
    try {
      await axios.delete(`${BACKEND_URL}/api/events/${eventId}/register`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      fetchMyEvents();
    } catch (error: any) {
      alert(error.response?.data?.detail || "Failed to unregister");
    }
  };

  const renderEvent = ({ item }: { item: Event }) => {
    const eventDate = new Date(item.date);

    return (
      <TouchableOpacity style={styles.eventCard}>
        {item.image && (
          <Image source={{ uri: item.image }} style={styles.eventImage} />
        )}
        
        <View style={styles.eventContent}>
          <Text variant="titleLarge" style={styles.eventTitle}>
            {item.title}
          </Text>

          <View style={styles.eventDetails}>
            <View style={styles.detailRow}>
              <Ionicons name="calendar-outline" size={16} color="#666" />
              <Text variant="bodySmall" style={styles.detailText}>
                {format(eventDate, "MMM dd, yyyy")} at {item.time}
              </Text>
            </View>

            <View style={styles.detailRow}>
              <Ionicons name="location-outline" size={16} color="#666" />
              <Text variant="bodySmall" style={styles.detailText}>
                {item.location}
              </Text>
            </View>

            <View style={styles.detailRow}>
              <Ionicons name="pricetag-outline" size={16} color="#666" />
              <Text variant="bodySmall" style={styles.detailText}>
                {item.category}
              </Text>
            </View>
          </View>

          {activeTab === "upcoming" && (
            <Button
              mode="outlined"
              onPress={() => handleUnregister(item.id)}
              style={styles.unregisterButton}
              textColor="#d32f2f"
            >
              Unregister
            </Button>
          )}
        </View>
      </TouchableOpacity>
    );
  };

  const currentEvents = activeTab === "upcoming" ? upcomingEvents : pastEvents;

  return (
    <SafeAreaView style={styles.container} edges={["top"]}>
      <View style={styles.header}>
        <Text variant="headlineMedium" style={styles.headerTitle}>
          My Events
        </Text>
      </View>

      <SegmentedButtons
        value={activeTab}
        onValueChange={setActiveTab}
        buttons={[
          {
            value: "upcoming",
            label: "Upcoming",
            icon: "calendar-clock",
          },
          {
            value: "past",
            label: "Past",
            icon: "history",
          },
        ]}
        style={styles.segmentedButtons}
      />

      <FlatList
        data={currentEvents}
        renderItem={renderEvent}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.listContent}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} />
        }
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Ionicons name="ticket-outline" size={64} color="#ccc" />
            <Text variant="titleMedium" style={styles.emptyText}>
              {activeTab === "upcoming"
                ? "No upcoming events"
                : "No past events"}
            </Text>
            <Text variant="bodyMedium" style={styles.emptySubtext}>
              {activeTab === "upcoming"
                ? "Browse and register for events"
                : "Your event history will appear here"}
            </Text>
          </View>
        }
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#f5f5f5",
  },
  header: {
    paddingHorizontal: 16,
    paddingVertical: 16,
    backgroundColor: "#fff",
  },
  headerTitle: {
    fontWeight: "bold",
  },
  segmentedButtons: {
    marginHorizontal: 16,
    marginVertical: 16,
  },
  listContent: {
    padding: 16,
  },
  eventCard: {
    backgroundColor: "#fff",
    borderRadius: 12,
    marginBottom: 16,
    overflow: "hidden",
    elevation: 2,
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
  },
  eventImage: {
    width: "100%",
    height: 120,
    backgroundColor: "#e0e0e0",
  },
  eventContent: {
    padding: 16,
  },
  eventTitle: {
    fontWeight: "bold",
    marginBottom: 12,
  },
  eventDetails: {
    gap: 6,
    marginBottom: 12,
  },
  detailRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  detailText: {
    color: "#666",
  },
  unregisterButton: {
    marginTop: 8,
    borderColor: "#d32f2f",
  },
  emptyContainer: {
    alignItems: "center",
    paddingVertical: 48,
  },
  emptyText: {
    marginTop: 16,
    color: "#666",
  },
  emptySubtext: {
    marginTop: 8,
    color: "#999",
  },
});
