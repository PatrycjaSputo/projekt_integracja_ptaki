import { createBrowserRouter, RouterProvider, useOutletContext } from 'react-router-dom';
import { LoginForm } from '@/features/auth/components/LoginForm';
import { Dashboard } from '@/features/dashboard/components/Dashboard';
import { WeeklyTrends } from '@/features/dashboard/components/WeeklyTrends';
import { NormsAnalysis } from '@/features/dashboard/components/NormsAnalysis';
import { MapView } from '@/features/dashboard/components/MapView';

const WeeklyTrendsWrapper = () => {
  const context = useOutletContext<any>();
  return <WeeklyTrends {...context} />;
};

const NormsAnalysisWrapper = () => {
  const context = useOutletContext<any>();
  return <NormsAnalysis {...context} />;
};

const MapViewWrapper = () => {
  const context = useOutletContext<any>();
  return <MapView {...context} />;
};

const router = createBrowserRouter([
  {
    path: '/login',
    element: <LoginForm />,
  },
  {
    path: '/',
    element: <Dashboard />,
    children: [
      {
        index: true,
        element: <WeeklyTrendsWrapper />,
      },
      {
        path: 'norms',
        element: <NormsAnalysisWrapper />,
      },
      {
        path: 'map',
        element: <MapViewWrapper />,
      },
    ],
  },
]);

export const AppRouter = () => {
  return <RouterProvider router={router} />;
};
