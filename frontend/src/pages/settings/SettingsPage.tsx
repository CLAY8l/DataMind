import { LogOut, Moon, Sun, UserRound } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { PageHeader } from "../../components/layout/PageHeader";
import { Button } from "../../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../../components/ui/card";
import { useAuth } from "../../contexts/AuthContext";
import { useTheme } from "../../contexts/ThemeContext";

export function SettingsPage() {
  const { user, signOut } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();

  async function logout() {
    await signOut();
    navigate("/login");
  }

  return (
    <>
      <PageHeader eyebrow="Workspace" title="Settings" description="Review your account and DataMind appearance preferences." />
      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Profile</CardTitle>
            <p className="mt-1 text-xs text-slate-500">Information provided by the Auth Service.</p>
          </CardHeader>
          <CardContent className="pt-4">
            <div className="flex items-center gap-4">
              <span className="flex h-12 w-12 items-center justify-center rounded-full bg-brand-50 text-brand-600">
                <UserRound className="h-5 w-5" />
              </span>
              <div className="min-w-0">
                <p className="font-semibold text-slate-800">{user?.full_name ?? "DataMind user"}</p>
                <p className="truncate text-sm text-slate-500">{user?.email ?? "Email unavailable"}</p>
              </div>
            </div>
            <dl className="mt-5 grid grid-cols-2 gap-4 border-t border-slate-100 pt-5 text-sm">
              <div>
                <dt className="text-xs text-slate-400">Session</dt>
                <dd className="mt-1 font-medium text-slate-700">{user ? "Authenticated" : "Unavailable"}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-400">User ID</dt>
                <dd className="mt-1 truncate font-medium text-slate-700">{user?.id ?? "Unavailable"}</dd>
              </div>
            </dl>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Appearance</CardTitle>
            <p className="mt-1 text-xs text-slate-500">Choose your preferred workspace theme.</p>
          </CardHeader>
          <CardContent className="pt-4">
            <button
              onClick={toggleTheme}
              className="flex w-full items-center justify-between rounded-xl border border-slate-200 p-4 text-left hover:bg-slate-50"
            >
              <span className="flex items-center gap-3">
                <span className="rounded-lg bg-slate-100 p-2 text-slate-600">
                  {theme === "light" ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
                </span>
                <span>
                  <span className="block text-sm font-semibold text-slate-800">{theme === "light" ? "Dark" : "Light"} theme</span>
                  <span className="block text-xs text-slate-500">Currently using {theme} mode</span>
                </span>
              </span>
              <span className="text-sm text-brand-600">Switch</span>
            </button>
            <div className="mt-5 border-t border-slate-100 pt-5">
              <Button variant="outline" onClick={logout}>
                <LogOut className="h-4 w-4" />
                Sign out
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    </>
  );
}
