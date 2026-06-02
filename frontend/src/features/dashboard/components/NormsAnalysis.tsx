import { Paper, Typography } from '@mui/material';

interface NormsAnalysisProps {
  locations: any[];
  selectedStation: string;
  setSelectedStation: (val: string) => void;
  selectedYear: number;
  setSelectedYear: (val: number) => void;
  trends: any[];
  isSearching: boolean;
}

export const NormsAnalysis = ({}: NormsAnalysisProps) => {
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
