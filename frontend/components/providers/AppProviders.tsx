"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

import { getStoredToken, setStoredToken } from "@/services/apiClient";
import { authService } from "@/services/authService";
import { workspaceService } from "@/services/workspaceService";
import type { User, Workspace } from "@/types";

const ACTIVE_WS_KEY = "commerceops_active_workspace";

interface AuthContextValue {
  user: User | null;
  workspaces: Workspace[];
  activeWorkspace: Workspace | null;
  isLoading: boolean;
  setSession: (token: string, user: User) => Promise<void>;
  logout: () => void;
  selectWorkspace: (workspaceId: string) => void;
  refreshWorkspaces: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AppProviders({ children }: { children: ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 15_000,
            retry: 1,
          },
        },
      }),
  );

  const [user, setUser] = useState<User | null>(null);
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [activeWorkspaceId, setActiveWorkspaceId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const loadWorkspaces = useCallback(async () => {
    const list = await workspaceService.list();
    setWorkspaces(list);
    const saved =
      typeof window !== "undefined" ? window.sessionStorage.getItem(ACTIVE_WS_KEY) : null;
    if (saved && list.some((w) => w.id === saved)) {
      setActiveWorkspaceId(saved);
    } else if (list.length > 0) {
      setActiveWorkspaceId(list[0].id);
      if (typeof window !== "undefined") {
        window.sessionStorage.setItem(ACTIVE_WS_KEY, list[0].id);
      }
    } else {
      setActiveWorkspaceId(null);
    }
  }, []);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setIsLoading(false);
      return;
    }
    authService
      .me()
      .then(async (me) => {
        setUser(me);
        await loadWorkspaces();
      })
      .catch(() => {
        setStoredToken(null);
        setUser(null);
      })
      .finally(() => setIsLoading(false));
  }, [loadWorkspaces]);

  const setSession = useCallback(
    async (token: string, nextUser: User) => {
      setStoredToken(token);
      setUser(nextUser);
      await loadWorkspaces();
    },
    [loadWorkspaces],
  );

  const logout = useCallback(() => {
    setStoredToken(null);
    if (typeof window !== "undefined") {
      window.sessionStorage.removeItem(ACTIVE_WS_KEY);
    }
    setUser(null);
    setWorkspaces([]);
    setActiveWorkspaceId(null);
    queryClient.clear();
  }, [queryClient]);

  const selectWorkspace = useCallback((workspaceId: string) => {
    setActiveWorkspaceId(workspaceId);
    if (typeof window !== "undefined") {
      window.sessionStorage.setItem(ACTIVE_WS_KEY, workspaceId);
    }
  }, []);

  const activeWorkspace = workspaces.find((w) => w.id === activeWorkspaceId) || null;

  return (
    <QueryClientProvider client={queryClient}>
      <AuthContext.Provider
        value={{
          user,
          workspaces,
          activeWorkspace,
          isLoading,
          setSession,
          logout,
          selectWorkspace,
          refreshWorkspaces: loadWorkspaces,
        }}
      >
        {children}
      </AuthContext.Provider>
    </QueryClientProvider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AppProviders");
  }
  return ctx;
}
