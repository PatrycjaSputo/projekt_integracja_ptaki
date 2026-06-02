import { useState, useEffect, useMemo } from 'react';
import { 
  Paper, 
  Typography, 
  FormControl, 
  InputLabel, 
  Select, 
  MenuItem, 
  Alert,
  CircularProgress,
  Box,
  Chip
} from '@mui/material';
import { api } from '@/lib/axios';
import {
  ResponsiveContainer,
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Cell
} from 'recharts';

interface CorrelationAnalysisProps {
  cities: string[];
  species: string[];
  years: number[];
  selectedCity: string;
  setSelectedCity: (val: string) => void;
  selectedYear: number;
  setSelectedYear: (val: number) => void;
  selectedSpecies: string;
  setSelectedSpecies: (val: string) => void;
}

const MONTHS = [
  { value: 0, label: 'Cały rok' },
  { value: 1, label: 'Styczeń' },
  { value: 2, label: 'Luty' },
  { value: 3, label: 'Marzec' },
  { value: 4, label: 'Kwiecień' },
  { value: 5, label: 'Maj' },
  { value: 6, label: 'Czerwiec' },
  { value: 7, label: 'Lipiec' },
  { value: 8, label: 'Sierpień' },
  { value: 9, label: 'Wrzesień' },
  { value: 10, label: 'Październik' },
  { value: 11, label: 'Listopad' },
  { value: 12, label: 'Grudzień' },
];

