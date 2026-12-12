import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import Button from "../components/ui/Button.jsx";
import FormInput from "../components/ui/FormInput.jsx";
import Icon from "../components/ui/Icon.jsx";
import Modal from "../components/ui/Modal.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { usePreferences } from "../context/PreferencesContext.jsx";
import { useToast } from "../context/ToastContext.jsx";
import { changePasswordRequest, deleteAccountRequest, getProfileRequest, updateProfileRequest } from "../services/profileService.js";
import { cn } from "../utils/cn.js";
import { LANGUAGES } from "../utils/constants.js";
import { passwordStrength } from "../utils/validation.js";

function Toggle({ id, label, description, checked, onChange }) {
  return (
    <div className="flex items-start justify-between gap-4 py-4">
      <div><label htmlFor={id} className="font-semibold text-ink">{label}</label><p className="text-sm text-dim">{description}</p></div>
      <button id={id} type="button" role="switch" aria-checked={checked} onClick={() => onChange(!checked)}
        className={cn("relative h-6 w-11 shrink-0 rounded-full transition-colors", checked ? "bg-primary" : "bg-edge-strong")}>
        <span className={cn("absolute top-0.5 left-0.5 h-5 w-5 rounded-full bg-surface shadow-2xs transition-transform", checked && "translate-x-5")} />
      </button>
    </div>
  );
}

const memberSince = (iso) => new Date(iso).toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });
const languageLabel = (code) => LANGUAGES.find((l) => l.value === code)?.label ?? code;

