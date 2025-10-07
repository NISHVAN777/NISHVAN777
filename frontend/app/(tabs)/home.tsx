import React, { useState, useEffect, useCallback } from "react";
import {
  View,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  Image,
  RefreshControl,
  TextInput as RNTextInput,
} from "react-native";
import { Text, Searchbar, Chip, Button, ActivityIndicator } from "react-native-paper";
import { SafeAreaView } from "react-native-safe-area-context";
import { useAuth } from "../context/AuthContext";
import { Ionicons } from "@expo/vector-icons";
import axios from "axios";
import { format } from "date-fns";
import { useRouter } from "expo-router";

const BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

const CATEGORIES = ["All", "Academic", "Cultural", "Technical", "Professional", "Sports", "Other"];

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
  is_registered: boolean;
}

export default function Home() {
  const [events, setEvents] = useState<Event[]>([]);
  const [filteredEvents, setFilteredEvents] = useState<Event[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("All");
  const { token } = useAuth();
  const router = useRouter();

  useEffect(() => {
    fetchEvents();
  }, [selectedCategory]);

  useEffect(() => {
    filterEvents();
  }, [searchQuery, events]);

  const fetchEvents = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/events`, {
        headers: { Authorization: `Bearer ${token}` },
        params: { category: selectedCategory },
      });
      setEvents(response.data);
      setFilteredEvents(response.data);
    } catch (error) {
      console.error("Failed to fetch events:", error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const filterEvents = () => {
    if (!searchQuery) {
      setFilteredEvents(events);
      return;
    }

    const query = searchQuery.toLowerCase();
    const filtered = events.filter(
      (event) =>
        event.title.toLowerCase().includes(query) ||
        event.description.toLowerCase().includes(query) ||
        event.location.toLowerCase().includes(query)
    );
    setFilteredEvents(filtered);
  };

  const onRefresh = useCallback(() => {
    setRefreshing(true);
    fetchEvents();
  }, [selectedCategory]);

  const handleRegister = async (eventId: string) => {
    try {
      await axios.post(
        `${BACKEND_URL}/api/events/${eventId}/register`,
        {},
        { headers: { Authorization: `Bearer ${token}` } }
      );
      fetchEvents();
    } catch (error: any) {
      alert(error.response?.data?.detail || "Registration failed");
    }
  };

  const handleUnregister = async (eventId: string) => {
    try {
      await axios.delete(`${BACKEND_URL}/api/events/${eventId}/register`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      fetchEvents();
    } catch (error: any) {
      alert(error.response?.data?.detail || "Failed to unregister");
    }
  };

  const renderEvent = ({ item }: { item: Event }) => {
    const eventDate = new Date(item.date);
    const isFull = item.registration_limit && item.registered_count >= item.registration_limit;

    return (
      <TouchableOpacity style={styles.eventCard}>
        {item.image && (
          <Image source={{ uri: item.image }} style={styles.eventImage} />
        )}
        
        <View style={styles.eventContent}>
          <View style={styles.eventHeader}>
            <Chip mode="flat" style={styles.categoryChip} textStyle={styles.categoryText}>
              {item.category}
            </Chip>
          </View>

          <Text variant="titleLarge" style={styles.eventTitle}>
            {item.title}
          </Text>

          <Text variant="bodyMedium" style={styles.eventDescription} numberOfLines={2}>
            {item.description}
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
              <Ionicons name="person-outline" size={16} color="#666" />
              <Text variant="bodySmall" style={styles.detailText}>
                By {item.organizer_name}
              </Text>
            </View>

            <View style={styles.detailRow}>
              <Ionicons name="people-outline" size={16} color="#666" />
              <Text variant="bodySmall" style={styles.detailText}>
                {item.registered_count}
                {item.registration_limit ? ` / ${item.registration_limit}` : ""} registered
              </Text>
            </View>
          </View>

          {item.is_registered ? (
            <Button
              mode="outlined"
              onPress={() => handleUnregister(item.id)}
              style={styles.registeredButton}
              icon="check-circle"
            >
              Registered
            </Button>
          ) : (
            <Button
              mode="contained"
              onPress={() => handleRegister(item.id)}
              disabled={isFull}
              style={styles.registerButton}
            >
              {isFull ? "Event Full" : "Register Now"}
            </Button>
          )}
        </View>
      </TouchableOpacity>
    );
  };

  if (loading) {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.loadingContainer}>
          <ActivityIndicator size="large" color="#6200ee" />
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.container} edges={["top"]}>
      <View style={styles.header}>
        <Text variant="headlineMedium" style={styles.headerTitle}>
          Discover Events
        </Text>
      </View>

      <Searchbar
        placeholder="Search events..."
        onChangeText={setSearchQuery}
        value={searchQuery}
        style={styles.searchbar}
      />

      <FlatList
        horizontal
        data={CATEGORIES}
        renderItem={({ item }) => (
          <Chip
            selected={selectedCategory === item}
            onPress={() => setSelectedCategory(item)}
            style={styles.filterChip}
            mode={selectedCategory === item ? "flat" : "outlined"}
          >
            {item}
          </Chip>
        )}
        keyExtractor={(item) => item}
        contentContainerStyle={styles.categoriesContainer}
        showsHorizontalScrollIndicator={false}
      />

      <FlatList
        data={filteredEvents}
        renderItem={renderEvent}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.listContent}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} />
        }
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Ionicons name="calendar-outline" size={64} color="#ccc" />
            <Text variant="titleMedium" style={styles.emptyText}>
              No events found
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
  searchbar: {
    marginHorizontal: 16,
    marginTop: 16,
    marginBottom: 8,
  },
  categoriesContainer: {
    paddingHorizontal: 16,
    paddingVertical: 8,
    gap: 8,
  },
  filterChip: {
    marginRight: 8,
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
    height: 180,
    backgroundColor: "#e0e0e0",
  },
  eventContent: {
    padding: 16,
  },
  eventHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 8,
  },
  categoryChip: {
    backgroundColor: "#e3f2fd",
  },
  categoryText: {
    color: "#1976d2",
    fontSize: 12,
  },
  eventTitle: {
    fontWeight: "bold",
    marginBottom: 8,
  },
  eventDescription: {
    color: "#666",
    marginBottom: 12,
  },
  eventDetails: {
    gap: 6,
    marginBottom: 16,
  },
  detailRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  detailText: {
    color: "#666",
  },
  registerButton: {
    marginTop: 8,
  },
  registeredButton: {
    marginTop: 8,
    borderColor: "#4caf50",
  },
  loadingContainer: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
  },
  emptyContainer: {
    alignItems: "center",
    paddingVertical: 48,
  },
  emptyText: {
    marginTop: 16,
    color: "#999",
  },
});
