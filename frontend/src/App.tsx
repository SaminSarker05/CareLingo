import { type ReactNode } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import Navbar from './components/Navbar';
import IncomingCall from './components/IncomingCall';
import Home from './pages/Home';
import People from './pages/People';
import Person from './pages/Person';

function Protected({ children }: { children: ReactNode }) {
  const { isAuthenticated } = useAuth();
  return isAuthenticated ? <>{children}</> : <Navigate to="/" replace />;
}

function AppRoutes() {
  const { isAuthenticated } = useAuth();
  return (
    <div className="mx-auto max-w-5xl px-5 sm:px-8">
      <Navbar />
      <Routes>
        <Route path="/" element={isAuthenticated ? <Navigate to="/people" replace /> : <Home />} />
        <Route path="/people" element={<Protected><People /></Protected>} />
        <Route path="/people/:id" element={<Protected><Person /></Protected>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      {isAuthenticated && <IncomingCall />}
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <Router>
        <AppRoutes />
      </Router>
    </AuthProvider>
  );
}
