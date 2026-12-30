import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { SESSION_EXPIRED } from '../api';

interface AuthState { token: string | null; name: string | null }
interface AuthContextType {
  auth: AuthState;
  isAuthenticated: boolean;
  expired: boolean;
  login: (token: string, name: string) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [auth, setAuth] = useState<AuthState>({
    token: localStorage.getItem('token'),
    name: localStorage.getItem('guardianName'),
  });
  const [expired, setExpired] = useState(false);

  const login = (token: string, name: string) => {
    localStorage.setItem('token', token);
    localStorage.setItem('guardianName', name);
    setExpired(false);
    setAuth({ token, name });
  };

  const logout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('guardianName');
    setAuth({ token: null, name: null });
  };

  useEffect(() => {
    const onExpired = () => {
      logout();
      setExpired(true);
    };
    window.addEventListener(SESSION_EXPIRED, onExpired);
    return () => window.removeEventListener(SESSION_EXPIRED, onExpired);
  }, []);

  return (
    <AuthContext.Provider value={{ auth, isAuthenticated: !!auth.token, expired, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthContextType {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
