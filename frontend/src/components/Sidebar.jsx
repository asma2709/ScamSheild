import { NavLink, useNavigate } from "react-router-dom";
import Logo from "./Logo.jsx";
import Icon from "./ui/Icon.jsx";
import { cn } from "../utils/cn.js";
import { useAuth } from "../context/AuthContext.jsx";
import { usePreferences } from "../context/PreferencesContext.jsx";

export const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", labelKey: "nav_dashboard", icon: "grid" },
  { to: "/analyze", label: "Analyse Opportunity", labelKey: "nav_analyze", icon: "scan" },
  { to: "/history", label: "Analysis History", labelKey: "nav_history", icon: "history" },
  { to: "/saved", label: "Saved Reports", labelKey: "nav_saved", icon: "bookmark" },
  { to: "/profile", label: "Profile", labelKey: "nav_profile", icon: "user" },
  { to: "/settings", label: "Settings", labelKey: "nav_settings", icon: "shield" },
];

/** App sidebar. Fixed on large screens, slide-in drawer below lg. */
export default function Sidebar({ open, onClose }) {
  const { logout } = useAuth();
  const { t } = usePreferences();
  const navigate = useNavigate();
  const onLogout = async () => { await logout(); navigate("/login", { replace: true }); };
  const linkClass = ({ isActive }) => cn(
    "flex items-center gap-3 rounded-lg px-3 py-2.5 text-[0.95rem] font-semibold transition-colors",
    isActive ? "bg-sidebar-active text-ink shadow-[inset_3px_0_0_var(--color-primary)]" : "text-ink/80 hover:bg-sidebar-active/60 hover:text-ink"
  );

  return (
    <>
      <div onClick={onClose} aria-hidden="true"
        className={cn("fixed inset-0 z-40 bg-ink/25 backdrop-blur-xs transition-opacity lg:hidden", open ? "opacity-100" : "pointer-events-none opacity-0")} />
      <aside id="app-sidebar"
        className={cn("fixed inset-y-0 left-0 z-50 flex w-64 flex-col border-r border-edge bg-sidebar transition-transform duration-200 lg:translate-x-0",
          open ? "translate-x-0" : "-translate-x-full")}>
        <div className="flex h-16 items-center justify-between border-b border-edge px-5">
          <Logo to="/dashboard" />
          <button onClick={onClose} className="flex h-9 w-9 items-center justify-center rounded-lg text-dim hover:bg-raised lg:hidden" aria-label="Close menu">
            <Icon name="x" />
          </button>
        </div>
        <nav className="flex-1 overflow-y-auto p-3" aria-label="App">
          <ul className="space-y-1">
            {NAV_ITEMS.map((item) => (
              <li key={item.to}>
                <NavLink to={item.to} className={linkClass} onClick={onClose}>
                  <Icon name={item.icon} className="h-5 w-5" />{t(item.labelKey)}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
        <div className="border-t border-edge p-3">
          <button onClick={onLogout}
            className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-[0.95rem] font-semibold text-ink/80 transition-colors hover:bg-sidebar-active/70 hover:text-ink">
            <Icon name="logout" className="h-5 w-5" />{t("nav_logout")}
          </button>
        </div>
      </aside>
    </>
  );
}
