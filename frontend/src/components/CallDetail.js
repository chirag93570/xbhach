import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { useParams, useNavigate } from 'react-router-dom';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const CallDetail = () => {
  const { callId } = useParams();
  const navigate = useNavigate();
  const [call, setCall] = useState(null);
  const [transcript, setTranscript] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchCallDetails();
  }, [callId]);

  const fetchCallDetails = async () => {
    try {
      setLoading(true);
      const [callResponse, transcriptResponse] = await Promise.all([
        axios.get(`${API}/calls/${callId}`),
        axios.get(`${API}/calls/${callId}/transcript`)
      ]);
      setCall(callResponse.data);
      setTranscript(transcriptResponse.data);
    } catch (error) {
      console.error('Error fetching call details:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  if (!call) {
    return (
      <div className="bg-slate-800 rounded-lg p-12 text-center border border-slate-700">
        <h3 className="text-xl font-semibold text-white mb-2">Call Not Found</h3>
        <button
          onClick={() => navigate('/history')}
          className="mt-4 bg-blue-600 hover:bg-blue-700 text-white px-6 py-2 rounded-lg transition-colors"
        >
          Back to History
        </button>
      </div>
    );
  }

  const analysis = transcript?.json_analysis;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <button
          onClick={() => navigate('/history')}
          className="flex items-center space-x-2 text-slate-400 hover:text-white transition-colors"
        >
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
          <span>Back to History</span>
        </button>
      </div>

      {/* Call Summary Card */}
      <div className="bg-gradient-to-r from-blue-600 to-purple-600 rounded-lg p-8 text-white">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold mb-2">{call.phone_number || call.company_name || 'Unknown Caller'}</h1>
            <div className="flex items-center space-x-4 text-blue-100">
              <span className="capitalize">{call.call_direction} Call</span>
              <span>•</span>
              <span>{new Date(call.started_at || call.timestamp).toLocaleString()}</span>
              {call.duration_seconds && (
                <>
                  <span>•</span>
                  <span>{Math.floor(call.duration_seconds / 60)}:{(call.duration_seconds % 60).toString().padStart(2, '0')}</span>
                </>
              )}
            </div>
          </div>
          <div className={`px-4 py-2 rounded-full text-sm font-semibold ${
            call.outcome === 'Completed' || call.outcome === 'Positive' ? 'bg-green-500/30 text-green-100' :
            call.outcome === 'Active' ? 'bg-yellow-500/30 text-yellow-100' :
            'bg-red-500/30 text-red-100'
          }`}>
            {call.outcome}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-6">
        {/* Main Content - 2 columns */}
        <div className="col-span-2 space-y-6">
          {/* AI Summary */}
          {analysis?.summary && (
            <div className="bg-slate-800 rounded-lg p-6 border border-slate-700">
              <h2 className="text-xl font-bold text-white mb-4 flex items-center space-x-2">
                <svg className="w-6 h-6 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                <span>AI Summary</span>
              </h2>
              <p className="text-slate-300 leading-relaxed">{analysis.summary}</p>
            </div>
          )}

          {/* Full Transcript */}
          <div className="bg-slate-800 rounded-lg p-6 border border-slate-700">
            <h2 className="text-xl font-bold text-white mb-4 flex items-center space-x-2">
              <svg className="w-6 h-6 text-purple-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
              </svg>
              <span>Full Transcript</span>
            </h2>
            {transcript?.segments && transcript.segments.length > 0 ? (
              <div className="space-y-4">
                {transcript.segments.map((segment, index) => (
                  <div key={index} className="flex items-start space-x-3">
                    <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 text-sm font-semibold ${
                      segment.speaker === 'agent'
                        ? 'bg-blue-500/20 text-blue-400'
                        : segment.speaker === 'customer'
                        ? 'bg-purple-500/20 text-purple-400'
                        : 'bg-slate-500/20 text-slate-400'
                    }`}>
                      {segment.speaker === 'agent' ? 'A' : segment.speaker === 'customer' ? 'C' : '?'}
                    </div>
                    <div className="flex-1">
                      <div className="text-xs text-slate-500 mb-1">
                        {Math.floor(segment.start_offset / 60)}:{(Math.floor(segment.start_offset) % 60).toString().padStart(2, '0')}
                      </div>
                      <p className="text-slate-300 leading-relaxed">{segment.content}</p>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-slate-400 text-center py-8">
                {transcript?.full_text || 'No transcript available'}
              </p>
            )}
          </div>
        </div>

        {/* Sidebar - 1 column */}
        <div className="space-y-6">
          {/* Sentiment */}
          {analysis?.sentiment_score !== undefined && (
            <div className="bg-slate-800 rounded-lg p-6 border border-slate-700">
              <h3 className="text-sm font-semibold text-slate-400 mb-3 uppercase">Sentiment</h3>
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-2xl font-bold text-white">
                    {(analysis.sentiment_score * 100).toFixed(0)}%
                  </span>
                  <span className={`text-sm font-semibold ${
                    analysis.sentiment_score > 0.5 ? 'text-green-400' :
                    analysis.sentiment_score > 0 ? 'text-yellow-400' :
                    'text-red-400'
                  }`}>
                    {analysis.sentiment_score > 0.5 ? 'Positive' :
                     analysis.sentiment_score > 0 ? 'Neutral' :
                     'Negative'}
                  </span>
                </div>
                <div className="w-full bg-slate-700 rounded-full h-3 overflow-hidden">
                  <div
                    className={`h-full transition-all ${
                      analysis.sentiment_score >= 0 ? 'bg-gradient-to-r from-green-400 to-green-500' : 'bg-gradient-to-r from-red-500 to-red-400'
                    }`}
                    style={{ width: `${Math.abs(analysis.sentiment_score) * 100}%` }}
                  />
                </div>
              </div>
            </div>
          )}

          {/* Intent & Urgency */}
          <div className="bg-slate-800 rounded-lg p-6 border border-slate-700">
            <h3 className="text-sm font-semibold text-slate-400 mb-4 uppercase">Classification</h3>
            <div className="space-y-4">
              {analysis?.customer_intent && (
                <div>
                  <div className="text-xs text-slate-500 mb-2">Intent</div>
                  <div className="bg-blue-500/20 text-blue-400 px-3 py-2 rounded-lg text-sm font-medium capitalize">
                    {analysis.customer_intent}
                  </div>
                </div>
              )}
              {analysis?.urgency_level && (
                <div>
                  <div className="text-xs text-slate-500 mb-2">Urgency</div>
                  <div className={`px-3 py-2 rounded-lg text-sm font-medium capitalize ${
                    analysis.urgency_level === 'high' ? 'bg-red-500/20 text-red-400' :
                    analysis.urgency_level === 'medium' ? 'bg-yellow-500/20 text-yellow-400' :
                    'bg-green-500/20 text-green-400'
                  }`}>
                    {analysis.urgency_level}
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Key Topics */}
          {analysis?.key_topics && analysis.key_topics.length > 0 && (
            <div className="bg-slate-800 rounded-lg p-6 border border-slate-700">
              <h3 className="text-sm font-semibold text-slate-400 mb-3 uppercase">Key Topics</h3>
              <div className="flex flex-wrap gap-2">
                {analysis.key_topics.map((topic, index) => (
                  <span key={index} className="bg-purple-500/20 text-purple-400 px-3 py-1 rounded-full text-xs font-medium">
                    {topic}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Action Items */}
          {analysis?.action_items && analysis.action_items.length > 0 && (
            <div className="bg-slate-800 rounded-lg p-6 border border-slate-700">
              <h3 className="text-sm font-semibold text-slate-400 mb-3 uppercase">Action Items</h3>
              <div className="space-y-2">
                {analysis.action_items.map((item, index) => (
                  <div key={index} className="flex items-start space-x-2 text-sm">
                    <div className="w-5 h-5 rounded bg-blue-500/20 text-blue-400 flex items-center justify-center flex-shrink-0 mt-0.5">
                      <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                    </div>
                    <div className="flex-1">
                      <p className="text-white">{item.task}</p>
                      {item.assignee && (
                        <span className="text-xs text-slate-500 capitalize">Assigned to: {item.assignee}</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default CallDetail;
