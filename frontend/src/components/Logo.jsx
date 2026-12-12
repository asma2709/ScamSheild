import { Link } from "react-router-dom";
import { APP_NAME } from "../utils/constants.js";

export default function Logo({ to = "/", className = "" }) {
  return (
    <Link to={to} className={`flex items-center gap-2.5 font-display text-lg font-bold text-ink ${className}`}>
      <svg viewBox="0 0 32 32" className="h-8 w-8 shrink-0" aria-hidden="true">
        <defs>
          <linearGradient id="arctic-shield" x1="4" y1="2" x2="28" y2="30" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#2563EB" />
            <stop offset="100%" stopColor="#06B6D4" />
          </linearGradient>
        </defs>
        <path d="M16 2 4 7v8c0 7.2 5.1 13.3 12 15 6.9-1.7 12-7.8 12-15V7L16 2z" fill="url(#arctic-shield)" />
        <path d="m10.5 16 4 4 7-8" stroke="#FFFFFF" strokeWidth="2.6" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <span>ScamShield <span className="bg-gradient-to-r from-primary to-cyan bg-clip-text text-transparent">AI</span></span>
      <span className="sr-only">{APP_NAME} home</span>
    </Link>
  );
}
