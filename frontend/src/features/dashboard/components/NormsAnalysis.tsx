import { Paper, Typography } from '@mui/material';

export const NormsAnalysis = () => {
  return (
    <Paper elevation={4} style={{ padding: '48px', textAlign: 'center' }}>
      <Typography variant="h4" component="h1" fontWeight="bold" gutterBottom>
        Analiza Norm
      </Typography>
      <Typography variant="body1" color="textSecondary">
        Szablon tabeli odchyleń stężeń zanieczyszczeń od norm środowiskowych.
      </Typography>
    </Paper>
  );
};
