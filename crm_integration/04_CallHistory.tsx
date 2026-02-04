// ================================================
// Enhanced CallHistory Component with AI Insights
// Replace: /my_crm_source_code/components/CallHistory.tsx
// ================================================

import React, { useEffect, useState } from 'react';
import { supabase } from '../services/supabase';
import { Phone, Clock, Calendar, Search, Play, Pause, MessageSquare, TrendingUp, TrendingDown, AlertCircle, X } from 'lucide-react';
import { format } from 'date-fns';
import { AICallLog } from '../services/types';

const CallHistory: React.FC = () => {
  const [logs, setLogs] = useState<AICallLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [playingId, setPlayingId] = useState<string | null>(null);
  const [selectedLog, setSelectedLog] = useState<AICallLog | null>(null);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    fetchLogs();
    
    // Subscribe to real-time updates from Supabase
    const subscription = supabase
      .channel('ai_call_logs_changes')
      .on('postgres_changes', 
        { event: '*', schema: 'public', table: 'ai_call_logs' }, 
        (payload) => {
          console.log('New call log received:', payload);
          fetchLogs(); // Refresh when new call is added
        }
      )
      .subscribe();
    
    return () => {
      subscription.unsubscribe();
    };
  }, []);

  const fetchLogs = async () => {
    const { data, error } = await supabase
      .from('ai_call_logs')
      .select('*')
      .order('timestamp', { ascending: false })
      .limit(100);
    
    if (data) setLogs(data);
    if (error) console.error('Error fetching call logs:', error);
    setLoading(false);
  };

  const filteredLogs = logs.filter(log => 
    log.phone_number?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    log.company_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    log.transcript?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    log.summary?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const getSentimentIcon = (score?: number) => {
    if (!score && score !== 0) return null;
    if (score > 0.3) return <TrendingUp className="text-green-400" size={16} />;
    if (score < -0.3) return <TrendingDown className="text-red-400" size={16} />;
    return <AlertCircle className="text-yellow-400" size={16} />;
  };

  const getSentimentLabel = (score?: number) => {
    if (!score && score !== 0) return 'Unknown';
    if (score > 0.3) return 'Positive';
    if (score < -0.3) return 'Negative';
    return 'Neutral';
  };

  const getSentimentColor = (score?: number) => {
    if (!score && score !== 0) return 'text-gray-400';
    if (score > 0.3) return 'text-green-400';
    if (score < -0.3) return 'text-red-400';
    return 'text-yellow-400';
  };

  const getUrgencyColor = (level?: string) => {
    switch (level) {
      case 'high': return 'bg-red-900/30 text-red-400 border-red-500/30';
      case 'medium': return 'bg-yellow-900/30 text-yellow-400 border-yellow-500/30';
      case 'low': return 'bg-green-900/30 text-green-400 border-green-500/30';
      default: return 'bg-gray-900/30 text-gray-400 border-gray-500/30';
    }
  };

  const getOutcomeColor = (outcome?: string) => {
    const lower = outcome?.toLowerCase() || '';
    if (lower.includes('interested') || lower.includes('positive')) {
      return 'bg-green-900/30 text-green-400';
    }
    if (lower.includes('not interested') || lower.includes('negative')) {
      return 'bg-red-900/30 text-red-400';
    }
    return 'bg-gray-900/30 text-gray-400';
  };

  return (
    <div className="h-full flex flex-col p-6 bg-gray-950 overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold text-gray-100 flex items-center gap-2">
            <Phone className="text-primary-500" /> AI Call History
          </h2>
          <p className="text-sm text-gray-500 mt-1">
            {logs.length} total calls | {filteredLogs.length} shown
          </p>
        </div>
        
        {/* Search Bar */}
        <div className="relative w-96">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-500" size={18} />
          <input
            type="text"
            placeholder="Search by phone, company, or transcript..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-10 pr-4 py-2 bg-gray-900 border border-gray-800 rounded-lg text-gray-300 placeholder-gray-500 focus:outline-none focus:border-primary-500 transition-colors"
          />
        </div>
      </div>

      {/* Table */}
      <div className="bg-gray-900 border border-gray-800 rounded-lg flex-1 overflow-hidden flex flex-col">
        <div className="overflow-auto flex-1">
          <table className="w-full text-left border-collapse">
            <thead className="bg-gray-850 text-xs text-gray-500 uppercase font-medium sticky top-0 z-10">
              <tr>
                <th className="p-4 border-b border-gray-800">Date & Time</th>
                <th className="p-4 border-b border-gray-800">Contact</th>
                <th className="p-4 border-b border-gray-800">Duration</th>
                <th className="p-4 border-b border-gray-800">Sentiment</th>
                <th className="p-4 border-b border-gray-800">Urgency</th>
                <th className="p-4 border-b border-gray-800">Outcome</th>
                <th className="p-4 border-b border-gray-800">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-800">
              {filteredLogs.map((log) => (
                <tr 
                  key={log.id} 
                  className="hover:bg-gray-800/50 transition-colors cursor-pointer"
                  onClick={() => setSelectedLog(log)}
                >
                  <td className="p-4 text-sm text-gray-300">
                    <div className="flex items-center gap-2">
                      <Calendar size={14} className="text-gray-500" />
                      {format(new Date(log.timestamp), 'MMM d, yyyy HH:mm')}
                    </div>
                  </td>
                  
                  <td className="p-4">
                    <div className="flex flex-col">
                      <span className="font-mono text-sm text-primary-400">{log.phone_number}</span>
                      {log.company_name && (
                        <span className="text-xs text-gray-500">{log.company_name}</span>
                      )}
                    </div>
                  </td>
                  
                  <td className="p-4 text-sm text-gray-400">
                    <div className="flex items-center gap-1">
                      <Clock size={14} />
                      {log.duration_seconds > 0 
                        ? `${Math.floor(log.duration_seconds / 60)}:${(log.duration_seconds % 60).toString().padStart(2, '0')}` 
                        : '-'}
                    </div>
                  </td>
                  
                  <td className="p-4">
                    <div className="flex items-center gap-2">
                      {getSentimentIcon(log.sentiment_score)}
                      <span className={`text-xs ${getSentimentColor(log.sentiment_score)}`}>
                        {getSentimentLabel(log.sentiment_score)}
                        {log.sentiment_score !== undefined && log.sentiment_score !== null && (
                          <span className="ml-1 text-gray-600">
                            ({(log.sentiment_score * 100).toFixed(0)}%)
                          </span>
                        )}
                      </span>
                    </div>
                  </td>
                  
                  <td className="p-4">
                    <span className={`text-xs px-2 py-1 rounded border ${getUrgencyColor(log.urgency_level)}`}>
                      {log.urgency_level || 'N/A'}
                    </span>
                  </td>
                  
                  <td className="p-4">
                    <span className={`text-xs px-2 py-1 rounded ${getOutcomeColor(log.outcome)}`}>
                      {log.outcome || 'Unknown'}
                    </span>
                  </td>
                  
                  <td className="p-4">
                    {log.recording_url ? (
                      <button 
                        onClick={(e) => {
                          e.stopPropagation();
                          // Play recording logic
                        }}
                        className="text-primary-400 hover:text-primary-300 transition-colors"
                      >
                        <Play size={16} />
                      </button>
                    ) : (
                      <span className="text-xs text-gray-600 italic">No Rec</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          
          {/* Empty States */}
          {filteredLogs.length === 0 && !loading && (
            <div className="p-10 text-center text-gray-500">
              {searchQuery ? (
                <>
                  <Search className="mx-auto mb-4 text-gray-600" size={48} />
                  <p>No calls match your search query.</p>
                </>
              ) : (
                <>
                  <Phone className="mx-auto mb-4 text-gray-600" size={48} />
                  <p>No call history found. Calls will appear here once logged.</p>
                </>
              )}
            </div>
          )}
          
          {loading && (
            <div className="p-10 text-center text-gray-500">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500 mx-auto"></div>
              <p className="mt-2">Loading call history...</p>
            </div>
          )}
        </div>
      </div>

      {/* Detail Modal */}
      {selectedLog && (
        <div 
          className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4"
          onClick={() => setSelectedLog(null)}
        >
          <div 
            className="bg-gray-900 border border-gray-800 rounded-lg max-w-4xl w-full max-h-[90vh] overflow-hidden shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Modal Header */}
            <div className="p-6 border-b border-gray-800 flex items-center justify-between">
              <div>
                <h3 className="text-xl font-bold text-gray-100">Call Details</h3>
                <p className="text-sm text-gray-500 mt-1">
                  {format(new Date(selectedLog.timestamp), 'MMMM d, yyyy - HH:mm:ss')}
                </p>
              </div>
              <button 
                onClick={() => setSelectedLog(null)}
                className="text-gray-500 hover:text-gray-300 transition-colors"
              >
                <X size={24} />
              </button>
            </div>

            {/* Modal Body */}
            <div className="p-6 overflow-y-auto max-h-[calc(90vh-120px)]">
              {/* Contact Info */}
              <div className="grid grid-cols-2 gap-4 mb-6">
                <div className="bg-gray-850 p-4 rounded-lg">
                  <div className="text-xs text-gray-500 mb-1">Phone Number</div>
                  <div className="text-lg font-mono text-primary-400">{selectedLog.phone_number}</div>
                </div>
                {selectedLog.company_name && (
                  <div className="bg-gray-850 p-4 rounded-lg">
                    <div className="text-xs text-gray-500 mb-1">Company</div>
                    <div className="text-lg text-gray-200">{selectedLog.company_name}</div>
                  </div>
                )}
              </div>

              {/* AI Summary */}
              {selectedLog.summary && (
                <div className="mb-6">
                  <h4 className="text-sm font-semibold text-gray-400 uppercase mb-2 flex items-center gap-2">
                    <MessageSquare size={16} /> AI Summary
                  </h4>
                  <div className="bg-gray-850 p-4 rounded-lg text-gray-300 leading-relaxed">
                    {selectedLog.summary}
                  </div>
                </div>
              )}

              {/* Key Insights Grid */}
              <div className="grid grid-cols-3 gap-4 mb-6">
                <div className="bg-gray-850 p-4 rounded-lg">
                  <div className="text-xs text-gray-500 mb-2">Sentiment</div>
                  <div className="flex items-center gap-2">
                    {getSentimentIcon(selectedLog.sentiment_score)}
                    <span className={`text-sm font-semibold ${getSentimentColor(selectedLog.sentiment_score)}`}>
                      {getSentimentLabel(selectedLog.sentiment_score)}
                    </span>
                  </div>
                  {selectedLog.sentiment_score !== undefined && selectedLog.sentiment_score !== null && (
                    <div className="text-xs text-gray-600 mt-1">
                      Score: {(selectedLog.sentiment_score * 100).toFixed(0)}%
                    </div>
                  )}
                </div>
                
                {selectedLog.customer_intent && (
                  <div className="bg-gray-850 p-4 rounded-lg">
                    <div className="text-xs text-gray-500 mb-2">Customer Intent</div>
                    <div className="text-sm font-semibold text-gray-200 capitalize">
                      {selectedLog.customer_intent}
                    </div>
                  </div>
                )}
                
                {selectedLog.urgency_level && (
                  <div className="bg-gray-850 p-4 rounded-lg">
                    <div className="text-xs text-gray-500 mb-2">Urgency Level</div>
                    <span className={`text-xs px-2 py-1 rounded border ${getUrgencyColor(selectedLog.urgency_level)}`}>
                      {selectedLog.urgency_level}
                    </span>
                  </div>
                )}
              </div>

              {/* Key Topics */}
              {selectedLog.key_topics && selectedLog.key_topics.length > 0 && (
                <div className="mb-6">
                  <h4 className="text-sm font-semibold text-gray-400 uppercase mb-2">Key Topics Discussed</h4>
                  <div className="flex flex-wrap gap-2">
                    {selectedLog.key_topics.map((topic, idx) => (
                      <span 
                        key={idx}
                        className="px-3 py-1 bg-primary-900/20 text-primary-400 border border-primary-500/30 rounded-full text-xs"
                      >
                        {topic}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Action Items */}
              {selectedLog.action_items && (
                <div className="mb-6">
                  <h4 className="text-sm font-semibold text-gray-400 uppercase mb-2">Action Items</h4>
                  <div className="bg-gray-850 p-4 rounded-lg">
                    {typeof selectedLog.action_items === 'object' && selectedLog.action_items.tasks ? (
                      <ul className="space-y-2">
                        {selectedLog.action_items.tasks.map((item: any, idx: number) => (
                          <li key={idx} className="flex items-start gap-2 text-sm text-gray-300">
                            <span className="text-primary-500 mt-1">•</span>
                            <div>
                              <span className="font-medium">{item.task}</span>
                              {item.assignee && (
                                <span className="text-gray-500 text-xs ml-2">({item.assignee})</span>
                              )}
                              {item.priority && (
                                <span className={`ml-2 text-xs px-2 py-0.5 rounded ${
                                  item.priority === 'high' ? 'bg-red-900/30 text-red-400' :
                                  item.priority === 'medium' ? 'bg-yellow-900/30 text-yellow-400' :
                                  'bg-green-900/30 text-green-400'
                                }`}>
                                  {item.priority}
                                </span>
                              )}
                            </div>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <pre className="text-xs text-gray-300 whitespace-pre-wrap">
                        {JSON.stringify(selectedLog.action_items, null, 2)}
                      </pre>
                    )}
                  </div>
                </div>
              )}

              {/* Objections & Buying Signals */}
              <div className="grid grid-cols-2 gap-4 mb-6">
                {selectedLog.objections_raised && selectedLog.objections_raised.length > 0 && (
                  <div>
                    <h4 className="text-sm font-semibold text-gray-400 uppercase mb-2">Objections Raised</h4>
                    <div className="bg-red-900/10 border border-red-500/20 p-3 rounded-lg">
                      <ul className="space-y-1">
                        {selectedLog.objections_raised.map((obj, idx) => (
                          <li key={idx} className="text-sm text-red-300 flex items-start gap-2">
                            <span className="text-red-500 mt-1">⚠</span>
                            {obj}
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                )}
                
                {selectedLog.buying_signals && selectedLog.buying_signals.length > 0 && (
                  <div>
                    <h4 className="text-sm font-semibold text-gray-400 uppercase mb-2">Buying Signals</h4>
                    <div className="bg-green-900/10 border border-green-500/20 p-3 rounded-lg">
                      <ul className="space-y-1">
                        {selectedLog.buying_signals.map((signal, idx) => (
                          <li key={idx} className="text-sm text-green-300 flex items-start gap-2">
                            <span className="text-green-500 mt-1">✓</span>
                            {signal}
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                )}
              </div>

              {/* Full Transcript */}
              {selectedLog.transcript && (
                <div className="mb-6">
                  <h4 className="text-sm font-semibold text-gray-400 uppercase mb-2">Full Transcript</h4>
                  <div className="bg-gray-850 p-4 rounded-lg max-h-96 overflow-y-auto border border-gray-700">
                    <p className="text-sm text-gray-300 leading-relaxed whitespace-pre-wrap">
                      {selectedLog.transcript}
                    </p>
                  </div>
                </div>
              )}

              {/* Recording Player */}
              {selectedLog.recording_url && (
                <div>
                  <h4 className="text-sm font-semibold text-gray-400 uppercase mb-2">Call Recording</h4>
                  <audio 
                    controls 
                    src={selectedLog.recording_url} 
                    className="w-full rounded-lg bg-gray-850 border border-gray-700" 
                  />
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default CallHistory;
