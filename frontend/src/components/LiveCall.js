import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;
const WS_URL = BACKEND_URL.replace('https://', 'wss://').replace('http://', 'ws://') + '/ws';

const LiveCall = ({ call }) => {
  const [transcript, setTranscript] = useState([]);
  const [aiAnalysis, setAiAnalysis] = useState(null);
  const [suggestion, setSuggestion] = useState(null);
  const wsRef = useRef(null);
  const transcriptEndRef = useRef(null);

  useEffect(() => {
    // Subscribe to WebSocket updates for this specific call
    const ws = new WebSocket(WS_URL);
    wsRef.current = ws;

    ws.onopen = () => {
      // Subscribe to this call
      ws.send(JSON.stringify({
        action: 'subscribe',
        call_id: call.id
      }));
    };

    ws.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data);
        handleWebSocketMessage(message);
      } catch (error) {
        console.error('Error parsing WebSocket message:', error);
      }
    };

    return () => {
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({
          action: 'unsubscribe',
          call_id: call.id
        }));
      }
      ws.close();
    };
  }, [call.id]);

  useEffect(() => {
    // Auto-scroll to latest transcript
    transcriptEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [transcript]);

  const handleWebSocketMessage = (message) => {
    if (message.call_id !== call.id) return;

    if (message.type === 'transcript_segment') {
      // Add new transcript segment
      setTranscript(prev => [...prev, message.data]);
    } else if (message.type === 'ai_analysis') {
      // Update AI analysis
      setAiAnalysis(message.data);
    } else if (message.type === 'realtime_suggestion') {
      // Show real-time suggestion
      setSuggestion(message.data.suggestion);
      // Clear suggestion after 10 seconds
      setTimeout(() => setSuggestion(null), 10000);
    }
  };

  const formatDuration = (startTime) => {
    const start = new Date(startTime);
    const now = new Date();
    const diff = Math.floor((now - start) / 1000);
    const minutes = Math.floor(diff / 60);
    const seconds = diff % 60;
    return `${minutes}:${seconds.toString().padStart(2, '0')}`;
  };

  const [duration, setDuration] = useState('0:00');

  useEffect(() => {
    const interval = setInterval(() => {
      setDuration(formatDuration(call.started_at));
    }, 1000);

    return () => clearInterval(interval);
  }, [call.started_at]);

  return (
    <div className="bg-slate-800 rounded-lg border border-slate-700 overflow-hidden shadow-xl" data-testid="live-call-card">
      {/* Call Header */}
      <div className="bg-gradient-to-r from-blue-600 to-purple-600 p-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <div className="w-12 h-12 bg-white/20 rounded-full flex items-center justify-center backdrop-blur-sm">
              <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
              </svg>
            </div>
            <div>
              <h3 className="text-xl font-bold text-white" data-testid="caller-id">{call.caller_id || 'Unknown'}</h3>
              <p className="text-blue-100 text-sm">
                {call.direction === 'inbound' ? 'Inbound' : 'Outbound'} Call
              </p>
            </div>
          </div>
          <div className="text-right">
            <div className="flex items-center space-x-2 text-white">
              <div className="w-3 h-3 bg-red-400 rounded-full animate-pulse"></div>
              <span className="text-2xl font-mono font-bold" data-testid="call-duration">{duration}</span>
            </div>
            <p className="text-blue-100 text-sm mt-1">
              Started {new Date(call.started_at).toLocaleTimeString()}
            </p>
          </div>
        </div>
      </div>

      {/* Real-time Suggestion Banner */}
      {suggestion && (
        <div className="bg-yellow-500/20 border-l-4 border-yellow-500 p-4 animate-pulse" data-testid="ai-suggestion">
          <div className="flex items-center space-x-3">
            <svg className="w-5 h-5 text-yellow-400 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
            </svg>
            <div>
              <div className="text-xs font-semibold text-yellow-400 uppercase mb-1">AI Suggestion</div>
              <div className="text-sm text-white font-medium">{suggestion}</div>
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-2 gap-6 p-6">
        {/* Live Transcript */}
        <div>
          <div className="flex items-center justify-between mb-4">
            <h4 className="text-lg font-semibold text-white">Live Transcript</h4>
            <span className="text-xs text-slate-400">Real-time</span>
          </div>
          <div className="bg-slate-900 rounded-lg p-4 h-64 overflow-y-auto space-y-3 scrollbar-thin scrollbar-thumb-slate-700" data-testid="transcript-container">
            {transcript.length === 0 ? (
              <div className="flex items-center justify-center h-full text-slate-500">
                <div className="text-center">
                  <svg className="w-12 h-12 mx-auto mb-2 text-slate-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
                  </svg>
                  <p className="text-sm">Waiting for audio...</p>
                </div>
              </div>
            ) : (
              transcript.map((segment, index) => (
                <div key={index} className="flex items-start space-x-3" data-testid="transcript-segment">
                  <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${
                    segment.speaker === 'agent' 
                      ? 'bg-blue-500/20 text-blue-400'
                      : 'bg-purple-500/20 text-purple-400'
                  }`}>
                    {segment.speaker === 'agent' ? 'A' : 'C'}
                  </div>
                  <div className="flex-1">
                    <div className="text-xs text-slate-500 mb-1">
                      {new Date(segment.start * 1000).toISOString().substr(14, 5)}
                    </div>
                    <p className="text-sm text-white leading-relaxed">{segment.text}</p>
                  </div>
                </div>
              ))
            )}
            <div ref={transcriptEndRef} />
          </div>
        </div>

        {/* AI Insights */}
        <div>
          <div className="flex items-center justify-between mb-4">
            <h4 className="text-lg font-semibold text-white">AI Insights</h4>
            {aiAnalysis && (
              <span className="text-xs text-green-400">✓ Analyzed</span>
            )}
          </div>
          <div className="space-y-4">
            {aiAnalysis ? (
              <>
                {/* Sentiment */}
                <div className="bg-slate-900 rounded-lg p-4" data-testid="sentiment-card">
                  <div className="text-xs text-slate-400 mb-2">Sentiment</div>
                  <div className="flex items-center space-x-3">
                    <div className="flex-1 bg-slate-700 rounded-full h-2 overflow-hidden">
                      <div 
                        className={`h-full transition-all ${
                          aiAnalysis.sentiment_score >= 0 ? 'bg-green-500' : 'bg-red-500'
                        }`}
                        style={{ width: `${Math.abs(aiAnalysis.sentiment_score) * 100}%` }}
                      />
                    </div>
                    <span className="text-sm font-semibold text-white">
                      {(aiAnalysis.sentiment_score * 100).toFixed(0)}%
                    </span>
                  </div>
                </div>

                {/* Intent */}
                <div className="bg-slate-900 rounded-lg p-4">
                  <div className="text-xs text-slate-400 mb-2">Customer Intent</div>
                  <div className="inline-flex items-center space-x-2 bg-blue-500/20 text-blue-400 px-3 py-1 rounded-full text-sm font-medium">
                    <span>{aiAnalysis.customer_intent}</span>
                  </div>
                </div>

                {/* Urgency */}
                <div className="bg-slate-900 rounded-lg p-4">
                  <div className="text-xs text-slate-400 mb-2">Urgency Level</div>
                  <div className={`inline-flex items-center space-x-2 px-3 py-1 rounded-full text-sm font-medium ${
                    aiAnalysis.urgency_level === 'high' ? 'bg-red-500/20 text-red-400' :
                    aiAnalysis.urgency_level === 'medium' ? 'bg-yellow-500/20 text-yellow-400' :
                    'bg-green-500/20 text-green-400'
                  }`}>
                    <span className="uppercase">{aiAnalysis.urgency_level}</span>
                  </div>
                </div>

                {/* Key Topics */}
                {aiAnalysis.key_topics && aiAnalysis.key_topics.length > 0 && (
                  <div className="bg-slate-900 rounded-lg p-4">
                    <div className="text-xs text-slate-400 mb-3">Key Topics</div>
                    <div className="flex flex-wrap gap-2">
                      {aiAnalysis.key_topics.slice(0, 5).map((topic, index) => (
                        <span key={index} className="bg-purple-500/20 text-purple-400 px-2 py-1 rounded text-xs">
                          {topic}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </>
            ) : (
              <div className="bg-slate-900 rounded-lg p-8 text-center">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500 mx-auto mb-3"></div>
                <p className="text-sm text-slate-400">AI analysis in progress...</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default LiveCall;
