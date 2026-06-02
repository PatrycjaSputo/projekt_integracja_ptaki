import { useState, useEffect } from 'react';
import { Container, CircularProgress, Box } from '@mui/material';
import { MainLayout } from '@/components/MainLayout';
import { api } from '@/lib/axios';
import { Outlet } from 'react-router-dom';

export const Dashboard = () => {
  // Metadata state
  const [cities, setCities] = useState<string[]>([]);
  const [species, setSpecies] = useState<string[]>([]);
  const [years, setYears] = useState<number[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  // Filter state
  const [selectedCity, setSelectedCity] = useState('');
  const [selectedYear, setSelectedYear] = useState(2024);
  const [selectedSpecies, setSelectedSpecies] = useState<string>('');
  const [trends, setTrends] = useState<any[]>([]);
  const [isSearching, setIsSearching] = useState(false);

  // Load metadata on mount from options endpoint
  useEffect(() => {
    const fetchMetadata = async () => {
      setIsLoading(true);
      try {
        const response = await api.get('/api/analytics/options');
        const { cities: optCities, years: optYears, species: optSpecies } = response.data;
        
        setCities(optCities || []);
        setSpecies(optSpecies || []);
        setYears(optYears || []);

        if (optCities && optCities.length > 0) {
          setSelectedCity(optCities[0]);
        }
        if (optSpecies && optSpecies.length > 0) {
          setSelectedSpecies(optSpecies[0]);
        }
        if (optYears && optYears.length > 0) {
          // Prefer 2024 if available, otherwise pick the first one
          if (optYears.includes(2024)) {
            setSelectedYear(2024);
          } else {
            setSelectedYear(optYears[0]);
          }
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
    if (!selectedCity || !selectedYear || !selectedSpecies) return;

    const fetchTrends = async () => {
      setIsSearching(true);
      try {
        const params = new URLSearchParams();
        params.append('city', selectedCity);
        params.append('year', selectedYear.toString());
        params.append('birds', selectedSpecies);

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
  }, [selectedCity, selectedYear, selectedSpecies]);

  if (isLoading) {
    return (
      <Box display="flex" alignItems="center" justifyContent="center" minHeight="100vh" bgcolor="#090d16">
        <CircularProgress color="primary" />
      </Box>
    );
  }

  const contextValue = {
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
  };

  return (
    <MainLayout>
      <Container maxWidth="lg" style={{ paddingTop: '24px', paddingBottom: '24px' }}>
        <Outlet context={contextValue} />
      </Container>
    </MainLayout>
  );
};
