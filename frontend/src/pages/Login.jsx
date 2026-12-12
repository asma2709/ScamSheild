import { useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import Button from "../components/ui/Button.jsx";
import FormInput from "../components/ui/FormInput.jsx";
import Icon from "../components/ui/Icon.jsx";
import Modal from "../components/ui/Modal.jsx";
import { isEmail, validateLogin } from "../utils/validation.js";
import { useAuth } from "../context/AuthContext.jsx";
import { getErrorMessage } from "../services/api.js";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ email: location.state?.email ?? "", password: "", remember: false });
  const [errors, setErrors] = useState({});
  const [submitted, setSubmitted] = useState(false);
  const [loading, setLoading] = useState(false);
  const [serverError, setServerError] = useState("");
  const [forgotOpen, setForgotOpen] = useState(false);
  const [resetEmail, setResetEmail] = useState("");
  const [resetError, setResetError] = useState("");
  const [resetNotice, setResetNotice] = useState("");
  const busy = useRef(false); // blocks double submits before React re-renders
  const justRegistered = Boolean(location.state?.registered);

  const update = (field) => (e) => {
    const value = field === "remember" ? e.target.checked : e.target.value;
    const next = { ...form, [field]: value };
    setForm(next);
    setServerError("");
    if (submitted) setErrors(validateLogin(next));
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    if (busy.current) return;
    setSubmitted(true);
    const errs = validateLogin(form);
    setErrors(errs);
    if (Object.keys(errs).length) return;
    busy.current = true;
    setLoading(true);
    setServerError("");
    try {
      await login(form);
      navigate(location.state?.from?.pathname ?? "/dashboard", { replace: true });
    } catch (err) {
      setServerError(getErrorMessage(err, "Could not log in. Please try again."));
      busy.current = false;
      setLoading(false);
    }
  };

  return (
    <>
      <h1 className="text-3xl font-bold text-ink">Welcome back</h1>
      <p className="mt-2 text-dim">Log in to see your checks and saved reports.</p>
      <form onSubmit={onSubmit} noValidate className="mt-8 space-y-5">
        <FormInput id="email" label="Email address" type="email" icon="mail" autoComplete="email" value={form.email} onChange={update("email")} error={errors.email} placeholder="name@college.edu" />
        <FormInput id="password" label="Password" type="password" icon="lock" autoComplete="current-password" value={form.password} onChange={update("password")} error={errors.password} />
        <div className="flex items-center justify-between gap-4">
          <label className="flex cursor-pointer items-center gap-2 text-sm text-dim">
            <input type="checkbox" checked={form.remember} onChange={update("remember")} className="h-4 w-4 rounded border-edge-strong accent-primary" />
            Remember me
          </label>
          <button type="button" onClick={() => { setResetEmail(form.email); setResetError(""); setResetNotice(""); setForgotOpen(true); }}
            className="text-sm font-semibold text-primary hover:underline">
            Forgot password?
          </button>
        </div>
        {justRegistered && !serverError && (
          <div role="status" className="flex gap-3 rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm">
            <Icon name="check" className="mt-0.5 h-[18px] w-[18px] shrink-0 text-low" />
            <p className="text-ink">Account created. Log in to continue.</p>
          </div>
        )}
        {serverError && (
          <div role="alert" className="flex gap-3 rounded-lg border border-red-200 bg-red-50 p-4 text-sm">
            <Icon name="alert" className="mt-0.5 h-[18px] w-[18px] shrink-0 text-high" />
            <p className="text-ink">{serverError}</p>
          </div>
        )}
        <Button type="submit" className="w-full" size="lg" disabled={loading} aria-busy={loading}>{loading ? "Logging in…" : "Log in"}</Button>
      </form>
      <p className="mt-6 text-center text-sm text-dim">
        New to ScamShield? <Link to="/register" className="font-semibold text-primary hover:underline">Create an account</Link>
      </p>

      <Modal open={forgotOpen} title="Reset your password"
        description="Enter your registered student email address to request a password reset."
        onClose={() => setForgotOpen(false)}>
        <form onSubmit={(e) => {
          e.preventDefault();
          const err = !resetEmail.trim()
            ? "Enter your email address."
            : !isEmail(resetEmail)
              ? "Enter a valid email address."
              : "";
          setResetError(err);
          setResetNotice(err ? "" : "Your email is valid, but password reset is not connected to a backend endpoint yet. No email was sent.");
        }} noValidate className="space-y-4">
          <FormInput id="reset-email" label="Email address" type="email" icon="mail" value={resetEmail}
            onChange={(e) => { setResetEmail(e.target.value); setResetError(""); setResetNotice(""); }}
            error={resetError} placeholder="name@college.edu" />
          {resetNotice && (
            <div role="status" className="flex gap-2.5 rounded-lg border border-edge-strong bg-raised p-3 text-sm text-ink">
              <Icon name="info" className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
              <p>{resetNotice}</p>
            </div>
          )}
          <div className="flex justify-end gap-2.5 pt-2">
            <Button variant="ghost" onClick={() => setForgotOpen(false)}>Close</Button>
            <Button type="submit">Request reset</Button>
          </div>
        </form>
      </Modal>
    </>
  );
}
