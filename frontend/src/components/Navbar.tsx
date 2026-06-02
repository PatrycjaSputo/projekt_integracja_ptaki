import { useAuth } from '@/app/provider';
import { Button } from '@mui/material';
import { FlutterDash } from '@mui/icons-material';

interface NavbarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
}

export const Navbar = ({ activeTab, setActiveTab }: NavbarProps) => {
  const { user, logout } = useAuth();

  const handleLogout = () => {
    logout();
    window.location.reload();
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
        <button 
          className={`navbar-item ${activeTab === 'trends' ? 'navbar-item-active' : ''}`}
          onClick={() => setActiveTab('trends')}
        >
          Trendy Tygodniowe
        </button>
        <button 
          className={`navbar-item ${activeTab === 'norms' ? 'navbar-item-active' : ''}`}
          onClick={() => setActiveTab('norms')}
        >
          Analiza Norm
        </button>
        <button 
          className={`navbar-item ${activeTab === 'map' ? 'navbar-item-active' : ''}`}
          onClick={() => setActiveTab('map')}
        >
          Mapa Obserwacji
        </button>
      </div>

      {/* User status and logout */}
      <div className="navbar-user-section">
        <span className="navbar-user-text">
          Zalogowano jako: <strong className="navbar-user-name">{user?.name}</strong>
        </span>
        <Button variant="outlined" size="small" onClick={handleLogout}>
          Wyloguj
        </Button>
      </div>
    </nav>
  );
};
