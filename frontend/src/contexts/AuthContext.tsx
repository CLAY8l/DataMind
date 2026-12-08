import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { authService } from "../services/auth/authService";
import { setAccessToken } from "../services/api/client";
import type { AuthUser } from "../types/auth";

interface AuthContextValue {
  user: AuthUser | null;
  ready: boolean;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (fullName: string, email: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [ready, setReady] = useState(false);

  const applyAuth = useCallback((response: Awaited<ReturnType<typeof authService.login>>) => {
    setAccessToken(response.access_token);
    setUser(response.user);
  }, []);

  useEffect(() => {
    let active = true;
    const expireSession = () => {
      setAccessToken(null);
      setUser(null);
    };
    window.addEventListener("datamind:session-expired", expireSession);
    authService
      .refresh()
      .then((response) => {
        if (active) applyAuth(response);
      })
      .catch(() => {
        setAccessToken(null);
      })
      .finally(() => {
        if (active) setReady(true);
      });
    return () => {
      active = false;
      window.removeEventListener("datamind:session-expired", expireSession);
    };
  }, [applyAuth]);

  const signIn = useCallback(
    async (email: string, password: string) => {
      applyAuth(await authService.login({ email, password }));
    },
    [applyAuth],
  );

  const signUp = useCallback(
    async (fullName: string, email: string, password: string) => {
      applyAuth(
        await authService.register({
          full_name: fullName,
          email,
          password,
        }),
      );
    },
    [applyAuth],
  );

  const signOut = useCallback(async () => {
    try {
      await authService.logout();
    } finally {
      setAccessToken(null);
      setUser(null);
    }
  }, []);

  const value = useMemo(
    () => ({ user, ready, signIn, signUp, signOut }),
    [user, ready, signIn, signUp, signOut],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used within AuthProvider");
  return value;
}
