const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

export const isEmail = (v) => EMAIL_RE.test(v.trim());

export function validateRegister({ name, email, password, confirmPassword }) {
  const e = {};
  if (!name.trim()) e.name = "Enter your full name.";
  else if (name.trim().length < 2) e.name = "Name must be at least 2 characters.";
  if (!email.trim()) e.email = "Enter your email address.";
  else if (!isEmail(email)) e.email = "Enter a valid email, like name@college.edu.";
  if (!password) e.password = "Create a password.";
  else if (password.length < 8) e.password = "Use at least 8 characters.";
  else if (!/[A-Za-z]/.test(password) || !/\d/.test(password)) e.password = "Include at least one letter and one number.";
  if (!confirmPassword) e.confirmPassword = "Re-enter your password.";
  else if (password !== confirmPassword) e.confirmPassword = "Passwords don’t match.";
  return e;
}

export function validateLogin({ email, password }) {
  const e = {};
  if (!email.trim()) e.email = "Enter your email address.";
  else if (!isEmail(email)) e.email = "Enter a valid email address.";
  if (!password) e.password = "Enter your password.";
  return e;
}

export function isValidUrl(v) {
  try {
    const u = new URL(v.trim());
    return u.protocol === "http:" || u.protocol === "https:";
  } catch {
    return false;
  }
}

export const passwordStrength = (p) => {
  let s = 0;
  if (p.length >= 8) s++;
  if (/[A-Z]/.test(p) && /[a-z]/.test(p)) s++;
  if (/\d/.test(p)) s++;
  if (/[^A-Za-z0-9]/.test(p)) s++;
  return s; // 0-4
};
