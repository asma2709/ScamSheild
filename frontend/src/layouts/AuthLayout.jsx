import { Outlet } from "react-router-dom";
import Logo from "../components/Logo.jsx";
import Icon from "../components/ui/Icon.jsx";

const POINTS = [
  "See the exact lines in an offer that look suspicious",
  "Check company and recruiter details before you reply",
  "Keep a private history of everything you’ve checked",
];

export default function AuthLayout() {
  return (
    <div className="grid min-h-screen lg:grid-cols-[1fr_1.1fr]">
      <section className="grid-backdrop relative hidden flex-col justify-between border-r border-edge bg-gradient-to-br from-surface via-base to-raised p-12 lg:flex">
        <Logo />
        <div>
          <h2 className="max-w-md text-4xl leading-tight font-bold text-ink">One check before you apply can save you a lot.</h2>
          <ul className="mt-8 space-y-4">
            {POINTS.map((p) => (
              <li key={p} className="flex gap-3 text-dim">
                <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-surface text-primary shadow-xs ring-1 ring-edge"><Icon name="check" className="h-4 w-4" /></span>
                {p}
              </li>
            ))}
          </ul>
        </div>
        <p className="text-sm text-dim">Built for students checking jobs, internships and hackathons.</p>
      </section>
      <main className="flex flex-col px-5 py-8 sm:px-10">
        <div className="lg:hidden"><Logo /></div>
        <div className="flex flex-1 items-center justify-center py-10">
          <div className="w-full max-w-md"><Outlet /></div>
        </div>
      </main>
    </div>
  );
}