export const CorrelationAnalysis = ({
  cities,
  species,
  years,
  selectedCity,
  setSelectedCity,
  selectedYear,
  setSelectedYear,
  selectedSpecies,
  setSelectedSpecies,
}: CorrelationAnalysisProps) => {
  const [selectedMonth, setSelectedMonth] = useState<number>(0);
  const [data, setData] = useState<any[]>([]);
  const [isSearching, setIsSearching] = useState(false);

  useEffect(() => {
    if (!selectedCity || !selectedYear) return;

    const fetchCorrelationData = async () => {
      setIsSearching(true);
      try {
        const params = new URLSearchParams();
        params.append('city', selectedCity);
        params.append('year', selectedYear.toString());
        if (selectedSpecies && selectedSpecies !== 'Wszystkie') {
          params.append('species', selectedSpecies);
        }
        if (selectedMonth > 0) {
          params.append('month', selectedMonth.toString());
        }

        const response = await api.get(`/api/analytics/correlation?${params.toString()}`);
        
        // Wycinamy punkty przekraczające ustalone limity (X: 80, Y: 15)
        const filtered = response.data.filter((p: any) => 
          p.avg_no2 <= 80 && p.sightings_count <= 15
        );
        
        setData(filtered);
      } catch (err) {
        console.error('Failed to load correlation data:', err);
        setData([]);
      } finally {
        setIsSearching(false);
      }
    };

    fetchCorrelationData();
  }, [selectedCity, selectedYear, selectedSpecies, selectedMonth]);

  const displayYears = years.filter(yr => yr >= 2016 && yr <= 2024).sort((a, b) => b - a);

  // Obliczanie współczynnika korelacji Pearsona (r)
  const correlationDetails = useMemo(() => {
    if (data.length < 2) return { r: 0, text: 'Zbyt mało danych', color: 'default' };

    const n = data.length;
    let sumX = 0, sumY = 0, sumXY = 0, sumX2 = 0, sumY2 = 0;

    data.forEach(p => {
      const x = p.avg_no2;
      const y = p.sightings_count;
      sumX += x;
      sumY += y;
      sumXY += x * y;
      sumX2 += x * x;
      sumY2 += y * y;
    });

    const numerator = (n * sumXY) - (sumX * sumY);
    const denominator = Math.sqrt(((n * sumX2) - (sumX * sumX)) * ((n * sumY2) - (sumY * sumY)));
    
    if (denominator === 0) return { r: 0, text: 'Brak korelacji (dzielenie przez zero)', color: 'default' };
    
    const r = numerator / denominator;
    
    let text = 'Brak korelacji';
    let color: 'default' | 'success' | 'error' | 'warning' | 'info' = 'default';

    if (r > 0.7) { text = 'Silna dodatnia'; color = 'error'; }
    else if (r > 0.3) { text = 'Umiarkowana dodatnia'; color = 'warning'; }
    else if (r < -0.7) { text = 'Silna negatywna'; color = 'success'; }
    else if (r < -0.3) { text = 'Umiarkowana negatywna'; color = 'info'; }

    return { r: r.toFixed(2), text, color };
  }, [data]);

  const CustomTooltip = ({ active, payload }: any) => {
    if (active && payload && payload.length) {
      const d = payload[0].payload;
      return (
        <div style={{ backgroundColor: '#111827', border: '1px solid rgba(255,255,255,0.08)', padding: '10px', borderRadius: '8px' }}>
          <Typography variant="body2" style={{ color: '#fff', fontWeight: 'bold' }}>{d.date_label}</Typography>
          <Typography variant="body2" style={{ color: '#8b5cf6' }}>NO2: {d.avg_no2} µg/m³</Typography>
          <Typography variant="body2" style={{ color: '#10b981' }}>Ptaki: {d.sightings_count}</Typography>
          <Typography variant="caption" style={{ color: '#9ca3af' }}>Stacja: {d.station_code}</Typography>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="dashboard-grid">
      <Paper className="filter-sidebar" elevation={2}>
        <Typography variant="h6" className="filter-title">
          Filtry Analizy
        </Typography>

        <FormControl fullWidth className="filter-form-control" style={{ marginBottom: '16px' }}>
          <InputLabel id="city-select-label">Miasto</InputLabel>
          <Select
            labelId="city-select-label"
            value={selectedCity}
            label="Miasto"
            onChange={(e) => setSelectedCity(e.target.value as string)}
          >
            {cities.map(ct => (
              <MenuItem key={ct} value={ct}>{ct}</MenuItem>
            ))}
          </Select>
        </FormControl>

        <FormControl fullWidth className="filter-form-control" style={{ marginBottom: '16px' }}>
          <InputLabel id="year-select-label">Rok Kalendarzowy</InputLabel>
          <Select
            labelId="year-select-label"
            value={selectedYear}
            label="Rok Kalendarzowy"
            onChange={(e) => setSelectedYear(Number(e.target.value))}
          >
            {displayYears.map(yr => (
              <MenuItem key={yr} value={yr}>{yr}</MenuItem>
            ))}
          </Select>
        </FormControl>

        <FormControl fullWidth className="filter-form-control" style={{ marginBottom: '16px' }}>
          <InputLabel id="month-select-label">Miesiąc (Opcjonalnie)</InputLabel>
          <Select
            labelId="month-select-label"
            value={selectedMonth}
            label="Miesiąc (Opcjonalnie)"
            onChange={(e) => setSelectedMonth(Number(e.target.value))}
          >
            {MONTHS.map(m => (
              <MenuItem key={m.value} value={m.value}>{m.label}</MenuItem>
            ))}
          </Select>
        </FormControl>

        <FormControl fullWidth className="filter-form-control">
          <InputLabel id="species-select-label">Gatunek Ptaka</InputLabel>
          <Select
            labelId="species-select-label"
            value={selectedSpecies}
            label="Gatunek Ptaka"
            onChange={(e) => setSelectedSpecies(e.target.value as string)}
          >
            {species.map(sp => (
              <MenuItem key={sp} value={sp}>{sp}</MenuItem>
            ))}
          </Select>
        </FormControl>
      </Paper>

      <Paper className="chart-card" elevation={2} style={{ display: 'flex', flexDirection: 'column' }}>
        <div style={{ padding: '20px 20px 0 20px', marginBottom: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <Typography variant="h6" style={{ fontWeight: 700 }}>
                Rozrzut: Zanieczyszczenia vs Obserwacje
              </Typography>
              <Typography variant="caption" color="textSecondary">
                Statystyczne zestawienie pomiarów NO2 i liczby ptaków dla poszczególnych stacji.
              </Typography>
            </div>
            {isSearching && <CircularProgress size={20} />}
          </div>
          
          {!isSearching && data.length > 0 && (
            <Box mt={1}>
              <Typography variant="body2" color="textSecondary">
                Współczynnik korelacji (Pearson r): <strong>{correlationDetails.r} ({correlationDetails.text})</strong>
              </Typography>
            </Box>
          )}
        </div>

        {data.length === 0 && !isSearching ? (
          <div style={{ padding: '0 20px 20px 20px' }}>
            <Alert severity="warning">
              Brak danych korelacji dla wybranych filtrów.
            </Alert>
          </div>
        ) : (
          <div style={{ width: '100%', height: 400, padding: '0 20px 20px 20px' }}>
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart margin={{ top: 20, right: 30, bottom: 20, left: 10 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255, 255, 255, 0.05)" />
                <XAxis 
                  type="number" 
                  dataKey="avg_no2" 
                  name="Stężenie NO2" 
                  stroke="#9ca3af" 
                  fontSize={11} 
                  tickLine={false}
                  tickCount={8}
                  domain={[0, 80]}
                  allowDataOverflow={true}
                  label={{ value: 'Średnie stężenie NO2 (µg/m³)', position: 'insideBottom', offset: -15, fill: '#8b5cf6', fontSize: 12 }}
                />
                <YAxis 
                  type="number" 
                  dataKey="sightings_count" 
                  name="Obserwacje ptaków" 
                  stroke="#9ca3af" 
                  fontSize={11} 
                  tickLine={false}
                  domain={[0, 12]}
                  allowDataOverflow={true}
                  label={{ value: 'Liczba zaobserwowanych ptaków', angle: -90, position: 'insideLeft', offset: 15, fill: '#10b981', fontSize: 12 }}
                />
                <Tooltip content={<CustomTooltip />} cursor={{ strokeDasharray: '3 3', stroke: 'rgba(255,255,255,0.2)' }} />
                <Scatter name="Korelacja" data={data} fill="#3b82f6">
                  {data.map((_, index) => (
                    <Cell key={`cell-${index}`} fill="#3b82f6" opacity={0.6} />
                  ))}
                </Scatter>
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        )}
      </Paper>
    </div>
  );
};
