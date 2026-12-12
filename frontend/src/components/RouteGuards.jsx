import { Navigate, Outlet, useLocation } from "react-router-dom";
import LoadingState from "./ui/LoadingState.jsx";
import { useAuth } from "../context/AuthContext.jsx";

const Checking = () => <LoadingState label="Checking your session…" className="min-h-screen" />;

/** Wraps private routes. Shows nothing but a spinner until the session check finishes. */
export function ProtectedRoute() {
  const { isAuthenticated, loading } = useAuth();
  const location = useLocation();
  if (loading) return <Checking />;
  if (!isAuthenticated) return <Navigate to="/login" replace state={{ from: location }} />;
  return <Outlet />;
}

/** Wraps /login and /register: signed-in students are sent to the dashboard instead. */
export function PublicOnlyRoute() {
  const { isAuthenticated, loading } = useAuth();
  const location = useLocation();
  if (loading) return <Checking />;
  if (isAuthenticated) return <Navigate to={location.state?.from?.pathname ?? "/dashboard"} replace />;
  return <Outlet />;
}
