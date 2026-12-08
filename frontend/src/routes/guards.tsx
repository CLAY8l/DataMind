import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";
import { LoadingState } from "../components/ui/feedback";

export function ProtectedRoute() {
  const { user, ready } = useAuth();
  if (!ready) return <LoadingState label="Restoring your secure session..." />;
  return user ? <Outlet /> : <Navigate to="/login" replace />;
}

export function GuestRoute() {
  const { user, ready } = useAuth();
  if (!ready) return <LoadingState label="Restoring your secure session..." />;
  return user ? <Navigate to="/" replace /> : <Outlet />;
}
