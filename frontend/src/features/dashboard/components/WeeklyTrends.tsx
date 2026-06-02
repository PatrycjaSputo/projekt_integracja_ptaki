import { Paper, Typography } from '@mui/material';

export const WeeklyTrends = () => {
  return (
    <Paper elevation={4} style={{ padding: '48px', textAlign: 'center' }}>
      <Typography variant="h4" component="h1" fontWeight="bold" gutterBottom>
        Trendy Tygodniowe
      </Typography>
      <Typography variant="body1" color="textSecondary">
        Szablon wykresu korelacji czasowej zanieczyszczeń z liczebnością ptaków.
      </Typography>
    </Paper>
  );
};
