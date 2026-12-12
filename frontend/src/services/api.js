import axios from "axios";
import { API_BASE_URL } from "../utils/constants.js";
import { clearToken, getToken } from "./tokenStorage.js";

// Shared Axios instance. Attaches the JWT (when present) to every request.
const api = axios.create({ baseURL: API_BASE_URL, timeout: 20000 });

api.interceptors.request.use((config) => {
  const token = getToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// An expired/invalid token on a protected call ends the session. AuthContext registers the handler.
let onUnauthorized = null;
export const setUnauthorizedHandler = (fn) => { onUnauthorized = fn; };

api.interceptors.response.use(
  (res) => res,
  (error) => {
    const url = error.config?.url ?? "";
    const isCredentialCall = url.includes("/auth/login") || url.includes("/auth/register");
    if (error.response?.status === 401 && !isCredentialCall && getToken()) {
      clearToken();
      onUnauthorized?.();
    }
    return Promise.reject(error);
  }
);

/** Turns any Axios error into one short, user-readable sentence. */
export function getErrorMessage(error, fallback = "Something went wrong. Please try again.") {
  if (!error?.response) {
    return error?.code === "ECONNABORTED"
      ? "The server took too long to respond. Please try again."
      : "Can’t reach the server. Check your connection and that the backend is running.";
  }
  const { status, data } = error.response;
  const detail = data?.detail;
  if (status === 422 && Array.isArray(detail) && detail.length) {
    const msg = detail[0]?.msg ?? "";
    return msg.replace(/^Value error, /, "") || "Please check the details you entered.";
  }
  if (typeof detail === "string") return detail;
  return fallback;
}

export const getHealth = () => api.get("/health").then((res) => res.data);

export default api;
