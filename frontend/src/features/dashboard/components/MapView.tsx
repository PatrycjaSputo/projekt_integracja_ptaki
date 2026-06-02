import { useEffect, useRef, useState } from 'react';
import {
  Paper,
  Typography,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  IconButton,
  CircularProgress,
  Alert
} from '@mui/material';
import { ChevronLeft, ChevronRight, PlayArrow, Pause } from '@mui/icons-material';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { api } from '@/lib/axios';

// Fix leaflet default icon path issues in bundle environments
delete (L.Icon.Default.prototype as any)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
});

/* ── Types ── */

interface MapViewProps {
  species: string[];
  years: number[];
}

interface Station {
  station_code: string;
  city: string;
  latitude: number;
  longitude: number;
  avg_no2: number | null;
}

interface Observation {
  id: number;
  latitude: number;
  longitude: number;
  common_name_pl: string;
}

interface MapData {
  stations: Station[];
  observations: Observation[];
}

/* ── Helpers ── */

const isValidCoord = (lat: number | null | undefined, lng: number | null | undefined): boolean =>
  lat !== null && lat !== undefined && lng !== null && lng !== undefined;

const no2Color = (no2: number): string => {
  if (no2 <= 10) return '#15803d'; // dark green  – very clean
  if (no2 <= 20) return '#22c55e'; // green        – clean
  if (no2 <= 30) return '#84cc16'; // lime          – moderate-low
  if (no2 <= 40) return '#eab308'; // yellow        – moderate
  if (no2 <= 50) return '#f97316'; // orange        – elevated
  if (no2 <= 60) return '#ef4444'; // red           – high
  return '#991b1b';                // dark red      – very high
};

/* ── Component ── */

