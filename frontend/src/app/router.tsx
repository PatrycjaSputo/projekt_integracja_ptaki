import { createBrowserRouter, RouterProvider, useOutletContext, Navigate } from 'react-router-dom';
import { LoginForm } from '@/features/auth/components/LoginForm';
import { Dashboard } from '@/features/dashboard/components/Dashboard';
import { WeeklyTrends } from '@/features/dashboard/components/WeeklyTrends';
import { MapView } from '@/features/dashboard/components/MapView';
import { CorrelationAnalysis } from '@/features/dashboard/components/CorrelationAnalysis';
import { useAuth } from '@/app/provider';
import type { ReactNode } from 'react';

/* ── route guards ── */

const ProtectedRoute = ({ children }: { children: ReactNode }) => {
  const { isAuthenticated } = useAuth();
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

const GuestRoute = ({ children }: { children: ReactNode }) => {
  const { isAuthenticated } = useAuth();
  if (isAuthenticated) return <Navigate to="/" replace />;
  return <>{children}</>;
};

/* ── outlet wrappers ── */

const WeeklyTrendsWrapper = () => {
  const context = useOutletContext<any>();
  return <WeeklyTrends {...context} />;
};

const MapViewWrapper = () => {
  const { species, years } = useOutletContext<any>();
  return <MapView species={species} years={years} />;
};

const CorrelationAnalysisWrapper = () => {
  const context = useOutletContext<any>();
  return <CorrelationAnalysis {...context} />;
};

/* ── router (static tree — guards applied in element renders) ── */

const router = createBrowserRouter([
  {
    path: '/login',
    element: <GuestRoute><LoginForm /></GuestRoute>,
  },
  {
    path: '/',
    element: <ProtectedRoute><Dashboard /></ProtectedRoute>,
    children: [
      {
        index: true,
        element: <WeeklyTrendsWrapper />,
      },
      {
        path: 'map',
        element: <MapViewWrapper />,
      },
      {
        path: 'correlation',
        element: <CorrelationAnalysisWrapper />,
      },
    ],
  },
]);

export const AppRouter = () => {
  return <RouterProvider router={router} />;
};
