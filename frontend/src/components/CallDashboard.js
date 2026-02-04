import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import LiveCall from './LiveCall';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;
const WS_URL = BACKEND_URL.replace('https://', 'wss://').replace('http://', 'ws://') + '/ws';

const CallDashboard = () => {
  const [activeCalls, setActiveCalls] = useState([]);
  const [loading, setLoading] = useState(true);
  const wsRef = useRef(null);
  const reconnectTimeout = useRef(null);

  useEffect(() => {
    fetchActiveCalls();
    connectWebSocket();

    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
      if (reconnectTimeout.current) {
        clearTimeout(reconnectTimeout.current);
      }
    };
  }, []);

  const fetchActiveCalls = async () => {
    try {
      const response = await axios.get(`${API}/calls`, {
        params: { status: 'active' }
      });
      setActiveCalls(response.data);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching active calls:', error);
      setLoading(false);
    }
  };

  const connectWebSocket = () => {
    try {
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => {
        console.log('WebSocket connected');
        // Send ping to keep connection alive
        const pingInterval = setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ action: 'ping' }));
          }
        }, 30000);

        ws.pingInterval = pingInterval;
      };

      ws.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data);
          handleWebSocketMessage(message);
        } catch (error) {
          console.error('Error parsing WebSocket message:', error);
        }
      };

      ws.onerror = (error) => {
        console.error('WebSocket error:', error);
      };

      ws.onclose = () => {
        console.log('WebSocket disconnected');
        if (ws.pingInterval) {
          clearInterval(ws.pingInterval);
        }
        // Reconnect after 3 seconds
        reconnectTimeout.current = setTimeout(() => {
          console.log('Reconnecting WebSocket...');
          connectWebSocket();
        }, 3000);
      };
    } catch (error) {
      console.error('Error connecting to WebSocket:', error);
    }
  };

  const handleWebSocketMessage = (message) => {
    console.log('WebSocket message:', message);

    if (message.type === 'call_status') {
      if (message.data.status === 'active') {
        // New call started
        fetchActiveCalls();
      } else if (message.data.status === 'completed') {
        // Call ended, remove from active list
        setActiveCalls(prev => prev.filter(call => call.id !== message.call_id));
      }
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-3xl font-bold text-white" data-testid="dashboard-title">Live Calls</h2>
          <p className="text-slate-400 mt-1">Real-time transcription and AI insights</p>
        </div>
        <div className="flex items-center space-x-4">
          <div className="bg-slate-800 rounded-lg px-4 py-2 border border-slate-700">
            <div className="text-sm text-slate-400">Active Calls</div>
            <div className="text-2xl font-bold text-white" data-testid="active-calls-count">{activeCalls.length}</div>
          </div>
        </div>
      </div>

      {/* Active Calls Grid */}
      {activeCalls.length === 0 ? (
        <div className="bg-slate-800 rounded-lg p-12 text-center border border-slate-700" data-testid="no-active-calls">
          <div className="w-16 h-16 mx-auto mb-4 bg-slate-700 rounded-full flex items-center justify-center">
            <svg className="w-8 h-8 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 5a2 2 0 012-2h3.28a1 1 0 01.948.684l1.498 4.493a1 1 0 01-.502 1.21l-2.257 1.13a11.042 11.042 0 005.516 5.516l1.13-2.257a1 1 0 011.21-.502l4.493 1.498a1 1 0 01.684.949V19a2 2 0 01-2 2h-1C9.716 21 3 14.284 3 6V5z" />
            </svg>
          </div>
          <h3 className="text-xl font-semibold text-white mb-2">No Active Calls</h3>
          <p className="text-slate-400">Waiting for incoming calls...</p>
          <div className="mt-4 text-sm text-slate-500">
            <p>Make sure:</p>
            <ul className="mt-2 space-y-1">
              <li>✓ AudioSocket server is running</li>
              <li>✓ FreePBX is configured</li>
              <li>✓ VPN tunnel is active</li>
            </ul>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6">
          {activeCalls.map(call => (
            <LiveCall key={call.id} call={call} />
          ))}
        </div>
      )}

      {/* System Status */}
      <div className="bg-slate-800 rounded-lg p-6 border border-slate-700">
        <h3 className="text-lg font-semibold text-white mb-4">System Status</h3>
        <div className="grid grid-cols-3 gap-4">
          <StatusCard 
            label="AudioSocket Server"
            status="running"
            icon="server"
          />
          <StatusCard 
            label="Whisper (GPU)"
            status="ready"
            icon="cpu"
          />
          <StatusCard 
            label="Ollama AI"
            status="ready"
            icon="brain"
          />
        </div>
      </div>
    </div>
  );
};

const StatusCard = ({ label, status, icon }) => {
  const statusColors = {
    running: 'text-green-400 bg-green-400/10',
    ready: 'text-blue-400 bg-blue-400/10',
    error: 'text-red-400 bg-red-400/10'
  };

  const icons = {
    server: (
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 12h14M5 12a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v4a2 2 0 01-2 2M5 12a2 2 0 00-2 2v4a2 2 0 002 2h14a2 2 0 002-2v-4a2 2 0 00-2-2m-2-4h.01M17 16h.01" />
    ),
    cpu: (
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 3v2m6-2v2M9 19v2m6-2v2M5 9H3m2 6H3m18-6h-2m2 6h-2M7 19h10a2 2 0 002-2V7a2 2 0 00-2-2H7a2 2 0 00-2 2v10a2 2 0 002 2zM9 9h6v6H9V9z" />
    ),
    brain: (
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
    )
  };

  return (
    <div className="bg-slate-700/50 rounded-lg p-4">
      <div className="flex items-center space-x-3">
        <div className={`w-10 h-10 rounded-lg ${statusColors[status]} flex items-center justify-center`}>
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            {icons[icon]}
          </svg>
        </div>
        <div>
          <div className="text-sm text-slate-400">{label}</div>
          <div className={`text-xs font-semibold ${statusColors[status].split(' ')[0]} uppercase`}>
            {status}
          </div>
        </div>
      </div>
    </div>
  );
};

export default CallDashboard;