export const MapView = ({ species, years }: MapViewProps) => {
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);
  const markersGroupRef = useRef<L.LayerGroup | null>(null);

  // Local filter state — independent from chart filters
  const [selectedYear, setSelectedYear] = useState(() =>
    years.includes(2024) ? 2024 : years[0] ?? 2024
  );
  const [selectedWeek, setSelectedWeek] = useState(1);
  const [isPlaying, setIsPlaying] = useState(false);
  const [mapData, setMapData] = useState<MapData>({ stations: [], observations: [] });
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  const playTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // Week navigation helpers
  const prevWeek = () => setSelectedWeek((w) => (w <= 1 ? 52 : w - 1));
  const nextWeek = () => setSelectedWeek((w) => (w >= 52 ? 1 : w + 1));

  // Initialize map (light theme, centered on Poland)
  useEffect(() => {
    if (!mapContainerRef.current || mapRef.current) return;

    const map = L.map(mapContainerRef.current, {
      center: [52.0689, 19.4796],
      zoom: 6,
      minZoom: 5,
      maxZoom: 12
    });

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);

    const markersGroup = L.layerGroup().addTo(map);
    mapRef.current = map;
    markersGroupRef.current = markersGroup;

    return () => {
      map.remove();
      mapRef.current = null;
      markersGroupRef.current = null;
    };
  }, []);

  // Fetch data
  useEffect(() => {
    const fetchMapData = async () => {
      setIsLoading(true);
      setError('');
      try {
        const response = await api.get('/api/analytics/weekly-report', {
          params: { year: selectedYear, week: selectedWeek }
        });
        setMapData(response.data);
      } catch (err: any) {
        console.error('Failed to load map data:', err);
        if (err.response?.status === 401) {
          setError('Brak autoryzacji. Zaloguj się, aby wyświetlić mapę.');
        } else {
          setError('Nie udało się załadować danych dla mapy.');
        }
        setMapData({ stations: [], observations: [] });
      } finally {
        setIsLoading(false);
      }
    };

    fetchMapData();
  }, [selectedYear, selectedWeek]);

  // Autoplay
  useEffect(() => {
    if (isPlaying) {
      playTimerRef.current = setInterval(() => {
        setSelectedWeek((prev) => (prev >= 52 ? 1 : prev + 1));
      }, 1200);
    } else if (playTimerRef.current) {
      clearInterval(playTimerRef.current);
      playTimerRef.current = null;
    }

    return () => {
      if (playTimerRef.current) clearInterval(playTimerRef.current);
    };
  }, [isPlaying]);

  // Draw markers
  useEffect(() => {
    if (!mapRef.current || !markersGroupRef.current) return;

    const markersGroup = markersGroupRef.current;
    markersGroup.clearLayers();

    const { stations, observations } = mapData;

    // ── Station circles (NO2, skip null) ──
    stations.forEach((st) => {
      if (!isValidCoord(st.latitude, st.longitude)) return;
      if (st.avg_no2 === null || st.avg_no2 === undefined) return;

      const color = no2Color(st.avg_no2);

      L.circleMarker([st.latitude, st.longitude], {
        radius: 12,
        fillColor: color,
        color: color,
        weight: 1.5,
        opacity: 0.5,
        fillOpacity: 0.25
      })
        .bindTooltip(
          `<div style="font-family:sans-serif;font-size:.8rem;line-height:1.4">
            <strong>${st.city}</strong> (${st.station_code})<br/>
            NO₂: ${st.avg_no2.toFixed(1)} µg/m³
          </div>`,
          { direction: 'top', offset: [0, -8] }
        )
        .bindPopup(
          `<div style="font-family:sans-serif;color:#1f2937;width:200px">
            <h4 style="margin:0 0 2px;font-size:.95rem;font-weight:700">Stacja: ${st.city}</h4>
            <span style="font-size:.7rem;color:#6b7280;display:block;margin-bottom:8px">Kod: ${st.station_code}</span>
            <div style="font-size:.8rem">
              <strong>Średnie NO₂:</strong>
              <span style="color:${color};font-weight:700"> ${st.avg_no2.toFixed(1)} µg/m³</span>
            </div>
          </div>`
        )
        .addTo(markersGroup);
    });

    // ── Bird observations (violet dots) ──
    observations.forEach((obs) => {
      if (!isValidCoord(obs.latitude, obs.longitude)) return;

      L.circleMarker([obs.latitude, obs.longitude], {
        radius: 4,
        fillColor: '#7c3aed',
        color: '#7c3aed',
        weight: 0,
        opacity: 0,
        fillOpacity: 0.4
      })
        .bindTooltip(
          `<div style="font-family:sans-serif;font-size:.75rem"><em>${obs.common_name_pl}</em></div>`,
          { direction: 'top', offset: [0, -4] }
        )
        .addTo(markersGroup);
    });
  }, [mapData]);

  // Year filter
  const displayYears = years
    .filter((yr) => yr >= 2016 && yr <= 2024)
    .sort((a, b) => b - a);

  return (
    <div className="dashboard-grid">
      {/* Sidebar filters */}
      <Paper className="filter-sidebar" elevation={2}>
        <Typography variant="h6" className="filter-title">
          Kontrola Mapy
        </Typography>

        <FormControl fullWidth className="filter-form-control">
          <InputLabel id="map-year-label">Rok Kalendarzowy</InputLabel>
          <Select
            labelId="map-year-label"
            id="map-year-select"
            value={selectedYear}
            label="Rok Kalendarzowy"
            onChange={(e) => setSelectedYear(Number(e.target.value))}
          >
            {displayYears.map((yr) => (
              <MenuItem key={yr} value={yr}>{yr}</MenuItem>
            ))}
          </Select>
        </FormControl>
      </Paper>

      {/* Map card + week arrows below */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', minWidth: 0 }}>
        <Paper className="chart-card map-container-wrapper" elevation={2}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <Typography variant="h6" style={{ fontWeight: 700 }}>
                Mapa Obserwacji i Zanieczyszczeń
              </Typography>
              <Typography variant="caption" color="textSecondary">
                Wszystkie gatunki • Tydzień {selectedWeek} • {selectedYear}
              </Typography>
            </div>
            {isLoading && <CircularProgress size={20} />}
          </div>

          {error && (
            <div style={{ marginBottom: '16px' }}>
              <Alert severity="warning">{error}</Alert>
            </div>
          )}

          <div ref={mapContainerRef} className="leaflet-map-element" />
        </Paper>

        {/* Week navigation arrows */}
        <Paper
          elevation={2}
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '16px',
            padding: '8px 16px',
            borderRadius: '12px'
          }}
        >
          <IconButton onClick={prevWeek} size="small" color="primary" aria-label="Poprzedni tydzień">
            <ChevronLeft />
          </IconButton>

          <Typography variant="subtitle1" style={{ fontWeight: 700, minWidth: '120px', textAlign: 'center' }}>
            Tydzień {selectedWeek} / 52
          </Typography>

          <IconButton onClick={nextWeek} size="small" color="primary" aria-label="Następny tydzień">
            <ChevronRight />
          </IconButton>

          <div style={{ borderLeft: '1px solid rgba(255,255,255,0.12)', height: '24px', margin: '0 4px' }} />

          <IconButton
            onClick={() => setIsPlaying(!isPlaying)}
            size="small"
            color="primary"
            aria-label={isPlaying ? 'Pauza' : 'Odtwarzaj'}
          >
            {isPlaying ? <Pause /> : <PlayArrow />}
          </IconButton>
        </Paper>
      </div>
    </div>
  );
};
