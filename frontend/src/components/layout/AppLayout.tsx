import {
  BarChart3,
  Bot,
  ChevronDown,
  Command,
  Database,
  FileChartColumn,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Sun,
  X,
} from "lucide-react";
import { useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../../contexts/AuthContext";
import { DatasetProvider } from "../../contexts/DatasetContext";
import { useTheme } from "../../contexts/ThemeContext";
import { Brand } from "./Brand";

const navigation = [
  { label: "Overview", to: "/", icon: LayoutDashboard },
  { label: "Datasets", to: "/datasets", icon: Database },
  { label: "AI Assistant", to: "/assistant", icon: Bot },
  { label: "BI Dashboard", to: "/dashboard", icon: BarChart3 },
  { label: "Reports", to: "/reports", icon: FileChartColumn },
];

export function AppLayout() {
  const { user, signOut } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [menuOpen, setMenuOpen] = useState(false);
  const [accountOpen, setAccountOpen] = useState(false);
  const [signOutError, setSignOutError] = useState("");
  const location = useLocation();
  const navigate = useNavigate();

  const logout = async () => {
    try {
      await signOut();
      navigate("/login");
    } catch {
      setSignOutError("Could not reach the auth service; your local session ended.");
      navigate("/login");
    }
  };

  const title =
    navigation.find((item) => item.to === location.pathname)?.label ?? "Workspace";

  return (
    <DatasetProvider>
      <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-[#101522] dark:text-slate-100">
        <aside className="fixed inset-y-0 left-0 z-30 hidden w-[252px] flex-col bg-navy-950 text-white lg:flex">
          <div className="flex h-[76px] items-center border-b border-white/10 px-6">
            <Brand inverse />
          </div>
          <div className="px-4 pt-7">
            <p className="px-3 text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-500">
              Workspace
            </p>
            <nav className="mt-3 space-y-1">
              {navigation.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === "/"}
                  className={({ isActive }) =>
                    `group flex items-center gap-3 rounded-lg px-3 py-2.5 text-[13px] font-medium transition ${
                      isActive
                        ? "bg-brand-600 text-white shadow-md shadow-blue-950/30"
                        : "text-slate-300 hover:bg-white/10 hover:text-white"
                    }`
                  }
                >
                  <item.icon className="h-[18px] w-[18px]" />
                  {item.label}
                </NavLink>
              ))}
            </nav>
          </div>
          <div className="mt-auto p-4">
            <div className="rounded-xl border border-white/10 bg-white/[0.04] p-3.5">
              <div className="mb-2 flex items-center gap-2 text-xs font-semibold text-slate-200">
                <Command className="h-3.5 w-3.5 text-violet-300" />
                Data workspace
              </div>
              <p className="text-[11px] leading-5 text-slate-400">
                Analyze and explore your business data in one place.
              </p>
            </div>
            <p className="mt-4 px-2 text-[10px] text-slate-600">DATAMIND · 1.0</p>
          </div>
        </aside>

        {menuOpen && (
          <div className="fixed inset-0 z-50 flex lg:hidden">
            <button
              className="absolute inset-0 bg-slate-950/50"
              onClick={() => setMenuOpen(false)}
              aria-label="Close navigation"
            />
            <aside className="relative flex w-[280px] flex-col bg-navy-950 text-white">
              <div className="flex h-[76px] items-center justify-between border-b border-white/10 px-5">
                <Brand inverse />
                <button
                  onClick={() => setMenuOpen(false)}
                  aria-label="Close menu"
                  className="rounded-lg p-2 text-slate-300 hover:bg-white/10"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
              <nav className="space-y-1 p-4">
                {navigation.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.to === "/"}
                    onClick={() => setMenuOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-3 rounded-lg px-3 py-3 text-sm font-medium ${
                        isActive
                          ? "bg-brand-600 text-white"
                          : "text-slate-300 hover:bg-white/10"
                      }`
                    }
                  >
                    <item.icon className="h-5 w-5" />
                    {item.label}
                  </NavLink>
                ))}
              </nav>
            </aside>
          </div>
        )}

        <div className="lg:pl-[252px]">
          <header className="sticky top-0 z-20 flex h-[76px] items-center justify-between border-b border-slate-200/80 bg-white/90 px-4 backdrop-blur-xl dark:border-white/10 dark:bg-[#171e2e]/90 sm:px-7 lg:px-9">
            <div className="flex items-center gap-3">
              <button
                onClick={() => setMenuOpen(true)}
                className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
                aria-label="Open navigation"
              >
                <Menu className="h-5 w-5" />
              </button>
              <div className="hidden text-sm font-semibold text-slate-800 dark:text-slate-100 sm:block">
                {title}
              </div>
              <span className="hidden h-4 w-px bg-slate-200 sm:block" />
              <div className="hidden items-center gap-2 text-xs text-slate-500 sm:flex">
                <span className="h-2 w-2 rounded-full bg-emerald-500" />
                All systems operational
              </div>
              <div className="lg:hidden">
                <Brand />
              </div>
            </div>
            <div className="flex items-center gap-2.5">
              <button
                onClick={toggleTheme}
                className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 hover:text-slate-800 dark:hover:bg-white/10"
                title={`Switch to ${theme === "light" ? "dark" : "light"} theme`}
                aria-label="Toggle color theme"
              >
                {theme === "light" ? (
                  <Moon className="h-[18px] w-[18px]" />
                ) : (
                  <Sun className="h-[18px] w-[18px]" />
                )}
              </button>
              <div className="relative">
                <button
                  onClick={() => setAccountOpen((open) => !open)}
                  className="flex items-center gap-2.5 rounded-xl p-1.5 pl-2 hover:bg-slate-50 dark:hover:bg-white/5"
                >
                  <span className="flex h-8 w-8 items-center justify-center rounded-full bg-gradient-to-br from-indigo-500 to-violet-500 text-xs font-semibold text-white">
                    {user?.full_name
                      .split(" ")
                      .map((part) => part[0])
                      .join("")
                      .slice(0, 2)
                      .toUpperCase()}
                  </span>
                  <span className="hidden max-w-36 text-left sm:block">
                    <span className="block truncate text-xs font-semibold text-slate-800 dark:text-slate-100">
                      {user?.full_name}
                    </span>
                    <span className="block truncate text-[11px] text-slate-500">
                      {user?.email}
                    </span>
                  </span>
                  <ChevronDown className="hidden h-4 w-4 text-slate-400 sm:block" />
                </button>
                {accountOpen && (
                  <div className="absolute right-0 top-full mt-2 w-56 rounded-xl border border-slate-200 bg-white p-2 shadow-xl dark:border-white/10 dark:bg-navy-900">
                    <div className="px-3 py-2 text-xs text-slate-500">
                      Signed in as <span className="block truncate font-medium">{user?.email}</span>
                    </div>
                    <button
                      onClick={logout}
                      className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-white/10"
                    >
                      <LogOut className="h-4 w-4" />
                      Sign out
                    </button>
                  </div>
                )}
              </div>
            </div>
          </header>
          <main className="mx-auto min-h-[calc(100vh-76px)] max-w-[1480px] px-4 py-7 sm:px-7 lg:px-9 lg:py-9">
            {signOutError && (
              <div className="mb-4 rounded-lg bg-amber-50 px-4 py-3 text-sm text-amber-800">
                {signOutError}
              </div>
            )}
            <Outlet />
          </main>
        </div>
      </div>
    </DatasetProvider>
  );
}
