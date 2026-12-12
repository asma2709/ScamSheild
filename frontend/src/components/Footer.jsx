import { Link } from "react-router-dom";
import Logo from "./Logo.jsx";

const COLS = [
  { title: "Product", links: [["Features", "/#features"], ["How it works", "/#how-it-works"], ["Check an opportunity", "/analyze"]] },
  { title: "Account", links: [["Log in", "/login"], ["Create account", "/register"], ["Dashboard", "/dashboard"]] },
  { title: "Stay safe", links: [["Why ScamShield", "/#about"], ["Report history", "/history"], ["Saved reports", "/saved"]] },
];

export default function Footer() {
  return (
    <footer className="border-t border-edge bg-surface">
      <div className="mx-auto grid max-w-7xl gap-10 px-5 py-12 md:grid-cols-[1.4fr_repeat(3,1fr)]">
        <div>
          <Logo />
          <p className="mt-4 max-w-xs text-sm text-dim">
            Helps students check job, internship and hackathon offers for signs of fraud before they apply or pay.
          </p>
        </div>
        {COLS.map((c) => (
          <div key={c.title}>
            <h2 className="font-body text-sm font-bold text-ink">{c.title}</h2>
            <ul className="mt-3 space-y-2">
              {c.links.map(([label, to]) => (
                <li key={label}><Link to={to} className="text-sm text-dim hover:text-primary">{label}</Link></li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <div className="border-t border-edge">
        <p className="mx-auto max-w-7xl px-5 py-5 text-xs text-faint">
          © 2026 ScamShield AI, a student safety project. Results are guidance only; always confirm an offer through the organisation’s official channels.
        </p>
      </div>
    </footer>
  );
}
