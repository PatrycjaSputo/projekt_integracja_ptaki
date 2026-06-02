import { Paper, Typography } from '@mui/material';

interface MapViewProps {
  species: any[];
}

export const MapView = ({}: MapViewProps) => {
  return (
    <Paper className="chart-card text-center" elevation={4}>
      <Typography variant="h4" component="h1" fontWeight="bold" gutterBottom>
        Mapa Obserwacji
      </Typography>
      <Typography variant="body1" color="textSecondary">
        Szablon mapy z wizualizacją rozkładu stacji pomiarowych i punktów obserwacji.
      </Typography>
    </Paper>
  );
};
