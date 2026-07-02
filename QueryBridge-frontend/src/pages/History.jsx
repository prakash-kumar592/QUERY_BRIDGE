import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  RiHistoryLine, RiFileCopyLine, RiCheckLine, RiPlayLine,
  RiDatabaseLine, RiThumbUpLine, RiThumbDownLine, RiRefreshLine,
  RiTimeLine, RiTableLine,
} from 'react-icons/ri';
import { fetchUserHistory, rateQuery } from '../services/adminApi';

const formatDate = (isoStr) => {
  const d = new Date(isoStr);
  return d.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
};

const History = ({ onReRun }) => {
  const [items, setItems]       = useState([]);
  const [loading, setLoading]   = useState(true);
  const [error, setError]       = useState(null);
  const [copiedId, setCopiedId] = useState(null);

  const loadHistory = () => {
    setLoading(true);
    setError(null);
    fetchUserHistory(100)
      .then((data) => setItems(data.history || []))
      .catch((err) => setError(err.message || 'Failed to load history.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => { loadHistory(); }, []);

  const handleCopySql = (id, sql) => {
    navigator.clipboard.writeText(sql);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const handleRate = (id, newRating) => {
    rateQuery(id, newRating)
      .then(() => {
        setItems((prev) =>
          prev.map((item) => (item.id === id ? { ...item, rating: newRating } : item))
        );
      })
      .catch(() => {});
  };

  return (
    <div className="max-w-7xl mx-auto px-4 md:px-8 py-10 md:py-16">

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-theme-text/10 pb-6 mb-10">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-neon-cyan/10 border border-neon-cyan/30 flex items-center justify-center text-neon-cyan shadow-[0_0_15px_rgba(0,240,255,0.1)]">
            <RiHistoryLine className="text-xl" />
          </div>
          <div>
            <h2 className="font-display font-black text-3xl text-theme-text tracking-wide">
              AST COMPILATION LOGS
            </h2>
            <p className="text-xs font-mono text-theme-dim mt-1 uppercase tracking-wider">
              Review previously translated database transactions
            </p>
          </div>
        </div>

        <button
          onClick={loadHistory}
          className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-neon-cyan/5 hover:bg-neon-cyan/10 border border-neon-cyan/20 hover:border-neon-cyan/40 text-xs font-mono text-neon-cyan transition-all duration-200 cursor-pointer"
        >
          <RiRefreshLine className={loading ? 'animate-spin' : ''} />
          <span>REFRESH</span>
        </button>
      </div>

      {/* Loading */}
      {loading && (
        <div className="text-center py-20">
          <p className="font-mono text-xs text-theme-muted animate-pulse">Loading history...</p>
        </div>
      )}

      {/* Error */}
      {!loading && error && (
        <div className="text-center py-20">
          <p className="font-mono text-xs text-red-400">{error}</p>
        </div>
      )}

      {/* Empty */}
      {!loading && !error && items.length === 0 && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="text-center py-20 bg-theme-text/2 border border-dashed border-theme-text/10 rounded-2xl max-w-xl mx-auto"
        >
          <RiHistoryLine className="text-5xl text-theme-dim/50 mx-auto mb-4" />
          <h3 className="font-display font-bold text-lg text-theme-text mb-2">No Records Found</h3>
          <p className="text-xs text-theme-muted max-w-sm mx-auto leading-relaxed">
            Your query transaction records are currently empty. Return to the workspace terminal and generate SQL queries to populate this deck.
          </p>
        </motion.div>
      )}

      {/* History Grid */}
      {!loading && !error && items.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <AnimatePresence>
            {items.map((item) => (
              <motion.div
                key={item.id}
                initial={{ opacity: 0, y: 15 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, scale: 0.95 }}
                whileHover={{ y: -6, borderColor: 'rgba(0, 240, 255, 0.25)', boxShadow: '0 10px 25px rgba(0, 240, 255, 0.05)' }}
                className="glass-panel rounded-xl p-5 border border-theme-text/5 shadow-[0_5px_15px_rgba(0,0,0,0.3)] transition-all duration-300 flex flex-col justify-between"
              >
                <div>
                  {/* Card header */}
                  <div className="flex items-center justify-between border-b border-theme-text/5 pb-3 mb-4 font-mono text-[9px] text-theme-dim">
                    <span className="flex items-center gap-1">
                      <RiDatabaseLine className="text-neon-cyan" />
                      {item.database_name}
                    </span>
                    <span className="flex items-center gap-1">
                      <RiTimeLine />
                      {formatDate(item.created_at)}
                    </span>
                  </div>

                  {/* Question */}
                  <div className="mb-4">
                    <span className="font-mono text-[9px] text-theme-dim block mb-1 uppercase tracking-wider">English Query:</span>
                    <p className="text-sm font-semibold text-theme-text leading-snug">"{item.question}"</p>
                  </div>

                  {/* SQL block */}
                  {item.sql ? (
                    <div className="bg-theme-code border border-theme-code-border rounded-lg p-3.5 mb-4 relative group">
                      <span className="font-mono text-[8px] text-theme-dim block mb-1 uppercase tracking-wider">Compiled SQL:</span>
                      <pre className="text-xs font-mono text-neon-cyan/90 overflow-x-auto whitespace-pre leading-relaxed select-all pr-8 scrollbar-none max-h-24">
                        {item.sql}
                      </pre>
                      <button
                        onClick={() => handleCopySql(item.id, item.sql)}
                        className="absolute right-2 top-2 p-1.5 rounded bg-theme-text/5 border border-theme-text/10 hover:border-neon-cyan/50 text-[10px] text-theme-muted hover:text-neon-cyan transition-all duration-200 cursor-pointer"
                        title="Copy SQL"
                      >
                        {copiedId === item.id ? <RiCheckLine className="text-neon-cyan" /> : <RiFileCopyLine />}
                      </button>
                    </div>
                  ) : (
                    <div className="bg-red-500/5 border border-red-500/20 rounded-lg p-3 mb-4">
                      <p className="font-mono text-[9px] text-red-400">{item.error_message || 'Query failed'}</p>
                    </div>
                  )}
                </div>

                {/* Footer */}
                <div className="flex items-center justify-between border-t border-theme-text/5 pt-3.5 mt-2">
                  <div className="font-mono text-[9px] text-theme-dim uppercase flex items-center gap-2">
                    <span className="flex items-center gap-0.5">
                      <RiTableLine className="text-neon-purple" />
                      {item.row_count ?? '—'} rows
                    </span>
                    {item.latency_ms != null && (
                      <span className="text-theme-dim">| {item.latency_ms}ms</span>
                    )}
                    {item.was_edited && (
                      <span className="text-neon-purple/70 text-[8px]">edited</span>
                    )}
                  </div>

                  <div className="flex items-center gap-2">
                    {/* Rating — 1=helpful, -1=not helpful, 0=clear */}
                    <button
                      onClick={() => handleRate(item.id, item.rating === 1 ? 0 : 1)}
                      title="Helpful"
                      className={`p-1.5 rounded border text-[11px] transition-all duration-200 cursor-pointer ${
                        item.rating === 1
                          ? 'border-neon-cyan/60 bg-neon-cyan/10 text-neon-cyan'
                          : 'border-theme-text/10 bg-theme-text/5 text-theme-muted hover:border-neon-cyan/30 hover:text-neon-cyan'
                      }`}
                    >
                      <RiThumbUpLine />
                    </button>
                    <button
                      onClick={() => handleRate(item.id, item.rating === -1 ? 0 : -1)}
                      title="Not helpful"
                      className={`p-1.5 rounded border text-[11px] transition-all duration-200 cursor-pointer ${
                        item.rating === -1
                          ? 'border-red-400/60 bg-red-500/10 text-red-400'
                          : 'border-theme-text/10 bg-theme-text/5 text-theme-muted hover:border-red-400/30 hover:text-red-400'
                      }`}
                    >
                      <RiThumbDownLine />
                    </button>

                    {/* Rerun */}
                    <button
                      onClick={() => onReRun(item.question, item.database_id)}
                      className="flex items-center gap-1 px-3 py-1.5 rounded bg-gradient-to-r from-neon-cyan to-neon-blue text-black font-display font-bold text-[10px] hover:shadow-[0_0_15px_rgba(0,240,255,0.4)] transition-all duration-200 cursor-pointer"
                    >
                      <RiPlayLine className="text-xs" />
                      <span>RERUN</span>
                    </button>
                  </div>
                </div>
              </motion.div>
            ))}
          </AnimatePresence>
        </div>
      )}
    </div>
  );
};

export default History;
