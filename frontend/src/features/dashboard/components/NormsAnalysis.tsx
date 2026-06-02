import { 
  Paper, 
  Typography, 
  FormControl, 
  InputLabel, 
  Select, 
  MenuItem, 
  Alert,
  CircularProgress
} from '@mui/material';

interface NormsAnalysisProps {
  cities: string[];
  years: number[];
  selectedCity: string;
  setSelectedCity: (val: string) => void;
  selectedYear: number;
  setSelectedYear: (val: number) => void;
  trends: any[];
  isSearching: boolean;
}

export const NormsAnalysis = ({
  cities,
  years,
  selectedCity,
  setSelectedCity,
  selectedYear,
  setSelectedYear,
  trends,
  isSearching
}: NormsAnalysisProps) => {

  // Generate years (2000-2024)
  const displayYears = years.length > 0 
    ? years.filter(yr => yr >= 2000 && yr <= 2024).sort((a, b) => b - a)
    : Array.from({ length: 2024 - 2000 + 1 }, (_, i) => 2000 + i).reverse();

  // Reference NO2 limit (annual limit according to EU/WHO standards)
  const NORM_LIMIT = 40.0;

  // Process weeks T1 - T52
  const tableData = Array.from({ length: 52 }, (_, i) => {
    const weekNum = i + 1;
    const weeklyRecords = trends.filter(t => t.week_number === weekNum);
    const totalSightings = weeklyRecords.reduce((sum, r) => sum + r.sightings_count, 0);
    const avgNo2 = weeklyRecords.length > 0 ? weeklyRecords[0].avg_no2_exposure : 0;

    let deviation = 0;
    let hasData = false;

    if (avgNo2 > 0) {
      deviation = ((avgNo2 / NORM_LIMIT) - 1.0) * 100;
      hasData = true;
    }

    return {
      week: `T${weekNum}`,
      weekNum,
      avgNo2,
      deviation,
      hasData,
      isExceeded: avgNo2 > NORM_LIMIT,
      sightings: totalSightings
    };
  }).sort((a, b) => a.weekNum - b.weekNum);

  return (
    <div className="dashboard-grid">
      {/* Panel z filtrami (taki sam jak w wykresie dla spójności) */}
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
      </Paper>

      {/* Karta tabeli */}
      <Paper className="chart-card" elevation={2}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
          <div>
            <Typography variant="h6" style={{ fontWeight: 700 }}>
              Analiza Norm Środowiskowych (NO₂ limit: 40 µg/m³)
            </Typography>
            <Typography variant="caption" color="textSecondary">
              Tygodniowa weryfikacja poziomu zanieczyszczeń w mieście {selectedCity} w roku {selectedYear}
            </Typography>
          </div>
          {isSearching && <CircularProgress size={20} />}
        </div>

        {trends.length === 0 && !isSearching ? (
          <Alert severity="warning" style={{ margin: '40px 0' }}>
            Brak danych dla wybranych filtrów miasta i roku.
          </Alert>
        ) : (
          <div className="table-container">
            <table className="custom-table">
              <thead>
                <tr>
                  <th>Tydzień</th>
                  <th>Stężenie NO₂ (µg/m³)</th>
                  <th>Odchylenie od normy</th>
                  <th>Status</th>
                  <th>Obserwacje Ptaków</th>
                </tr>
              </thead>
              <tbody>
                {tableData.map((row) => (
                  <tr key={row.week}>
                    <td><strong>{row.week}</strong></td>
                    <td>{row.hasData ? row.avgNo2.toFixed(2) : '—'}</td>
                    <td>
                      {row.hasData ? (
                        <span style={{ color: row.isExceeded ? '#ef4444' : '#10b981', fontWeight: 'bold' }}>
                          {row.deviation >= 0 ? `+${row.deviation.toFixed(1)}%` : `${row.deviation.toFixed(1)}%`}
                        </span>
                      ) : (
                        '—'
                      )}
                    </td>
                    <td>
                      {row.hasData ? (
                        row.isExceeded ? (
                          <span className="badge badge-danger">Przekroczenie</span>
                        ) : (
                          <span className="badge badge-success">W normie</span>
                        )
                      ) : (
                        <span className="badge" style={{ backgroundColor: 'rgba(156,163,175,0.1)', color: '#9ca3af', border: '1px solid rgba(156,163,175,0.2)' }}>Brak danych</span>
                      )}
                    </td>
                    <td>{row.sightings}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Paper>
    </div>
  );
};
