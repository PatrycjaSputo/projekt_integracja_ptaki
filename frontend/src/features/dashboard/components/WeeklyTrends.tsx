import { 
  Paper, 
  Typography, 
  FormControl, 
  InputLabel, 
  Select, 
  MenuItem, 
  Checkbox, 
  Alert,
  CircularProgress
} from '@mui/material';
import {
  ResponsiveContainer,
  ComposedChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend
} from 'recharts';

interface WeeklyTrendsProps {
  locations: any[];
  species: any[];
  selectedStation: string;
  setSelectedStation: (val: string) => void;
  selectedYear: number;
  setSelectedYear: (val: number) => void;
  selectedSpecies: string[];
  setSelectedSpecies: React.Dispatch<React.SetStateAction<string[]>>;
  trends: any[];
  isSearching: boolean;
}

export const WeeklyTrends = ({
  locations,
  species,
  selectedStation,
  setSelectedStation,
  selectedYear,
  setSelectedYear,
  selectedSpecies,
  setSelectedSpecies,
  trends,
  isSearching
}: WeeklyTrendsProps) => {

  const handleSpeciesChange = (event: any) => {
    const val = event.target.value;
    setSelectedSpecies(typeof val === 'string' ? val.split(',') : val);
  };

  // Generate years programmatically from 2024 down to 2000
  const years = Array.from({ length: 2024 - 2000 + 1 }, (_, i) => 2000 + i).reverse();

  // Process data for Recharts (aggregating multiple species per week)
  const chartData = Array.from({ length: 52 }, (_, i) => {
    const weekNum = i + 1;
    const weeklyRecords = trends.filter(t => t.week_number === weekNum);
    const totalSightings = weeklyRecords.reduce((sum, r) => sum + r.sightings_count, 0);
    const avgNo2 = weeklyRecords.length > 0 ? weeklyRecords[0].avg_no2_exposure : 0;

    return {
      week: `T${weekNum}`,
      weekNum,
      sightings: totalSightings,
      no2: avgNo2
    };
  }).sort((a, b) => a.weekNum - b.weekNum);

  const selectedStationCity = locations.find(loc => loc.station_code === selectedStation)?.city || '';

  return (
    <div className="dashboard-grid">
      {/* Panel boczny z filtrami */}
      <Paper className="filter-sidebar" elevation={2}>
        <Typography variant="h6" style={{ fontWeight: 700, marginBottom: '20px' }}>
          Filtry Analizy
        </Typography>

        {/* Wybór stacji */}
        <FormControl fullWidth style={{ marginBottom: '20px' }}>
          <InputLabel id="station-select-label">Stacja Monitorująca</InputLabel>
          <Select
            labelId="station-select-label"
            id="station-select"
            value={selectedStation}
            label="Stacja Monitorująca"
            onChange={(e) => setSelectedStation(e.target.value)}
          >
            {locations.map(loc => (
              <MenuItem key={loc.station_code} value={loc.station_code}>
                {loc.city} ({loc.station_code})
              </MenuItem>
            ))}
          </Select>
        </FormControl>

        {/* Wybór roku */}
        <FormControl fullWidth style={{ marginBottom: '20px' }}>
          <InputLabel id="year-select-label">Rok Kalendarzowy</InputLabel>
          <Select
            labelId="year-select-label"
            id="year-select"
            value={selectedYear}
            label="Rok Kalendarzowy"
            onChange={(e) => setSelectedYear(Number(e.target.value))}
          >
            {years.map(yr => (
              <MenuItem key={yr} value={yr}>{yr}</MenuItem>
            ))}
          </Select>
        </FormControl>

        {/* Wybór gatunków ptaków (dropdown z checkboxami) */}
        <FormControl fullWidth style={{ marginBottom: '8px' }}>
          <InputLabel id="species-select-label">Gatunki Ptaków</InputLabel>
          <Select
            labelId="species-select-label"
            id="species-select"
            multiple
            value={selectedSpecies}
            label="Gatunki Ptaków"
            onChange={handleSpeciesChange}
            renderValue={(selected) => (selected as string[]).join(', ')}
          >
            {species.map(sp => (
              <MenuItem key={sp.id} value={sp.species_name}>
                <Checkbox checked={selectedSpecies.includes(sp.species_name)} size="small" />
                <span style={{ fontSize: '0.85rem' }}>{sp.species_name}</span>
              </MenuItem>
            ))}
          </Select>
        </FormControl>
      </Paper>

      {/* Główny wykres */}
      <Paper className="chart-card" elevation={2}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
          <div>
            <Typography variant="h6" style={{ fontWeight: 700 }}>
              Korelacja Zanieczyszczeń z Aktywnością Ptaków
            </Typography>
            <Typography variant="caption" color="textSecondary">
              Prezentacja tygodniowych trendów zanieczyszczenia (NO2) oraz obserwacji w mieście {selectedStationCity} ({selectedStation}) • {selectedYear}
            </Typography>
          </div>
          {isSearching && <CircularProgress size={20} />}
        </div>

        {trends.length === 0 && !isSearching ? (
          <Alert severity="warning" style={{ margin: '40px 0' }}>
            Brak danych korelacji dla wybranych filtrów stacji, roku i ptaków.
          </Alert>
        ) : (
          <div style={{ width: '100%', height: 350, marginTop: '20px' }}>
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={chartData} margin={{ top: 10, right: 10, left: 10, bottom: 10 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255, 255, 255, 0.05)" />
                <XAxis dataKey="week" stroke="#9ca3af" fontSize={11} tickLine={false} />
                
                {/* Lewa oś Y: zanieczyszczenia */}
                <YAxis 
                  yAxisId="left" 
                  stroke="#8b5cf6" 
                  fontSize={11} 
                  tickLine={false} 
                  label={{ value: 'Stężenie NO2 (µg/m³)', angle: -90, position: 'insideLeft', offset: 0, style: { fill: '#8b5cf6', fontSize: '10px' } }}
                />
                
                {/* Prawa oś Y: obserwacje */}
                <YAxis 
                  yAxisId="right" 
                  orientation="right" 
                  stroke="#10b981" 
                  fontSize={11} 
                  tickLine={false}
                  label={{ value: 'Liczba obserwacji ptaków', angle: 90, position: 'insideRight', offset: 0, style: { fill: '#10b981', fontSize: '10px' } }}
                />
                
                <Tooltip 
                  contentStyle={{ backgroundColor: '#111827', borderColor: 'rgba(255,255,255,0.08)', borderRadius: '8px' }}
                  labelStyle={{ color: '#ffffff', fontWeight: 'bold' }}
                />
                <Legend verticalAlign="top" height={36} />
                
                {/* Linia zanieczyszczeń */}
                <Line 
                  yAxisId="left" 
                  type="monotone" 
                  dataKey="no2" 
                  name="Poziom NO2" 
                  stroke="#8b5cf6" 
                  strokeWidth={2.5} 
                  dot={false}
                  activeDot={{ r: 6 }}
                />
                
                {/* Linia liczby ptaków */}
                <Line 
                  yAxisId="right" 
                  type="monotone" 
                  dataKey="sightings" 
                  name="Obserwacje ptaków" 
                  stroke="#10b981" 
                  strokeWidth={2.5} 
                  dot={false}
                  activeDot={{ r: 6 }}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        )}
      </Paper>
    </div>
  );
};
