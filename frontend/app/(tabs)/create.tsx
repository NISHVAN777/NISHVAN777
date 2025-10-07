import React, { useState } from "react";
import {
  View,
  StyleSheet,
  ScrollView,
  KeyboardAvoidingView,
  Platform,
  TouchableOpacity,
  Image,
} from "react-native";
import { Text, TextInput, Button, Menu } from "react-native-paper";
import { SafeAreaView } from "react-native-safe-area-context";
import { useAuth } from "../context/AuthContext";
import { Ionicons } from "@expo/vector-icons";
import axios from "axios";
import * as ImagePicker from "expo-image-picker";
import { useRouter } from "expo-router";

const BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

const CATEGORIES = ["Academic", "Cultural", "Technical", "Professional", "Sports", "Other"];

export default function Create() {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState("Academic");
  const [date, setDate] = useState("");
  const [time, setTime] = useState("");
  const [location, setLocation] = useState("");
  const [registrationLimit, setRegistrationLimit] = useState("");
  const [image, setImage] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [menuVisible, setMenuVisible] = useState(false);
  
  const { token } = useAuth();
  const router = useRouter();

  const pickImage = async () => {
    const { status } = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (status !== "granted") {
      alert("Sorry, we need camera roll permissions to upload images!");
      return;
    }

    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      allowsEditing: true,
      aspect: [16, 9],
      quality: 0.5,
      base64: true,
    });

    if (!result.canceled && result.assets[0].base64) {
      setImage(`data:image/jpeg;base64,${result.assets[0].base64}`);
    }
  };

  const handleCreate = async () => {
    if (!title || !description || !date || !time || !location) {
      alert("Please fill in all required fields");
      return;
    }

    setLoading(true);

    try {
      const eventData = {
        title,
        description,
        category,
        date,
        time,
        location,
        image,
        registration_limit: registrationLimit ? parseInt(registrationLimit) : null,
      };

      await axios.post(`${BACKEND_URL}/api/events`, eventData, {
        headers: { Authorization: `Bearer ${token}` },
      });

      alert("Event created successfully!");
      
      // Reset form
      setTitle("");
      setDescription("");
      setCategory("Academic");
      setDate("");
      setTime("");
      setLocation("");
      setRegistrationLimit("");
      setImage(null);
      
      router.push("/(tabs)/home");
    } catch (error: any) {
      alert(error.response?.data?.detail || "Failed to create event");
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={styles.container} edges={["top"]}>
      <KeyboardAvoidingView
        behavior={Platform.OS === "ios" ? "padding" : "height"}
        style={styles.keyboardView}
      >
        <ScrollView
          style={styles.scrollView}
          contentContainerStyle={styles.scrollContent}
          keyboardShouldPersistTaps="handled"
        >
          <View style={styles.header}>
            <Text variant="headlineMedium" style={styles.headerTitle}>
              Create Event
            </Text>
            <Text variant="bodyMedium" style={styles.headerSubtitle}>
              Share your event with the community
            </Text>
          </View>

          <View style={styles.form}>
            <TouchableOpacity style={styles.imagePicker} onPress={pickImage}>
              {image ? (
                <Image source={{ uri: image }} style={styles.previewImage} />
              ) : (
                <View style={styles.imagePickerContent}>
                  <Ionicons name="image-outline" size={48} color="#999" />
                  <Text style={styles.imagePickerText}>Add Event Image</Text>
                </View>
              )}
            </TouchableOpacity>

            <TextInput
              label="Event Title *"
              value={title}
              onChangeText={setTitle}
              mode="outlined"
              style={styles.input}
            />

            <TextInput
              label="Description *"
              value={description}
              onChangeText={setDescription}
              mode="outlined"
              multiline
              numberOfLines={4}
              style={styles.input}
            />

            <Menu
              visible={menuVisible}
              onDismiss={() => setMenuVisible(false)}
              anchor={
                <TouchableOpacity onPress={() => setMenuVisible(true)}>
                  <TextInput
                    label="Category *"
                    value={category}
                    mode="outlined"
                    editable={false}
                    style={styles.input}
                    right={<TextInput.Icon icon="chevron-down" />}
                  />
                </TouchableOpacity>
              }
            >
              {CATEGORIES.map((cat) => (
                <Menu.Item
                  key={cat}
                  onPress={() => {
                    setCategory(cat);
                    setMenuVisible(false);
                  }}
                  title={cat}
                />
              ))}
            </Menu>

            <TextInput
              label="Date (YYYY-MM-DD) *"
              value={date}
              onChangeText={setDate}
              mode="outlined"
              placeholder="2025-01-15"
              style={styles.input}
              left={<TextInput.Icon icon="calendar" />}
            />

            <TextInput
              label="Time (HH:MM) *"
              value={time}
              onChangeText={setTime}
              mode="outlined"
              placeholder="18:00"
              style={styles.input}
              left={<TextInput.Icon icon="clock-outline" />}
            />

            <TextInput
              label="Location *"
              value={location}
              onChangeText={setLocation}
              mode="outlined"
              style={styles.input}
              left={<TextInput.Icon icon="map-marker" />}
            />

            <TextInput
              label="Registration Limit (Optional)"
              value={registrationLimit}
              onChangeText={setRegistrationLimit}
              mode="outlined"
              keyboardType="numeric"
              placeholder="Leave empty for unlimited"
              style={styles.input}
              left={<TextInput.Icon icon="account-group" />}
            />

            <Button
              mode="contained"
              onPress={handleCreate}
              loading={loading}
              disabled={loading}
              style={styles.createButton}
              icon="plus-circle"
            >
              Create Event
            </Button>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#f5f5f5",
  },
  keyboardView: {
    flex: 1,
  },
  scrollView: {
    flex: 1,
  },
  scrollContent: {
    padding: 16,
  },
  header: {
    marginBottom: 24,
  },
  headerTitle: {
    fontWeight: "bold",
  },
  headerSubtitle: {
    color: "#666",
    marginTop: 4,
  },
  form: {
    gap: 16,
  },
  imagePicker: {
    width: "100%",
    height: 200,
    backgroundColor: "#f0f0f0",
    borderRadius: 12,
    overflow: "hidden",
    justifyContent: "center",
    alignItems: "center",
    borderWidth: 2,
    borderColor: "#e0e0e0",
    borderStyle: "dashed",
  },
  imagePickerContent: {
    alignItems: "center",
  },
  imagePickerText: {
    marginTop: 8,
    color: "#999",
    fontSize: 16,
  },
  previewImage: {
    width: "100%",
    height: "100%",
  },
  input: {
    backgroundColor: "#fff",
  },
  createButton: {
    marginTop: 16,
    paddingVertical: 6,
  },
});
