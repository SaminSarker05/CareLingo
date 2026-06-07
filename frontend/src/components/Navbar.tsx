import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Navbar() {
  const { auth, isAuthenticated, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <nav className="flex justify-between items-center bg-black text-white px-6 py-4">
      <Link
        to={isAuthenticated ? '/dashboard' : '/'}
        className="text-xl font-bold tracking-tight hover:opacity-80 transition-opacity"
      >
        CareLingo
      </Link>
      {isAuthenticated && (
        <div className="flex items-center gap-4">
          <span className="text-sm text-gray-400">Welcome, {auth.name}</span>
          <button
            onClick={handleLogout}
            className="bg-white text-black text-sm font-medium px-4 py-1.5 rounded hover:bg-gray-200 transition-colors"
          >
            Log Out
          </button>
        </div>
      )}
    </nav>
  );
}
