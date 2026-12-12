import { useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Button from "../components/ui/Button.jsx";
import FormInput from "../components/ui/FormInput.jsx";
import Icon from "../components/ui/Icon.jsx";
import { passwordStrength, validateRegister } from "../utils/validation.js";
import { cn } from "../utils/cn.js";
import { useAuth } from "../context/AuthContext.jsx";
import { getErrorMessage } from "../services/api.js";

const STRENGTH = ["Too weak", "Weak", "Fair", "Good", "Strong"];
const STRENGTH_COLOR = ["bg-high", "bg-high", "bg-medium", "bg-low", "bg-low"];

export default function Register() {
  const [form, setForm] = useState({ name: "", email: "", password: "", confirmPassword: "" });
  const [errors, setErrors] = useState({});
  const [submitted, setSubmitted] = useState(false);
  const [loading, setLoading] = useState(false);
  const [serverError, setServerError] = useState("");
  const busy = useRef(false); // blocks double submits before React re-renders
  const { register } = useAuth();
  const navigate = useNavigate();

  const update = (field) => (e) => {
    const next = { ...form, [field]: e.target.value };
    setForm(next);
    setServerError("");
    if (submitted) setErrors(validateRegister(next));
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    if (busy.current) return;
    setSubmitted(true);
    const errs = validateRegister(form);
    setErrors(errs);
    if (Object.keys(errs).length) return;
    busy.current = true;
    setLoading(true);
    setServerError("");
    try {
      await register(form);
      navigate("/login", { replace: true, state: { registered: true, email: form.email.trim() } });
    } catch (err) {
      setServerError(getErrorMessage(err, "Could not create your account. Please try again."));
      busy.current = false;
      setLoading(false);
    }
  };

  const strength = passwordStrength(form.password);

  return (
    <>
      <h1 className="text-3xl font-bold text-ink">Create your account</h1>
      <p className="mt-2 text-dim">Keep your checks and reports in one private place.</p>
      <form onSubmit={onSubmit} noValidate className="mt-8 space-y-5">
        <FormInput id="name" label="Full name" icon="user" autoComplete="name" value={form.name} onChange={update("name")} error={errors.name} placeholder="Priya Raman" />
        <FormInput id="email" label="Email address" type="email" icon="mail" autoComplete="email" value={form.email} onChange={update("email")} error={errors.email} placeholder="name@college.edu" />
        <div>
          <FormInput id="password" label="Password" type="password" icon="lock" autoComplete="new-password" value={form.password} onChange={update("password")}
            error={errors.password} hint="At least 8 characters, with a letter and a number." />
          {form.password && (
            <div className="mt-2 flex items-center gap-3" aria-live="polite">
              <div className="flex flex-1 gap-1">
                {[0, 1, 2, 3].map((i) => <span key={i} className={cn("h-1 flex-1 rounded-full", i < strength ? STRENGTH_COLOR[strength] : "bg-raised")} />)}
              </div>
              <span className="w-16 text-right text-xs text-dim">{STRENGTH[strength]}</span>
            </div>
          )}
        </div>
        <FormInput id="confirmPassword" label="Confirm password" type="password" icon="lock" autoComplete="new-password" value={form.confirmPassword} onChange={update("confirmPassword")} error={errors.confirmPassword} />

        {serverError && (
          <div role="alert" className="flex gap-3 rounded-lg border border-high/30 bg-high/10 p-4 text-sm">
            <Icon name="alert" className="mt-0.5 h-[18px] w-[18px] shrink-0 text-high" />
            <p className="text-ink">{serverError}</p>
          </div>
        )}
        <Button type="submit" className="w-full" size="lg" disabled={loading} aria-busy={loading}>{loading ? "Creating account…" : "Create account"}</Button>
      </form>
      <p className="mt-6 text-center text-sm text-dim">
        Already have an account? <Link to="/login" className="font-semibold text-primary hover:underline">Log in</Link>
      </p>
    </>
  );
}
