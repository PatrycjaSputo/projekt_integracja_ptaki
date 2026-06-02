import { AuthProvider } from '@/app/provider';
import { AppRouter } from '@/app/router';

export const App = () => {
  return (
    <AuthProvider>
      <AppRouter />
    </AuthProvider>
  );
};
