import { 
  Paper, 
  Typography, 
  FormControl, 
  InputLabel, 
  Select, 
  MenuItem, 
  Alert,
  CircularProgress,
  Button
} from '@mui/material';
import { FileDownload as FileDownloadIcon } from '@mui/icons-material';
import { useAuth } from '@/app/provider';
import { api } from '@/lib/axios';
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
  cities: string[];
  species: string[];
  years: number[];
  selectedCity: string;
  setSelectedCity: (val: string) => void;
  selectedYear: number;
  setSelectedYear: (val: number) => void;
  selectedSpecies: string;
  setSelectedSpecies: (val: string) => void;
  trends: any[];
  isSearching: boolean;
}

export const WeeklyTrends = ({
  cities,
  species,
  years,
  selectedCity,
  setSelectedCity,
  selectedYear,
  setSelectedYear,
  selectedSpecies,
  setSelectedSpecies,
  trends,
  isSearching
}: WeeklyTrendsProps) => {
  const { user } = useAuth();
  const isAdmin = user && user.role && user.role.name === 'admin';

  const handleSpeciesChange = (event: any) => {
    setSelectedSpecies(event.target.value);
  };

  const handleExportXml = async () => {
    try {
      const response = await api.get('/api/analytics/export/xml', {
        params: {
          city: selectedCity,
          year: selectedYear,
          birds: selectedSpecies
        },
        responseType: 'blob'
      });

      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `birds_pollution_${selectedCity}_${selectedYear}.xml`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (error) {
      console.error('Błąd podczas eksportu XML:', error);
    }
  };

  // Filter backend years strictly within the 2016-2024 range, sorted descending
  const displayYears = years.filter(yr => yr >= 2016 && yr <= 2024).sort((a, b) => b - a);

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

  return (
    <div className="dashboard-grid">
      {/* Panel boczny z filtrami */}
      <Paper className="filter-sidebar" elevation={2}>
        <Typography variant="h6" className="filter-title">
          Filtry Analizy
        </Typography>

        {/* Wybór miasta */}
        <FormControl fullWidth className="filter-form-control">
          <InputLabel id="city-select-label">Miasto</InputLabel>
          <Select
            labelId="city-select-label"
            id="city-select"
            value={selectedCity}
            label="Miasto"
            onChange={(e) => setSelectedCity(e.target.value)}
          >
            {cities.map(ct => (
              <MenuItem key={ct} value={ct}>
                {ct}
              </MenuItem>
            ))}
          </Select>
        </FormControl>

        {/* Wybór roku */}
        <FormControl fullWidth className="filter-form-control">
          <InputLabel id="year-select-label">Rok Kalendarzowy</InputLabel>
          <Select
            labelId="year-select-label"
            id="year-select"
            value={selectedYear}
            label="Rok Kalendarzowy"
            onChange={(e) => setSelectedYear(Number(e.target.value))}
          >
            {displayYears.map(yr => (
              <MenuItem key={yr} value={yr}>{yr}</MenuItem>
            ))}
          </Select>
        </FormControl>

        {/* Wybór gatunku ptaka */}
        <FormControl fullWidth className="filter-form-control">
          <InputLabel id="species-select-label">Gatunek Ptaka</InputLabel>
          <Select
            labelId="species-select-label"
            id="species-select"
            value={selectedSpecies}
            label="Gatunek Ptaka"
            onChange={handleSpeciesChange}
          >
            {species.map(sp => (
              <MenuItem key={sp} value={sp}>
                {sp}
              </MenuItem>
            ))}
          </Select>
        </FormControl>

        {/* Przycisk eksportu XML dla admina */}
        {isAdmin && (
          <div style={{ marginTop: '24px', borderTop: '1px solid rgba(255, 255, 255, 0.08)', paddingTop: '24px' }}>
            <Button
              fullWidth
              variant="outlined"
              color="primary"
              startIcon={<FileDownloadIcon />}
              onClick={handleExportXml}
              style={{ fontWeight: 600 }}
            >
              Eksportuj do XML
            </Button>
          </div>
        )}
      </Paper>

      {/* Główny wykres */}
      <Paper className="chart-card" elevation={2}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
          <div>
            <Typography variant="h6" style={{ fontWeight: 700 }}>
              Korelacja Zanieczyszczeń z Aktywnością Ptaków
            </Typography>
            <Typography variant="caption" color="textSecondary">
              Prezentacja tygodniowych trendów zanieczyszczenia (NO2) oraz obserwacji w mieście {selectedCity} • {selectedYear}
            </Typography>
          </div>
          {isSearching && <CircularProgress size={20} />}
        </div>

        {trends.length === 0 && !isSearching ? (
          <Alert severity="warning" style={{ margin: '40px 0' }}>
            Brak danych korelacji dla wybranych filtrów miasta, roku i ptaków.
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
                  domain={[0, 60]}
                  ticks={[0, 20, 40, 60]}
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
                  isAnimationActive={false}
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
                  isAnimationActive={false}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        )}
      </Paper>
    </div>
  );
};
