import { apiFetch } from "./api";

export interface UserDTO {
  id: number;
  name: string;
  username: string;
  email?: string;
  role: string;
  profile?: {
    degree: string;
    university: string;
    semester: number;
  };
}

export interface CourseDTO {
  id: number;
  code: string;
  name: string;
  credits: number;
  difficulty: number;
}

export interface TaskDTO {
  id: number;
  course_code: string;
  title: string;
  deadline: string;
  days_left: number;
  estimated_hours: number;
  remaining_hours: number;
  difficulty: number;
  credit_hours: number;
  status: string;
  score: number;
  overdue_risk_pct: number;
}

export interface AnnouncementDTO {
  id: number;
  title: string;
  body: string;
  target_user_id?: number | null;
  created_at: string;
}

export interface StudyNoteDTO {
  id: number;
  course_code: string;
  title: string;
  content: string;
  created_at?: string;
}

// Backend service layer — keeps API calls completely separated from UI components.
export const StudyPilotService = {
  // Auth
  login: (username: string, password: string, expected_role = "") =>
    apiFetch<{ access_token: string; user: UserDTO }>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password, expected_role }),
    }),
  register: (payload: { name: string; username: string; email: string; password: string; role?: string }) =>
    apiFetch<{ access_token: string; user: UserDTO }>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  me: () => apiFetch<UserDTO>("/api/v1/auth/me"),
  logout: () => apiFetch<{ ok: boolean }>("/api/v1/auth/logout", { method: "POST" }),
  forgotStart: (username: string, email: string) =>
    apiFetch<{ masked_email: string }>("/api/v1/auth/forgot/start", {
      method: "POST",
      body: JSON.stringify({ username, email }),
    }),
  forgotVerify: (username: string, otp: string) =>
    apiFetch<{ reset_token: string }>("/api/v1/auth/forgot/verify", {
      method: "POST",
      body: JSON.stringify({ username, otp }),
    }),
  forgotReset: (username: string, reset_token: string, new_password: string) =>
    apiFetch("/api/v1/auth/forgot/reset", {
      method: "POST",
      body: JSON.stringify({ username, reset_token, new_password }),
    }),

  // Courses
  listCourses: () => apiFetch<CourseDTO[]>("/api/v1/courses"),
  createCourse: (payload: { code: string; name: string; credits: number; difficulty: number }) =>
    apiFetch<CourseDTO>("/api/v1/courses", { method: "POST", body: JSON.stringify(payload) }),
  updateCourse: (id: number, payload: { name?: string; credits?: number; difficulty?: number }) =>
    apiFetch<CourseDTO>(`/api/v1/courses/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  deleteCourse: (id: number, force = true) =>
    apiFetch(`/api/v1/courses/${id}?force=${force}`, { method: "DELETE" }),

  // Tasks
  listTasks: (profile = "classic") =>
    apiFetch<TaskDTO[]>(`/api/v1/tasks?profile=${encodeURIComponent(profile)}`),
  createTask: (payload: {
    course_code: string;
    title: string;
    deadline: string;
    estimated_hours: number;
    difficulty: number;
  }) => apiFetch<TaskDTO>("/api/v1/tasks", { method: "POST", body: JSON.stringify(payload) }),
  updateTask: (id: number, payload: Partial<TaskDTO>) =>
    apiFetch<TaskDTO>(`/api/v1/tasks/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  completeTask: (id: number) =>
    apiFetch<TaskDTO>(`/api/v1/tasks/${id}/complete`, { method: "POST" }),
  deleteTask: (id: number) => apiFetch(`/api/v1/tasks/${id}`, { method: "DELETE" }),
  undoTask: () => apiFetch("/api/v1/tasks/undo", { method: "POST" }),
  redoTask: () => apiFetch("/api/v1/tasks/redo", { method: "POST" }),

  // Intelligence & Graph
  analytics: () => apiFetch<any>("/api/v1/analytics"),
  graph: () => apiFetch<any>("/api/v1/graph"),
  addPrereq: (prereq_code: string, course_code: string) =>
    apiFetch("/api/v1/graph/prereq", {
      method: "POST",
      body: JSON.stringify({ prereq_code, course_code }),
    }),
  removePrereq: (prereq_code: string, course_code: string) =>
    apiFetch(
      `/api/v1/graph/prereq?prereq_code=${encodeURIComponent(prereq_code)}&course_code=${encodeURIComponent(course_code)}`,
      { method: "DELETE" }
    ),

  // ML
  mlStatus: () => apiFetch<any>("/api/v1/ml/status"),
  mlPredictions: () => apiFetch<any>("/api/v1/ml/predictions"),

  // AI & Notes
  aiChat: (message: string) =>
    apiFetch<{ reply: string; model?: string }>("/api/v1/ai/chat", {
      method: "POST",
      body: JSON.stringify({ message }),
    }),
  taskBreakdown: (title: string, estimated_hours: number) =>
    apiFetch<{ subtasks: { step: number; title: string; estimated_hours: number }[] }>(
      "/api/v1/ai/tasks/breakdown",
      { method: "POST", body: JSON.stringify({ title, estimated_hours }) }
    ),
  listNotes: () => apiFetch<StudyNoteDTO[]>("/api/v1/ai/notes"),
  createNote: (payload: { course_code: string; title: string; content: string }) =>
    apiFetch<StudyNoteDTO>("/api/v1/ai/notes", { method: "POST", body: JSON.stringify(payload) }),
  deleteNote: (id: number) => apiFetch(`/api/v1/ai/notes/${id}`, { method: "DELETE" }),

  // Institution & Admin
  listAnnouncements: () => apiFetch<AnnouncementDTO[]>("/api/v1/institution/announcements"),
  createAnnouncement: (payload: { title: string; body: string }) =>
    apiFetch<AnnouncementDTO>("/api/v1/institution/announcements", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  institutionStats: () => apiFetch<any>("/api/v1/institution/stats"),
  listDepartments: () => apiFetch<{ id: number; name: string }[]>("/api/v1/institution/departments"),
  createDepartment: (name: string) =>
    apiFetch<{ id: number; name: string }>("/api/v1/institution/departments", {
      method: "POST",
      body: JSON.stringify({ name }),
    }),
  listUsers: () => apiFetch<any[]>("/api/v1/institution/users"),
  updateUserRole: (userId: number, role: string) =>
    apiFetch(`/api/v1/institution/users/${userId}/role`, {
      method: "PATCH",
      body: JSON.stringify({ role }),
    }),
  auditLogs: (limit = 30) => apiFetch<any[]>(`/api/v1/institution/audit-logs?limit=${limit}`),

  // Student Intelligence Engine (advisory-only, explainable)
  myIntelligence: () => apiFetch<any>("/api/v1/student-intelligence/me"),
  studentIntelligence: (studentId: number) =>
    apiFetch<any>(`/api/v1/student-intelligence/students/${studentId}`),
  supportQueue: () => apiFetch<any>("/api/v1/student-intelligence/support-queue"),
};
