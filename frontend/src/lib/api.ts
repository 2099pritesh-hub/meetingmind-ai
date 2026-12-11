const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface User {
  id: number;
  email: string;
  name: string;
}

export interface ActionItem {
  id: number;
  meeting_id: number;
  title: string;
  owner: string | null;
  due_date: string | null;
  priority: string;
  completed: boolean;
  description: string | null;
  created_at: string;
}

export interface Transcript {
  id: number;
  meeting_id: number;
  content: string;
  segments: string | null;
  created_at: string;
}

export interface MeetingListItem {
  id: number;
  title: string;
  status: string;
  summary: string | null;
  meeting_date: string | null;
  created_at: string;
  action_items_count: number;
  pending_tasks_count: number;
}

export interface MeetingDetail {
  id: number;
  user_id: number;
  title: string;
  status: string;
  audio_filename: string | null;
  duration_seconds: number | null;
  summary: string | null;
  overview: string | null;
  discussion: string | null;
  risks: string | null;
  decisions: string | null;
  follow_ups: string | null;
  speakers: string | null;
  meeting_date: string | null;
  created_at: string;
  updated_at: string;
  transcript: Transcript | null;
  action_items: ActionItem[];
}

export interface DashboardStats {
  total_meetings: number;
  pending_tasks: number;
  completed_tasks: number;
  upcoming_meetings: number;
}

export interface ChatMessage {
  id: number;
  role: string;
  content: string;
  created_at: string;
}

class ApiClient {
  private getToken(): string | null {
    if (typeof window === "undefined") return null;
    return localStorage.getItem("token");
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const token = this.getToken();
    const headers: Record<string, string> = {
      ...(options.headers as Record<string, string>),
    };

    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    if (!(options.body instanceof FormData)) {
      headers["Content-Type"] = "application/json";
    }

    const response = await fetch(`${API_URL}/api${endpoint}`, {
      ...options,
      headers,
    });

    if (response.status === 401) {
      if (typeof window !== "undefined") {
        localStorage.removeItem("token");
        localStorage.removeItem("user");
        window.location.href = "/login";
      }
      throw new Error("Unauthorized");
    }

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: "Request failed" }));
      throw new Error(error.detail || "Request failed");
    }

    if (response.status === 204) {
      return {} as T;
    }

    return response.json();
  }

  async login(email: string, password: string) {
    return this.request<{ access_token: string; user: User }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  }

  async getMe() {
    return this.request<User>("/auth/me");
  }

  async getDashboardStats() {
    return this.request<DashboardStats>("/dashboard/stats");
  }

  async getMeetings() {
    return this.request<MeetingListItem[]>("/meetings");
  }

  async getMeeting(id: number) {
    return this.request<MeetingDetail>(`/meeting/${id}`);
  }

  async deleteMeeting(id: number) {
    return this.request<void>(`/meeting/${id}`, { method: "DELETE" });
  }

  async uploadMeeting(
    file: File,
    onProgress?: (progress: number) => void
  ): Promise<{ meeting_id: number; status: string; message: string }> {
    const token = this.getToken();
    const formData = new FormData();
    formData.append("file", file);

    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open("POST", `${API_URL}/api/upload`);
      xhr.timeout = 120000;
      if (token) xhr.setRequestHeader("Authorization", `Bearer ${token}`);

      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable && onProgress) {
          onProgress(Math.round((event.loaded / event.total) * 100));
        }
      };

      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          try {
            const parsed = JSON.parse(xhr.responseText || "{}");
            if (parsed && typeof parsed.meeting_id === "number") {
              resolve(parsed);
              return;
            }
            reject(new Error("Upload succeeded but returned an invalid response"));
          } catch {
            reject(new Error("Upload succeeded but response parsing failed"));
          }
          return;
        }

        try {
          const error = JSON.parse(xhr.responseText);
          reject(new Error(error.detail || "Upload failed"));
        } catch {
          reject(new Error("Upload failed"));
        }
      };

      xhr.onerror = () => reject(new Error("Upload failed"));
      xhr.onabort = () => reject(new Error("Upload canceled"));
      xhr.ontimeout = () =>
        reject(new Error("Upload timed out. Please try again."));
      xhr.send(formData);
    });
  }

  async chat(meetingId: number, message: string) {
    return this.request<ChatMessage>("/chat", {
      method: "POST",
      body: JSON.stringify({ meeting_id: meetingId, message }),
    });
  }

  async getChatHistory(meetingId: number) {
    return this.request<ChatMessage[]>(`/meeting/${meetingId}/chat`);
  }

  async updateActionItem(id: number, data: { completed?: boolean }) {
    return this.request<ActionItem>(`/action-items/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  }

  getExportMarkdownUrl(meetingId: number) {
    return `${API_URL}/api/meeting/${meetingId}/export/markdown`;
  }

  getExportPdfUrl(meetingId: number) {
    return `${API_URL}/api/meeting/${meetingId}/export/pdf`;
  }
}

export const api = new ApiClient();
