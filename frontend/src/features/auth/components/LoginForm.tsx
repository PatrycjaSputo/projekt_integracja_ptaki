import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/app/provider';
import { api } from '@/lib/axios';
import { 
  Container, 
  Typography, 
  TextField, 
  Button, 
  Paper,
  Alert,
  InputAdornment,
  IconButton
} from '@mui/material';
import { Visibility, VisibilityOff, AccountCircle, Lock, FlutterDash } from '@mui/icons-material';

export const LoginForm = () => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!username || !password) {
      setError('Proszę wypełnić wszystkie pola.');
      return;
    }

    setIsLoading(true);
    setError('');
    
    try {
      console.log('Logging in username:', username);
      const params = new URLSearchParams();
      params.append('username', username);
      params.append('password', password);

      const response = await api.post('/api/auth/login', params, {
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded'
        }
      });
      
      const { access_token } = response.data;
      login(access_token, { name: username });
      setIsLoading(false);
      navigate('/', { replace: true });
    } catch (err: any) {
      console.error('Login error:', err);
      setError('Nieprawidłowa nazwa użytkownika lub hasło. Spróbuj ponownie.');
      setIsLoading(false);
    }
  };

  return (
    <div className="page-wrapper">
      <Container component="main" maxWidth="xs">
        <Paper elevation={4} style={{ padding: '32px' }}>
          {/* Nagłówek */}
          <div className="text-center mb-4">
            <div className="logo-container">
              <FlutterDash color="primary" style={{ fontSize: '32px' }} />
            </div>
            <Typography variant="h5" component="h1" style={{ fontWeight: 'bold' }}>
              Witaj w EcoBirds
            </Typography>
            <Typography variant="body2" color="textSecondary" style={{ display: 'block', marginBottom: '4px' }}>
              Wprowadź swoje dane logowania, aby uzyskać dostęp do platformy.
            </Typography>
          </div>

          {error && (
            <div className="mb-2">
              <Alert severity="error">
                {error}
              </Alert>
            </div>
          )}

          <form onSubmit={handleSubmit} noValidate>
            <TextField
              margin="normal"
              required
              fullWidth
              id="username"
              label="Nazwa użytkownika"
              name="username"
              autoComplete="username"
              autoFocus
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              variant="outlined"
              placeholder="Wprowadź nazwę użytkownika"
              slotProps={{
                input: {
                  startAdornment: (
                    <InputAdornment position="start">
                      <AccountCircle fontSize="small" />
                    </InputAdornment>
                  ),
                },
              }}
            />
            
            <TextField
              margin="normal"
              required
              fullWidth
              name="password"
              label="Hasło"
              type={showPassword ? 'text' : 'password'}
              id="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              variant="outlined"
              placeholder="••••••••"
              slotProps={{
                input: {
                  startAdornment: (
                    <InputAdornment position="start">
                      <Lock fontSize="small" />
                    </InputAdornment>
                  ),
                  endAdornment: (
                    <InputAdornment position="end">
                      <IconButton
                        aria-label="wyświetlanie hasła"
                        onClick={() => setShowPassword(!showPassword)}
                        edge="end"
                        size="small"
                      >
                        {showPassword ? <VisibilityOff fontSize="small" /> : <Visibility fontSize="small" />}
                      </IconButton>
                    </InputAdornment>
                  ),
                },
              }}
            />

            <div className="mt-4">
              <Button
                type="submit"
                fullWidth
                variant="contained"
                size="large"
                disabled={isLoading}
              >
                {isLoading ? 'Logowanie...' : 'Zaloguj się'}
              </Button>
            </div>
          </form>
        </Paper>
      </Container>
    </div>
  );
};