export default function Profile() {
  const { user, logout } = useAuth();
  const notify = useToast();
  const navigate = useNavigate();
  const onLogout = async () => { await logout(); navigate("/login", { replace: true }); };
  const { language, setLanguage, t } = usePreferences();

  const [info, setInfo] = useState({ institution: "", course: "", year: "" });
  const [savingInfo, setSavingInfo] = useState(false);
  const [infoNotice, setInfoNotice] = useState("");
  const [prefs, setPrefs] = useState({ autoSave: true, voiceRead: false, emailAlerts: false });

  // Change password modal state
  const [pwOpen, setPwOpen] = useState(false);
  const [pwForm, setPwForm] = useState({ current: "", next: "", confirm: "" });
  const [pwErrors, setPwErrors] = useState({});
  const [pwNotice, setPwNotice] = useState("");
  const [pwSaving, setPwSaving] = useState(false);

  // Delete account modal state
  const [delOpen, setDelOpen] = useState(false);
  const [delConfirmText, setDelConfirmText] = useState("");
  const [delNotice, setDelNotice] = useState("");
  const [delSaving, setDelSaving] = useState(false);

  useEffect(() => {
    let cancelled = false;
    getProfileRequest()
      .then((p) => {
        if (cancelled) return;
        setInfo({
          institution: p.institution || "",
          course: p.course || "",
          year: p.year_of_study || "",
        });
        if (p.preferences) {
          setPrefs({
            autoSave: Boolean(p.preferences.auto_save),
            voiceRead: Boolean(p.preferences.voice_read),
            emailAlerts: Boolean(p.preferences.email_alerts),
          });
        }
        if (p.preferred_language) setLanguage(p.preferred_language);
      })
      .catch(() => { /* keep initial defaults if offline */ });
    return () => { cancelled = true; };
  }, [setLanguage]);

  const updateInfo = (f) => (e) => { setInfo({ ...info, [f]: e.target.value }); setInfoNotice(""); };

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setSavingInfo(true);
    setInfoNotice("");
    try {
      await updateProfileRequest({
        institution: info.institution,
        course: info.course,
        year_of_study: info.year,
        preferred_language: language,
        preferences: {
          auto_save: prefs.autoSave,
          voice_read: prefs.voiceRead,
          email_alerts: prefs.emailAlerts,
        },
      });
      setInfoNotice("Your profile details and preferences have been saved.");
      notify({ type: "success", title: "Profile updated", message: "Saved to your account." });
    } catch (err) {
      setInfoNotice(err.response?.data?.detail || "Could not save profile changes.");
    } finally {
      setSavingInfo(false);
    }
  };

  const handleLanguageChange = async (code) => {
    setLanguage(code);
    try {
      await updateProfileRequest({ preferred_language: code });
    } catch { /* saved locally via PreferencesContext */ }
  };

  const handlePrefToggle = async (key, value) => {
    const next = { ...prefs, [key]: value };
    setPrefs(next);
    try {
      await updateProfileRequest({
        preferences: {
          auto_save: next.autoSave,
          voice_read: next.voiceRead,
          email_alerts: next.emailAlerts,
        },
      });
    } catch { /* ignore transient error */ }
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    const errs = {};
    if (!pwForm.current) errs.current = "Enter your current password.";
    if (pwForm.next.length < 8) errs.next = "New password must be at least 8 characters.";
    else if (!/[A-Za-z]/.test(pwForm.next) || !/\d/.test(pwForm.next)) errs.next = "Include at least one letter and one number.";
    if (pwForm.confirm !== pwForm.next) errs.confirm = "Passwords do not match.";
    setPwErrors(errs);
    if (Object.keys(errs).length) { setPwNotice(""); return; }

    setPwSaving(true);
    setPwNotice("");
    try {
      const res = await changePasswordRequest({
        currentPassword: pwForm.current,
        newPassword: pwForm.next,
        confirmPassword: pwForm.confirm,
      });
      notify({ type: "success", title: "Password updated", message: res.message });
      setPwOpen(false);
    } catch (err) {
      setPwNotice(err.response?.data?.detail || "Could not update password.");
    } finally {
      setPwSaving(false);
    }
  };

  const handleDeleteAccount = async (e) => {
    e.preventDefault();
    if (delConfirmText !== "DELETE" || delSaving) return;
    setDelSaving(true);
    setDelNotice("");
    try {
      await deleteAccountRequest(delConfirmText);
      notify({ type: "info", title: "Account deleted", message: "Your account and records were removed." });
      await logout();
      navigate("/login", { replace: true });
    } catch (err) {
      setDelNotice(err.response?.data?.detail || "Could not delete account.");
      setDelSaving(false);
    }
  };

  const pwStrength = passwordStrength(pwForm.next);
  const STRENGTH = ["Too weak", "Weak", "Fair", "Good", "Strong"];
  const STRENGTH_COLOR = ["bg-high", "bg-high", "bg-medium", "bg-low", "bg-low"];

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-semibold tracking-wider text-primary uppercase">{t("profile_eyebrow")}</p>
        <h2 className="mt-1 text-2xl font-bold text-ink sm:text-3xl">{t("profile_title")}</h2>
        <p className="mt-1 text-dim">{t("profile_subtitle")}</p>
      </div>

      <div className="grid gap-6 lg:grid-cols-[19rem_1fr]">
        <section className="arctic-card h-fit rounded-2xl border border-edge bg-surface p-6 text-center">
          <span className="mx-auto flex h-20 w-20 items-center justify-center rounded-full border border-edge-strong bg-raised text-primary">
            <Icon name="user" className="h-9 w-9" />
          </span>
          <h3 className="mt-4 text-xl font-bold break-words text-ink">{user.full_name}</h3>
          <p className="text-sm break-all text-dim">{user.email}</p>
          <p className="mt-3 inline-block rounded-full border border-low/30 bg-low/12 px-3 py-0.5 text-xs font-semibold text-low">
            Signed in
          </p>
          <dl className="mt-5 space-y-2 border-t border-edge pt-4 text-left text-sm">
            <div className="flex justify-between gap-3"><dt className="text-dim">Member since</dt><dd className="font-medium text-ink">{memberSince(user.created_at)}</dd></div>
            <div className="flex justify-between gap-3"><dt className="text-dim">Language</dt><dd className="font-medium text-ink">{languageLabel(language || user.preferred_language)}</dd></div>
          </dl>
          <Button variant="secondary" icon="logout" className="mt-6 w-full" onClick={onLogout}>{t("btn_logout")}</Button>
        </section>

        <div className="space-y-6">
          <form onSubmit={handleSaveProfile} className="arctic-card rounded-2xl border border-edge bg-surface p-5 sm:p-6">
            <h3 className="text-lg font-bold text-ink">{t("profile_info_heading")}</h3>
            <p className="mt-1 text-sm text-dim">Your account identity and academic details.</p>
            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              <FormInput id="p-name" label="Full name" value={user.full_name} readOnly />
              <FormInput id="p-email" label="Email address" value={user.email} readOnly />
              <FormInput id="p-inst" label="College or university" value={info.institution} onChange={updateInfo("institution")} placeholder="e.g. PSG College of Technology" />
              <FormInput id="p-course" label="Course" value={info.course} onChange={updateInfo("course")} placeholder="e.g. B.E. Computer Science" />
              <div>
                <label htmlFor="p-year" className="mb-1.5 block text-sm font-semibold text-ink">Year of study</label>
                <select id="p-year" value={info.year} onChange={updateInfo("year")} className="h-11 w-full rounded-lg border border-edge bg-input px-3 text-ink focus:border-primary focus:outline-none">
                  <option value="">Select year</option>
                  {["1st year", "2nd year", "3rd year", "4th year", "Postgraduate", "Graduated"].map((y) => <option key={y}>{y}</option>)}
                </select>
              </div>
            </div>
            {infoNotice && (
              <div role="status" className="mt-4 flex gap-2.5 rounded-lg border border-edge-strong bg-raised p-3 text-sm text-ink">
                <Icon name="info" className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                <p>{infoNotice}</p>
              </div>
            )}
            <div className="mt-6 flex justify-end">
              <Button type="submit" disabled={savingInfo}>{savingInfo ? "Saving…" : t("btn_save_changes")}</Button>
            </div>
          </form>

          <section className="arctic-card rounded-2xl border border-edge bg-surface p-5 sm:p-6">
            <h3 className="text-lg font-bold text-ink">{t("profile_lang_heading")}</h3>
            <p className="mt-1 text-sm text-dim">Used for results, navigation, and the voice assistant.</p>
            <div role="radiogroup" aria-label="Preferred language" className="mt-4 flex flex-wrap gap-3">
              {LANGUAGES.map((l) => (
                <button key={l.value} type="button" role="radio" aria-checked={language === l.value} onClick={() => handleLanguageChange(l.value)}
                  className={cn("rounded-lg border px-4 py-2.5 font-semibold transition-colors",
                    language === l.value ? "border-primary bg-raised text-primary" : "border-edge text-dim hover:border-edge-strong hover:text-ink")}>
                  {l.label}
                </button>
              ))}
            </div>
          </section>

          <section className="arctic-card rounded-2xl border border-edge bg-surface p-5 sm:p-6">
            <h3 className="text-lg font-bold text-ink">{t("profile_prefs_heading")}</h3>
            <p className="mt-1 text-sm text-dim">Control how your analyses and safety alerts behave.</p>
            <div className="mt-2 divide-y divide-edge">
              <Toggle id="t-save" label="Save every analysis" description="Keep each check in your history automatically." checked={prefs.autoSave} onChange={(v) => handlePrefToggle("autoSave", v)} />
              <Toggle id="t-voice" label="Read results aloud" description="Play the summary after each analysis." checked={prefs.voiceRead} onChange={(v) => handlePrefToggle("voiceRead", v)} />
              <Toggle id="t-email" label="Email safety tips" description="Occasional tips about new scam patterns." checked={prefs.emailAlerts} onChange={(v) => handlePrefToggle("emailAlerts", v)} />
            </div>
          </section>

          <section className="arctic-card rounded-2xl border border-edge bg-surface p-5 sm:p-6">
            <h3 className="text-lg font-bold text-ink">{t("profile_security_heading")}</h3>
            <p className="mt-1 text-sm text-dim">Manage your password or permanent account removal.</p>
            <div className="mt-4 flex flex-wrap gap-3">
              <Button variant="secondary" icon="lock" onClick={() => { setPwForm({ current: "", next: "", confirm: "" }); setPwErrors({}); setPwNotice(""); setPwOpen(true); }}>
                {t("btn_change_password")}
              </Button>
              <Button variant="ghost" icon="trash" onClick={() => { setDelConfirmText(""); setDelNotice(""); setDelOpen(true); }}>
                {t("btn_delete_account")}
              </Button>
            </div>
          </section>
        </div>
      </div>

      {/* Change Password Modal */}
      <Modal open={pwOpen} title="Change password" description="Choose a strong password with at least 8 characters, a letter, and a number." onClose={() => setPwOpen(false)}>
        <form onSubmit={handleChangePassword} noValidate className="space-y-4">
          <FormInput id="pw-current" label="Current password" type="password" icon="lock" value={pwForm.current}
            onChange={(e) => { setPwForm({ ...pwForm, current: e.target.value }); setPwErrors({ ...pwErrors, current: "" }); }} error={pwErrors.current} />
          <div>
            <FormInput id="pw-next" label="New password" type="password" icon="lock" value={pwForm.next}
              onChange={(e) => { setPwForm({ ...pwForm, next: e.target.value }); setPwErrors({ ...pwErrors, next: "" }); }} error={pwErrors.next} />
            {pwForm.next && (
              <div className="mt-2 flex items-center gap-3">
                <div className="flex flex-1 gap-1">
                  {[0, 1, 2, 3].map((i) => <span key={i} className={cn("h-1 flex-1 rounded-full", i < pwStrength ? STRENGTH_COLOR[pwStrength] : "bg-raised")} />)}
                </div>
                <span className="w-16 text-right text-xs text-dim">{STRENGTH[pwStrength]}</span>
              </div>
            )}
          </div>
          <FormInput id="pw-confirm" label="Confirm new password" type="password" icon="lock" value={pwForm.confirm}
            onChange={(e) => { setPwForm({ ...pwForm, confirm: e.target.value }); setPwErrors({ ...pwErrors, confirm: "" }); }} error={pwErrors.confirm} />
          {pwNotice && (
            <div role="status" className="flex gap-2.5 rounded-lg border border-high/30 bg-high/10 p-3 text-sm text-high">
              <Icon name="alert" className="mt-0.5 h-4 w-4 shrink-0" />
              <p>{pwNotice}</p>
            </div>
          )}
          <div className="flex justify-end gap-2.5 pt-2">
            <Button variant="ghost" onClick={() => setPwOpen(false)}>Cancel</Button>
            <Button type="submit" disabled={pwSaving}>{pwSaving ? "Updating…" : "Update password"}</Button>
          </div>
        </form>
      </Modal>

      {/* Delete Account Confirmation Modal */}
      <Modal open={delOpen} title="Delete your account?" description="This permanently removes your account, analyses, and saved reports." onClose={() => setDelOpen(false)}>
        <form onSubmit={handleDeleteAccount} className="space-y-4">
          <FormInput id="del-confirm" label='Type "DELETE" to confirm' value={delConfirmText}
            onChange={(e) => { setDelConfirmText(e.target.value); setDelNotice(""); }} placeholder="DELETE" />
          {delNotice && (
            <div role="status" className="flex gap-2.5 rounded-lg border border-high/30 bg-high/10 p-3 text-sm text-high">
              <Icon name="alert" className="mt-0.5 h-4 w-4 shrink-0" />
              <p>{delNotice}</p>
            </div>
          )}
          <div className="flex justify-end gap-2.5 pt-2">
            <Button variant="ghost" onClick={() => setDelOpen(false)}>Cancel</Button>
            <Button type="submit" variant="danger" disabled={delConfirmText !== "DELETE" || delSaving}>{delSaving ? "Deleting…" : "Delete account"}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
