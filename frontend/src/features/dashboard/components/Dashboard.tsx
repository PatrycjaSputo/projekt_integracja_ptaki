import { useState } from 'react';
import { Container } from '@mui/material';
import { MainLayout } from '@/components/MainLayout';
import { WeeklyTrends } from './WeeklyTrends';
import { NormsAnalysis } from './NormsAnalysis';
import { MapView } from './MapView';

export const Dashboard = () => {
  const [activeTab, setActiveTab] = useState('trends');

  return (
    <MainLayout activeTab={activeTab} setActiveTab={setActiveTab}>
      <Container maxWidth="lg" style={{ paddingTop: '24px', paddingBottom: '24px' }}>
        {activeTab === 'trends' && <WeeklyTrends />}
        {activeTab === 'norms' && <NormsAnalysis />}
        {activeTab === 'map' && <MapView />}
      </Container>
    </MainLayout>
  );
};
