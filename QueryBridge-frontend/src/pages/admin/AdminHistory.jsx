import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  RiArrowLeftLine, RiRefreshLine, RiHistoryLine,
  RiDatabaseLine, RiUserLine, RiThumbUpLine, RiThumbDownLine,
  RiFileCopyLine, RiCheckLine, RiTimeLine,
} from 'react-icons/ri';
import { fetchAdminHistory } from '../../services/adminApi';

const fmt = (iso) => new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });

const AdminHistory = ({ setCurrentPage }) => {
  const [items, setItems]       = useState([]);
  const [loading, setLoading]   = useState(true);
  const [error, setError]       = useState(null);
  const [copiedId, setCopiedId] = useState(null);
  const [filter, setFilter]     = useState('');

  const load = () => {
    setLoading(true);
    setError(null);
    fetchAdminHistory(200)
      .then((data) => setItems(data.history || []))
      .catch((e) => setError(e.message || 'Failed to load history.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, []);

  const handleCopy = (id, sql) => {
    navigator.clipboard.writeText(sql);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const filtered = filter.trim()
    ? items.filter((i) =>
        i.question?.toLowerCase().includes(filter.toLowerCase()) ||
        i.user_name?.toLowerCase().includes(filter.toLowerCase()) ||
        i.user_email?.toLowerCase().includes(filter.toLowerCase()) ||
        i.database_name?.toLowerCase().includes(filter.toLowerCase())
      )
    : items;

  return (
    <div className="max-w-6xl mx-auto px-4 py-10">

      {/* Header */}
      <div className="flex items-center gap-4 mb-8">
        <button onClick={() => setCurrentPage('admin')}
          className="p-2 rounded-lg border border-theme-text/10 text-theme-muted hover:text-neon-cyan hover:border-neon-cyan/30 transition-all cursor-pointer">
          <RiArrowLeftLine />
        </button>
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-neon-cyan/10 border border-neon-cyan/30 flex items-center justify-center text-neon-cyan">
            <RiHistoryLine className="text-xl" />
          </div>
          <div>
            <h1 className="font-display font-extrabold text-xl text-neon-cyan tracking-wider">ALL QUERY HISTORY</h1>
            <p className="font-mono text-[11px] text-theme-muted">Every query run by every user</p>
          </div>
        </div>
        <div className="ml-auto flex items-center gap-3">
          <input
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder="Filter by user, database, question..."
            className="bg-theme-code border border-theme-code-border rounded-lg px-3 py-2 font-mono text-xs text-theme-text focus:outline-none focus:border-neon-cyan/50 w-64 placeholder:text-theme-dim/40"
          />
          <button onClick={load}
            className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-neon-cyan/5 border border-neon-cyan/20 text-neon-cyan font-mono text-xs hover:bg-neon-cyan/10 transition-all cursor-pointer">
            <RiRefreshLine className={loading ? 'animate-spin' : ''} />
            Refresh
          </button>
        </div>
      </div>

      {/* Stats bar */}
      {!loading && !error && (
        <div className="flex items-center gap-6 mb-6 font-mono text-[11px] text-theme-muted">
          <span>Total: <strong className="text-theme-text">{items.length}</strong></span>
          <span>Shown: <strong className="text-theme-text">{filtered.length}</strong></span>
          <span>Thumbs up: <strong className="text-neon-cyan">{items.filter(i => i.rating === 1).length}</strong></span>
          <span>Failed: <strong className="text-red-400">{items.filter(i => i.error_message).length}</strong></span>
        </div>
      )}

      {loading && <p className="font-mono text-xs text-theme-muted text-center py-20 animate-pulse">Loading history...</p>}
      {error   && <p className="font-mono text-xs text-red-400 text-center py-10">{error}</p>}

      {!loading && !error && filtered.length === 0 && (
        <div className="text-center py-20 border border-dashed border-theme-text/10 rounded-2xl">
          <RiHistoryLine className="text-5xl text-theme-dim/30 mx-auto mb-4" />
          <p className="font-mono text-xs text-theme-muted">No queries found.</p>
        </div>
      )}

      {!loading && !error && filtered.length > 0 && (
        <div className="space-y-4">
          {filtered.map((item, idx) => (
            <motion.div key={item.id}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: idx * 0.02 }}
              className="glass-panel rounded-xl p-5 border border-theme-text/5">

              {/* Card header */}
              <div className="flex flex-wrap items-center gap-4 border-b border-theme-text/5 pb-3 mb-3 font-mono text-[10px] text-theme-dim">
                <span className="flex items-center gap-1">
                  <RiUserLine className="text-neon-purple" />
                  <span className="text-theme-text font-semibold">{item.user_name}</span>
                  <span className="text-theme-dim">({item.user_email})</span>
                </span>
                <span className="flex items-center gap-1">
                  <RiDatabaseLine className="text-neon-cyan" />
                  {item.database_name}
                </span>
                <span className="flex items-center gap-1 ml-auto">
                  <RiTimeLine />
                  {fmt(item.created_at)}
                </span>
                {item.rating === 1  && <span className="flex items-center gap-1 text-neon-cyan"><RiThumbUpLine /> Helpful</span>}
                {item.rating === -1 && <span className="flex items-center gap-1 text-red-400"><RiThumbDownLine /> Not helpful</span>}
                {item.was_edited    && <span className="text-neon-purple/70">SQL edited by user</span>}
              </div>

              {/* Question */}
              <p className="text-sm font-semibold text-theme-text mb-3">"{item.question}"</p>

              {/* SQL or error */}
              {item.sql ? (
                <div className="bg-theme-code border border-theme-code-border rounded-lg p-3 relative">
                  <pre className="font-mono text-[10px] text-neon-cyan/85 overflow-x-auto whitespace-pre-wrap break-all pr-8 max-h-28">{item.sql}</pre>
                  <button onClick={() => handleCopy(item.id, item.sql)}
                    className="absolute right-2 top-2 p-1.5 rounded border border-theme-text/10 text-theme-muted hover:border-neon-cyan/50 hover:text-neon-cyan transition-all cursor-pointer">
                    {copiedId === item.id ? <RiCheckLine className="text-neon-cyan text-xs" /> : <RiFileCopyLine className="text-xs" />}
                  </button>
                </div>
              ) : (
                <div className="bg-red-500/5 border border-red-500/20 rounded-lg p-3">
                  <p className="font-mono text-[10px] text-red-400">{item.error_message}</p>
                </div>
              )}

              {/* Footer stats */}
              <div className="mt-3 font-mono text-[9px] text-theme-dim flex gap-4">
                {item.row_count != null && <span>{item.row_count} rows</span>}
                {item.latency_ms  != null && <span>{item.latency_ms}ms</span>}
              </div>
            </motion.div>
          ))}
        </div>
      )}
    </div>
  );
};

export default AdminHistory;
