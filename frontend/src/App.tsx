import React, { useState, useEffect } from 'react';
import { Navbar } from './components/Navbar';
import { DashboardPage } from './pages/DashboardPage';
import { PatientsPage } from './pages/PatientsPage';
import { RecordingPage } from './pages/RecordingPage';
import { LungMapPage } from './pages/LungMapPage';
import { AnalysisPage } from './pages/AnalysisPage';
import { ComparisonPage } from './pages/ComparisonPage';
import { HistoryPage } from './pages/HistoryPage';
import { ReportsPage } from './pages/ReportsPage';
import { HealthResponse } from './types';
import { apiService } from './services/api';

export const App: React.FC = () => {
  const [currentTab, setCurrentTab] = useState('dashboard');
  const [tabContext, setTabContext] = useState<any>({});
  const [health, setHealth] = useState<HealthResponse | null>(null);

  const checkHealth = async () => {
    try {
      const data = await apiService.getHealth();
      setHealth(data);
    } catch {
      setHealth({
        status: 'offline',
        project_name: 'Smart Lung Mapping System',
        version: '1.0.0',
        active_model_loaded: false,
        timestamp: new Date().toISOString()
      });
    }
  };

  useEffect(() => {
    checkHealth();
    const interval = setInterval(checkHealth, 30000); // 30s heartbeat
    return () => clearInterval(interval);
  }, []);

  const navigateTo = (tab: string, context?: any) => {
    if (context) setTabContext(context);
    setCurrentTab(tab);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <div className="app-layout">
      {/* Top Navigation */}
      <Navbar
        currentTab={currentTab}
        setCurrentTab={(tab) => navigateTo(tab)}
        health={health}
      />

      {/* Main Content Area */}
      <main className="main-content">
        {currentTab === 'dashboard' && (
          <DashboardPage onNavigate={navigateTo} />
        )}

        {currentTab === 'patients' && (
          <PatientsPage onNavigate={navigateTo} />
        )}

        {currentTab === 'recording' && (
          <RecordingPage
            initialPatientId={tabContext.patientId}
            initialSessionId={tabContext.sessionId}
            initialLocation={tabContext.location}
            onNavigate={navigateTo}
          />
        )}

        {currentTab === 'lung-map' && (
          <LungMapPage
            initialSessionId={tabContext.sessionId}
            onNavigate={navigateTo}
          />
        )}

        {currentTab === 'analysis' && (
          <AnalysisPage
            initialRecordingId={tabContext.recordingId}
            onNavigate={navigateTo}
          />
        )}

        {currentTab === 'comparison' && (
          <ComparisonPage
            initialSessionId={tabContext.sessionId}
            onNavigate={navigateTo}
          />
        )}

        {currentTab === 'history' && (
          <HistoryPage
            initialPatientId={tabContext.patientId}
            onNavigate={navigateTo}
          />
        )}

        {currentTab === 'reports' && (
          <ReportsPage
            initialSessionId={tabContext.sessionId}
          />
        )}
      </main>

      {/* Footer */}
      <footer className="footer">
        <div>
          <strong>Smart Lung Mapping System</strong> &bull; Student Biomedical Engineering Prototype &bull; Windows 11 &amp; Visual Studio Code
        </div>
        <div style={{ fontSize: '0.75rem', marginTop: '0.25rem', color: '#94a3b8' }}>
          Disclaimer: Research &amp; Educational Tool Only. Not intended for clinical diagnostic use or autonomous disease classification.
        </div>
      </footer>
    </div>
  );
};

export default App;

