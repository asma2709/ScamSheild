import api from "./api.js";

export const getProfileRequest = () => api.get("/profile").then((r) => r.data);

export const updateProfileRequest = (payload) => api.put("/profile", payload).then((r) => r.data);

export const changePasswordRequest = ({ currentPassword, newPassword, confirmPassword }) =>
  api.post("/profile/change-password", {
    current_password: currentPassword,
    new_password: newPassword,
    confirm_password: confirmPassword,
  }).then((r) => r.data);

export const deleteAccountRequest = (confirmText) =>
  api.delete("/profile", { data: { confirm_text: confirmText } }).then((r) => r.data);
