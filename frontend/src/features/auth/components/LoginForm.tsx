import { useState } from 'react';
import { useAuth } from '@/app/provider';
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

  const handleSubmit = async (e: React.SubmitEvent) => {
    e.preventDefault();
    if (!username || !password) {
      setError('Please fill in all fields.');
      return;
    }

    setIsLoading(true);
    setError('');
    
    try {
      console.log('Logging in username:', username);
      // Simulate API call
      setTimeout(() => {
        login('mock-jwt-token', { email: username, name: username });
        setIsLoading(false);
      }, 1000);
    } catch (err) {
      setError('Invalid username or password. Please try again.');
      setIsLoading(false);
    }
  };

  return (
    <div className="page-wrapper">
      <Container component="main" maxWidth="xs">
        <Paper elevation={4} style={{ padding: '32px' }}>
          {/* Header */}
          <div className="text-center mb-4">
            <div className="logo-container">
              <FlutterDash color="primary" style={{ fontSize: '32px' }} />
            </div>
            <Typography variant="h5" component="h1" style={{ fontWeight: 'bold' }}>
              Welcome back
            </Typography>
            <Typography variant="body2" color="textSecondary">
              Enter your credentials to access the platform.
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
              label="Username"
              name="username"
              autoComplete="username"
              autoFocus
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              variant="outlined"
              placeholder="Enter your username"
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
              label="Password"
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
                        aria-label="toggle password visibility"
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
                {isLoading ? 'Signing in...' : 'Sign In'}
              </Button>
            </div>
          </form>
        </Paper>
      </Container>
    </div>
  );
};
