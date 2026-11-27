import React, { createContext, useContext, useEffect, useState } from "react";
import { apiClient, setAccessToken } from "@/api/client";
import { User } from "@/types";

interface AuthContextType {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  isOwner: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (payload: {
    email: string;
    password: string;
    full_name: string;
    phone?: string;
  }) => Promise<User>;
  logout: () => Promise<void>;
  updateUser: (updated: User) => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

interface SessionData {
  access_token: string;
  user: User;
}

const REFRESH_PRESENT_COOKIE = "refresh_session";
let bootstrapPromise: Promise<SessionData | null> | null = null;

function hasRefreshSessionCookie(): boolean {
  return document.cookie
    .split(";")
    .some((part) => part.trim().startsWith(`${REFRESH_PRESENT_COOKIE}=`));
}

function clearRefreshSessionCookie(): void {
  document.cookie = `${REFRESH_PRESENT_COOKIE}=; Max-Age=0; Path=/`;
}

async function loadBootstrapSession(): Promise<SessionData | null> {
  // Anonymous visitors have no refresh cookie, so skip the refresh probe entirely.
  if (!hasRefreshSessionCookie()) return null;

  // React StrictMode mounts the provider twice in development. Share one refresh
  // request so a rotating refresh token is not consumed twice.
  if (bootstrapPromise) return bootstrapPromise;

  const pending = apiClient<SessionData>("/api/v1/auth/refresh", { method: "POST" })
    .then((data) => data)
    .catch(() => {
      clearRefreshSessionCookie();
      return null;
    });
  bootstrapPromise = pending;
  try {
    return await pending;
  } finally {
    if (bootstrapPromise === pending) bootstrapPromise = null;
  }
}

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  // Attempt initial session refresh only when the backend indicated a session cookie exists.
  useEffect(() => {
    let active = true;
    void loadBootstrapSession().then((data) => {
      if (!active) return;
      if (data) {
        setAccessToken(data.access_token);
        setToken(data.access_token);
        setUser(data.user);
      } else {
        setAccessToken(null);
        setToken(null);
        setUser(null);
      }
      setIsLoading(false);
    });
    return () => {
      active = false;
    };
  }, []);

  const login = async (email: string, password: string): Promise<User> => {
    const data = await apiClient<{ access_token: string; user: User }>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });

    setAccessToken(data.access_token);
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const register = async (payload: {
    email: string;
    password: string;
    full_name: string;
    phone?: string;
  }): Promise<User> => {
    const data = await apiClient<{ access_token: string; user: User }>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });

    setAccessToken(data.access_token);
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const logout = async () => {
    try {
      await apiClient("/api/v1/auth/logout", { method: "POST" });
    } finally {
      clearRefreshSessionCookie();
      setAccessToken(null);
      setToken(null);
      setUser(null);
    }
  };

  const updateUser = (updated: User) => {
    setUser(updated);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isLoading,
        isAuthenticated: !!user,
        isOwner: user?.role === "OWNER",
        login,
        register,
        logout,
        updateUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

// The hook is intentionally colocated with its context provider.
// eslint-disable-next-line react-refresh/only-export-components
export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
};
