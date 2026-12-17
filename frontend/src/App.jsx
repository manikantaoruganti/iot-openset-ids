import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Overview } from './pages/Overview';
import { TrafficAnalysis } from './pages/TrafficAnalysis';
import { UploadDataset } from './pages/UploadDataset';
import { ThreatDetection } from './pages/ThreatDetection';
import { ModelPerformance } from './pages/ModelPerformance';
import { Reports } from './pages/Reports';
import { NotFound } from './pages/NotFound';

export default function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<Overview />} />
        <Route path="/traffic" element={<TrafficAnalysis />} />
        <Route path="/datasets/upload" element={<UploadDataset />} />
        <Route path="/threats" element={<ThreatDetection />} />
        <Route path="/models" element={<ModelPerformance />} />
        <Route path="/reports" element={<Reports />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </Router>
  );
}
