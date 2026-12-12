import { lazy, Suspense } from "react";
import { Route, Routes } from "react-router-dom";
import MainLayout from "./layouts/MainLayout.jsx";
import AuthLayout from "./layouts/AuthLayout.jsx";
import DashboardLayout from "./layouts/DashboardLayout.jsx";
import LoadingState from "./components/ui/LoadingState.jsx";
import { ProtectedRoute, PublicOnlyRoute } from "./components/RouteGuards.jsx";
import Landing from "./pages/Landing.jsx";
import NotFound from "./pages/NotFound.jsx";

// App pages are code-split so the landing page loads fast (Recharts stays out of the first bundle).
const Login = lazy(() => import("./pages/Login.jsx"));
const Register = lazy(() => import("./pages/Register.jsx"));
const Dashboard = lazy(() => import("./pages/Dashboard.jsx"));
const Analyze = lazy(() => import("./pages/Analyze.jsx"));
const Results = lazy(() => import("./pages/Results.jsx"));
const History = lazy(() => import("./pages/History.jsx"));
const Saved = lazy(() => import("./pages/Saved.jsx"));
const Profile = lazy(() => import("./pages/Profile.jsx"));

// Private pages sit behind <ProtectedRoute>; /login and /register behind <PublicOnlyRoute>.
export default function App() {
  return (
    <Suspense fallback={<LoadingState label="Loading page…" className="min-h-screen" />}>
      <Routes>
        <Route element={<MainLayout />}>
          <Route path="/" element={<Landing />} />
          <Route path="*" element={<NotFound />} />
        </Route>
        <Route element={<PublicOnlyRoute />}>
          <Route element={<AuthLayout />}>
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
          </Route>
        </Route>
        <Route element={<ProtectedRoute />}>
          <Route element={<DashboardLayout />}>
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/analyze" element={<Analyze />} />
            <Route path="/results" element={<Results />} />
            <Route path="/history" element={<History />} />
            <Route path="/saved" element={<Saved />} />
            <Route path="/profile" element={<Profile />} />
            <Route path="/settings" element={<Profile />} />
          </Route>
        </Route>
      </Routes>
    </Suspense>
  );
}
