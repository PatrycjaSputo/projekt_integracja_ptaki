import { createBrowserRouter, RouterProvider, Navigate } from 'react-router-dom';
import { LoginForm } from '@/features/auth/components/LoginForm';
import { useAuth } from '@/app/provider';
import { Container, Typography, Button, Paper } from '@mui/material';
import { FlutterDash } from '@mui/icons-material';

const ProtectedRoute = ({ children }: { children: React.ReactNode }) => {
  const { isAuthenticated } = useAuth();
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

const Dashboard = () => {
  const { logout } = useAuth();
  
  const handleLogout = () => {
    logout();
    window.location.reload();
  };

  return (
    <div className="page-wrapper">
      <Container maxWidth="sm">
        <Paper elevation={4} style={{ padding: '48px' }} className="text-center">
          <FlutterDash color="primary" style={{ fontSize: '48px', marginBottom: '24px' }} />
          <Typography variant="h4" component="h1" gutterBottom style={{ fontWeight: 'bold' }}>
            Dashboard
          </Typography>
          <Typography variant="body1" color="textSecondary" style={{ marginBottom: '32px' }}>
            Welcome to the protected dashboard! Your authentication was successful.
          </Typography>
          <Button variant="contained" color="primary" onClick={handleLogout}>
            Logout
          </Button>
        </Paper>
      </Container>
    </div>
  );
};

const router = createBrowserRouter([
  {
    path: '/login',
    element: <LoginForm />,
  },
  {
    path: '/',
    element: (
      <ProtectedRoute>
        <Dashboard />
      </ProtectedRoute>
    ),
  },
]);

export const AppRouter = () => {
  return <RouterProvider router={router} />;
};
