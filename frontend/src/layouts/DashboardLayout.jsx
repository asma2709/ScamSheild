import { useEffect, useState } from "react";
import { Outlet, useLocation } from "react-router-dom";
import Sidebar, { NAV_ITEMS } from "../components/Sidebar.jsx";
import BackendStatus from "../components/BackendStatus.jsx";
import Icon from "../components/ui/Icon.jsx";
import { useAuth } from "../context/AuthContext.jsx";

const EXTRA_TITLES = { "/results": "Analysis Report" };

export default function DashboardLayout() {
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();
  const { user } = useAuth();
  const title = NAV_ITEMS.find((n) => n.to === pathname)?.label ?? EXTRA_TITLES[pathname] ?? "ScamShield AI";

  useEffect(() => { setOpen(false); window.scrollTo(0, 0); }, [pathname]);
  useEffect(() => {
    if (!open) return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const onKey = (e) => e.key === "Escape" && setOpen(false);
    document.addEventListener("keydown", onKey);
    return () => {
      document.body.style.overflow = prev;
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  return (
    <div className="min-h-screen">
      <Sidebar open={open} onClose={() => setOpen(false)} />
      <div className="lg:pl-64">
        <header className="sticky top-0 z-30 flex h-16 items-center gap-3 border-b border-edge bg-surface/95 px-4 backdrop-blur-md sm:px-6">
          <button onClick={() => setOpen(true)} className="flex h-10 w-10 items-center justify-center rounded-lg text-ink hover:bg-raised lg:hidden"
            aria-label="Open menu" aria-expanded={open} aria-controls="app-sidebar">
            <Icon name="menu" />
          </button>
          <h1 className="truncate font-display text-lg font-bold text-ink">{title}</h1>
          <div className="ml-auto flex items-center gap-4">
            <div className="hidden sm:block"><BackendStatus /></div>
            <span className="flex h-9 w-9 items-center justify-center rounded-full border border-edge-strong bg-raised text-primary" title={user?.email ?? "Signed in"} aria-label={`Signed in as ${user?.full_name ?? "student"}`}>
              {user?.full_name ? <span className="text-sm font-bold text-primary">{user.full_name.trim()[0].toUpperCase()}</span> : <Icon name="user" className="h-[18px] w-[18px]" />}
            </span>
          </div>
        </header>
        <main key={pathname} className="page-enter mx-auto max-w-6xl px-4 py-6 sm:px-6 sm:py-8"><Outlet /></main>
      </div>
    </div>
  );
}
