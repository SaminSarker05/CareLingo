import { createContext, useContext, useState, type ReactNode } from 'react';

interface AuthState {
  token: string | null;
  name: string | null;
}

interface AuthContextType {
  auth: AuthState;
  isAuthenticated: boolean;
  login: (token: string, name: string) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [auth, setAuth] = useState<AuthState>({
    token: localStorage.getItem('token'),
    name: localStorage.getItem('guardianName'),
  });

  const login = (token: string, name: string) => {
    localStorage.setItem('token', token);
    localStorage.setItem('guardianName', name);
    setAuth({ token, name });
  };

  const logout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('guardianName');
    setAuth({ token: null, name: null });
  };

  return (
    <AuthContext.Provider value={{ auth, isAuthenticated: !!auth.token, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextType {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
