import { useState, useEffect } from 'react';
import { Container, CircularProgress, Box } from '@mui/material';
import { MainLayout } from '@/components/MainLayout';
import { api } from '@/lib/axios';
import { WeeklyTrends } from './WeeklyTrends';
import { NormsAnalysis } from './NormsAnalysis';
import { MapView } from './MapView';

export const Dashboard = () => {
  const [activeTab, setActiveTab] = useState('trends');
  
  // Metadata state
  const [locations, setLocations] = useState<any[]>([]);
  const [species, setSpecies] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  // Filter state
  const [selectedStation, setSelectedStation] = useState('');
  const [selectedYear, setSelectedYear] = useState(2024);
  const [selectedSpecies, setSelectedSpecies] = useState<string[]>([]);
  const [trends, setTrends] = useState<any[]>([]);
  const [isSearching, setIsSearching] = useState(false);

  // Load locations and species metadata on mount
  useEffect(() => {
    const fetchMetadata = async () => {
      setIsLoading(true);
      try {
        const [locRes, specRes] = await Promise.all([
          api.get('/api/stations'),
          api.get('/api/birds')
        ]);
        setLocations(locRes.data);
        setSpecies(specRes.data);

        if (locRes.data.length > 0) {
          setSelectedStation(locRes.data[0].station_code);
        }
        if (specRes.data.length > 0) {
          setSelectedSpecies([specRes.data[0].species_name]);
        }
      } catch (err) {
        console.error('Failed to load initial metadata:', err);
      } finally {
        setIsLoading(false);
      }
    };
    fetchMetadata();
  }, []);

  // Fetch trends when filters change
  useEffect(() => {
    if (!selectedStation) return;

    const fetchTrends = async () => {
      setIsSearching(true);
      try {
        const params = new URLSearchParams();
        params.append('station_code', selectedStation);
        params.append('year_from', selectedYear.toString());
        params.append('year_to', selectedYear.toString());

        if (selectedSpecies.length > 0) {
          selectedSpecies.forEach(sp => params.append('birds', sp));
        }

        const response = await api.get(`/api/analytics/weekly-trends?${params.toString()}`);
        setTrends(response.data);
      } catch (err) {
        console.error('Failed to load weekly trends:', err);
        setTrends([]);
      } finally {
        setIsSearching(false);
      }
    };

    fetchTrends();
  }, [selectedStation, selectedYear, selectedSpecies]);

  if (isLoading) {
    return (
      <Box display="flex" alignItems="center" justifyContent="center" minHeight="100vh" bgcolor="#090d16">
        <CircularProgress color="primary" />
      </Box>
    );
  }

  return (
    <MainLayout activeTab={activeTab} setActiveTab={setActiveTab}>
      <Container maxWidth="lg" style={{ paddingTop: '24px', paddingBottom: '24px' }}>
        {activeTab === 'trends' && (
          <WeeklyTrends 
            locations={locations}
            species={species}
            selectedStation={selectedStation}
            setSelectedStation={setSelectedStation}
            selectedYear={selectedYear}
            setSelectedYear={setSelectedYear}
            selectedSpecies={selectedSpecies}
            setSelectedSpecies={setSelectedSpecies}
            trends={trends}
            isSearching={isSearching}
          />
        )}

        {activeTab === 'norms' && (
          <NormsAnalysis 
            locations={locations}
            selectedStation={selectedStation}
            setSelectedStation={setSelectedStation}
            selectedYear={selectedYear}
            setSelectedYear={setSelectedYear}
            trends={trends}
            isSearching={isSearching}
          />
        )}

        {activeTab === 'map' && (
          <MapView 
            species={species}
          />
        )}
      </Container>
    </MainLayout>
  );
};
