import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import Logo from "./Logo.jsx";
import Button from "./ui/Button.jsx";
import Icon from "./ui/Icon.jsx";
import { useAuth } from "../context/AuthContext.jsx";

const LINKS = [
  { label: "Home", to: "/" },
  { label: "How It Works", to: "/#how-it-works" },
  { label: "Features", to: "/#features" },
  { label: "About", to: "/#about" },
];

export default function Navbar() {
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const { isAuthenticated } = useAuth();
  useEffect(() => setOpen(false), [location.pathname, location.hash]);

  return (
    <header className="sticky top-0 z-40 border-b border-edge bg-surface/95 backdrop-blur-md">
      <nav className="mx-auto flex h-[4.25rem] max-w-7xl items-center justify-between gap-6 px-5 sm:px-6" aria-label="Main">
        <div className="flex items-center gap-8 lg:gap-10">
          <Logo />
          <ul className="hidden items-center gap-6 md:flex lg:gap-8">
            {LINKS.map((l) => (
              <li key={l.label}>
                <Link to={l.to} className="inline-flex items-center py-2 text-[0.9375rem] font-semibold text-dim transition-colors hover:text-primary">
                  {l.label}
                </Link>
              </li>
            ))}
          </ul>
        </div>

        <div className="hidden items-center gap-3 md:flex">
          {isAuthenticated ? (
            <Button to="/dashboard" size="sm">Open dashboard</Button>
          ) : (
            <>
              <Button to="/login" variant="ghost" size="sm">Login</Button>
              <Button to="/register" size="sm">Get Started</Button>
            </>
          )}
        </div>

        <button onClick={() => setOpen((o) => !o)} className="flex h-10 w-10 items-center justify-center rounded-lg text-ink hover:bg-raised md:hidden"
          aria-expanded={open} aria-controls="mobile-nav" aria-label={open ? "Close menu" : "Open menu"}>
          <Icon name={open ? "x" : "menu"} />
        </button>
      </nav>

      {open && (
        <div id="mobile-nav" className="border-t border-edge bg-surface px-5 py-4 md:hidden">
          <ul className="flex flex-col gap-1">
            {LINKS.map((l) => (
              <li key={l.label}>
                <Link to={l.to} className="block rounded-lg px-3 py-2.5 text-sm font-semibold text-dim hover:bg-raised hover:text-primary">
                  {l.label}
                </Link>
              </li>
            ))}
          </ul>
          <div className="mt-4 grid grid-cols-2 gap-3 border-t border-edge pt-4">
            {isAuthenticated ? (
              <Button to="/dashboard" className="col-span-2">Open dashboard</Button>
            ) : (
              <>
                <Button to="/login" variant="secondary">Login</Button>
                <Button to="/register">Get Started</Button>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
