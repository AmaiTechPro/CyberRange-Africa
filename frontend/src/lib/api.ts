import axios from "axios";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "/api/v1";

export const api = axios.create({
  baseURL: API_BASE,
});

api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("cr_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (typeof window !== "undefined" && error?.response?.status === 401) {
      const reqUrl = String(error?.config?.url || "");
      const detail = String(error?.response?.data?.detail || "");
      const isLoginCall = reqUrl.includes("/auth/login");
      const currentPath = window.location.pathname || "";

      if (!isLoginCall && localStorage.getItem("cr_token")) {
        localStorage.removeItem("cr_token");
        localStorage.removeItem("cr_user");
        const isPublicPage = currentPath === "/" || currentPath.startsWith("/pricing") || currentPath.startsWith("/verify") || currentPath.startsWith("/login") || currentPath.startsWith("/register");
        if (!isPublicPage) {
          const isOtherDevice = detail.toLowerCase().includes("another device");
          const query = isOtherDevice
            ? `?reason=session_expired&next=${encodeURIComponent(currentPath + window.location.search)}`
            : `?next=${encodeURIComponent(currentPath + window.location.search)}`;
          window.location.href = `/login${query}`;
        }
      }
    }
    return Promise.reject(error);
  }
);

export const getWsBaseUrl = () => {
  if (typeof window === "undefined") return "ws://localhost:8000";
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return process.env.NEXT_PUBLIC_WS_URL || `${proto}//${window.location.host}`;
};
