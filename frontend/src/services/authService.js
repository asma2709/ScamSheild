import api from "./api.js";

export const registerRequest = ({ name, email, password, confirmPassword }) =>
  api.post("/auth/register", { full_name: name.trim(), email: email.trim(), password, confirm_password: confirmPassword }).then((r) => r.data);

export const loginRequest = ({ email, password }) =>
  api.post("/auth/login", { email: email.trim(), password }).then((r) => r.data);

export const meRequest = () => api.get("/auth/me").then((r) => r.data);

export const logoutRequest = () => api.post("/auth/logout").then((r) => r.data);
