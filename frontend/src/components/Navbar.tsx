import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import Capsule from './Capsule';

export default function Navbar() {
  const { auth, isAuthenticated, logout } = useAuth();
  return (
    <header className="flex items-center justify-between py-6">
      <Link to="/" className="flex items-center gap-2 text-xl font-bold">
        <Capsule />
        CareLingo
      </Link>
      {isAuthenticated && (
        <div className="flex items-center gap-4 text-soft">
          <span className="hidden sm:inline">{auth.name}</span>
          <button onClick={logout} className="link py-2">Log out</button>
        </div>
      )}
    </header>
  );
}
