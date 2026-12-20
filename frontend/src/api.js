import axios from "axios";

const api = axios.create({
  baseURL:
    import.meta.env.VITE_API_URL ||
    "https://multilingual-ai-voice-interview.onrender.com",
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem("access_token");

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

export const checkBackend = () => api.get("/api/health");

export const registerUser = (userData) =>
  api.post("/api/auth/register", userData);

export const loginUser = (userData) =>
  api.post("/api/auth/login", userData);

export default api;
