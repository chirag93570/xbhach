import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import '@/App.css';

import CallDashboard from './components/CallDashboard';
import CallHistory from './components/CallHistory';
import CallDetail from './components/CallDetail';
import Analytics from './components/Analytics';
import Navigation from './components/Navigation';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [isConnected, setIsConnected] = useState(false);

  useEffect(() => {
    // Test backend connection
    const testConnection = async () => {
      try {
        const response = await axios.get(`${API}/`);
        if (response.data) {
          setIsConnected(true);
          console.log('Backend connected:', response.data);
        }
      } catch (error) {
        console.error('Backend connection failed:', error);
        setIsConnected(false);
      }
    };

    testConnection();
    const interval = setInterval(testConnection, 30000); // Check every 30s

    return () => clearInterval(interval);
  }, []);

  return (
    <div className="App min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900">
      <BrowserRouter>
        <Navigation isConnected={isConnected} />
        
        <div className="container mx-auto px-4 py-8">
          <Routes>
            <Route path="/" element={<CallDashboard />} />
            <Route path="/history" element={<CallHistory />} />
            <Route path="/calls/:callId" element={<CallDetail />} />
            <Route path="/analytics" element={<Analytics />} />
          </Routes>
        </div>
      </BrowserRouter>
    </div>
  );
}

export default App;
