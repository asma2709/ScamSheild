import Button from "../components/ui/Button.jsx";

export default function NotFound() {
  return (
    <section className="mx-auto flex max-w-3xl flex-col items-start px-5 py-28">
      <p className="font-display text-6xl font-extrabold text-primary">404</p>
      <h1 className="mt-4 text-3xl font-bold text-ink">Page not found</h1>
      <p className="mt-3 text-dim">This address doesn’t match any page in ScamShield AI.</p>
      <div className="mt-8 flex gap-3">
        <Button to="/">Go to the home page</Button>
        <Button to="/dashboard" variant="secondary">Open dashboard</Button>
      </div>
    </section>
  );
}
