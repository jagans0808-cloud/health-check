import React from 'react';
import {
  Activity,
  Users,
  Mic,
  MapPin,
  Cpu,
  Columns,
  History,
  FileText,
  Radio
} from 'lucide-react';
import { HealthResponse } from '../types';

interface NavbarProps {
  currentTab: string;
  setCurrentTab: (tab: string) => void;
  health: HealthResponse | null;
}

export const Navbar: React.FC<NavbarProps> = ({ currentTab, setCurrentTab, health }) => {
  const navItems = [
    { id: 'dashboard', label: 'Dashboard', icon: Activity },
    { id: 'patients', label: 'Patients', icon: Users },
    { id: 'recording', label: 'Record / Upload', icon: Mic },
    { id: 'lung-map', label: 'Lung Map', icon: MapPin },
    { id: 'analysis', label: 'Acoustic Analysis', icon: Cpu },
    { id: 'comparison', label: 'Bilateral Comparison', icon: Columns },
    { id: 'history', label: 'History', icon: History },
    { id: 'reports', label: 'Reports', icon: FileText },
  ];

  const isHealthy = health?.status === 'healthy';

  return (
    <header className="navbar">
      <div className="navbar-container">
        {/* Brand */}
        <div className="brand" onClick={() => setCurrentTab('dashboard')} style={{ cursor: 'pointer' }}>
          <div className="brand-icon">
            <Radio size={22} />
          </div>
          <div>
            <div className="brand-title">Smart Lung Mapping System</div>
            <div className="brand-subtitle">Biomedical Auscultation & Symmetry Analysis</div>
          </div>
        </div>

        {/* Navigation items */}
        <nav>
          <ul className="nav-links">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = currentTab === item.id;
              return (
                <li key={item.id}>
                  <button
                    className={`nav-item ${isActive ? 'active' : ''}`}
                    onClick={() => setCurrentTab(item.id)}
                  >
                    <Icon size={16} />
                    <span>{item.label}</span>
                  </button>
                </li>
              );
            })}
          </ul>
        </nav>

        {/* Backend & Model Status Indicator */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
          <div className="system-status-badge">
            <span className={`status-dot ${isHealthy ? 'healthy' : 'error'}`} />
            <span>{isHealthy ? 'Backend Connected' : 'Offline'}</span>
          </div>

          {health?.model_version && (
            <div className="system-status-badge" style={{ borderColor: 'var(--accent-teal)' }}>
              <Cpu size={12} style={{ color: 'var(--accent-teal)' }} />
              <span style={{ color: 'var(--accent-teal)', fontWeight: 600 }}>
                {health.model_version}
              </span>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};

