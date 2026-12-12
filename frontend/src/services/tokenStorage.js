// Token storage. Trade-offs (see README "Security notes"):
//  - Any JavaScript-readable storage (localStorage OR sessionStorage) can be read by an XSS attacker.
//  - "Remember me" ON  -> localStorage: survives closing the browser, larger exposure window.
//  - "Remember me" OFF -> sessionStorage: cleared when the tab/browser closes, smaller exposure window.
// The most robust alternative is an httpOnly, Secure, SameSite cookie set by the backend; it is a larger change
// (CSRF protection, cookie CORS settings) and is documented as a future hardening step.
const KEY = "scamshield.token";

const safe = (fn, fallback = null) => { try { return fn(); } catch { return fallback; } };

export const getToken = () => safe(() => sessionStorage.getItem(KEY)) || safe(() => localStorage.getItem(KEY));

export function setToken(token, remember) {
  clearToken();
  safe(() => (remember ? localStorage : sessionStorage).setItem(KEY, token));
}

export function clearToken() {
  safe(() => sessionStorage.removeItem(KEY));
  safe(() => localStorage.removeItem(KEY));
}
