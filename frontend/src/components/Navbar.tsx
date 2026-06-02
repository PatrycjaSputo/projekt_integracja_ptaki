import { useAuth } from '@/app/provider';
import { Button } from '@mui/material';
import { FlutterDash } from '@mui/icons-material';
import { Link, useLocation } from 'react-router-dom';

export const Navbar = () => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const currentPath = location.pathname;

  const handleLogout = () => {
    logout();
    window.location.href = '/login';
  };

  return (
    <nav className="navbar">
      {/* Brand logo */}
      <div className="navbar-brand">
        <FlutterDash color="primary" style={{ fontSize: '28px' }} />
        <span className="navbar-brand-title">EkoPtaki</span>
      </div>

      {/* Navigation tabs */}
      <div className="navbar-menu">
        <Link 
          to="/"
          className={`navbar-item ${currentPath === '/' ? 'navbar-item-active' : ''}`}
        >
          Trendy
        </Link>
        <Link 
          to="/correlation"
          className={`navbar-item ${currentPath === '/correlation' ? 'navbar-item-active' : ''}`}
        >
          Korelacja
        </Link>
        <Link 
          to="/map"
          className={`navbar-item ${currentPath === '/map' ? 'navbar-item-active' : ''}`}
        >
          Mapa
        </Link>
      </div>

      {/* User status and logout */}
      <div className="navbar-user-section">
        <span className="navbar-user-text">
          Zalogowano jako: <strong className="navbar-user-name">{user?.username || user?.name || 'Użytkownik'}</strong>
        </span>
        <Button variant="outlined" size="small" onClick={handleLogout}>
          Wyloguj
        </Button>
      </div>
    </nav>
  );
};
