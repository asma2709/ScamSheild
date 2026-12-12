import { Link } from "react-router-dom";
import { APP_NAME } from "../utils/constants.js";

export default function Logo({ to = "/", className = "" }) {
  return (
    <Link to={to} className={`flex items-center gap-2.5 font-display text-lg font-bold text-ink ${className}`}>
      <svg viewBox="0 0 32 32" className="h-8 w-8 shrink-0" aria-hidden="true">
        <defs>
          <linearGradient id="cream-shield" x1="4" y1="2" x2="28" y2="30" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#A47745" />
            <stop offset="100%" stopColor="#89633A" />
          </linearGradient>
        </defs>
        <path d="M16 2 4 7v8c0 7.2 5.1 13.3 12 15 6.9-1.7 12-7.8 12-15V7L16 2z" fill="url(#cream-shield)" />
        <path d="m10.5 16 4 4 7-8" stroke="#FFFCF7" strokeWidth="2.6" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <span>ScamShield <span className="text-primary">AI</span></span>
      <span className="sr-only">{APP_NAME} home</span>
    </Link>
  );
}
