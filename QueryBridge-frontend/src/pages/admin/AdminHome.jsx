import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  RiDatabase2Line, RiUserLine, RiAddLine, RiRefreshLine,
  RiHistoryLine, RiEditLine, RiDeleteBin5Line, RiAlertLine,
} from 'react-icons/ri';
import { listDatabases, deleteDatabase } from '../../services/adminApi';

const AdminHome = ({ setCurrentPage, onEditProfile }) => {
  const [databases, setDatabases]         = useState([]);
  const [loading, setLoading]             = useState(true);
  const [error, setError]                 = useState('');
  const [confirmDelete, setConfirmDelete] = useState(null);
  const [deleting, setDeleting]           = useState(null);

  const load = () => {
    setLoading(true);
    listDatabases()
      .then((data) => setDatabases(data.databases || []))
      .catch((e) => setError(e.response?.data?.message || 'Failed to load databases'))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, []);

  const handleDelete = async (db) => {
    setDeleting(db.id);
    try {
      await deleteDatabase(db.id);
      setConfirmDelete(null);
      load();
    } catch (e) {
      setError(e.response?.data?.message || 'Failed to delete database.');
    } finally {
      setDeleting(null);
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 py-10 space-y-8">
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="font-display font-extrabold text-2xl text-neon-cyan tracking-wider mb-1">
          ADMIN CONTROL PANEL
        </h1>
        <p className="font-mono text-[11px] text-theme-muted tracking-widest">
          Manage databases, users, and AI profiles from here.
        </p>
      </motion.div>

      {/* Quick Action Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <motion.button whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }}
          onClick={() => setCurrentPage('admin-onboarding')}
          className="glass-panel-cyan rounded-xl p-6 text-left cursor-pointer">
          <RiAddLine className="text-2xl text-neon-cyan mb-3" />
          <div className="font-display font-bold text-theme-text mb-1">Add New Database</div>
          <div className="font-mono text-[11px] text-theme-muted">
            Connect a database and teach the AI about it.
          </div>
        </motion.button>

        <motion.button whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }}
          onClick={() => setCurrentPage('admin-users')}
          className="glass-panel-purple rounded-xl p-6 text-left cursor-pointer">
          <RiUserLine className="text-2xl text-neon-purple mb-3" />
          <div className="font-display font-bold text-theme-text mb-1">Manage Users</div>
          <div className="font-mono text-[11px] text-theme-muted">
            View accounts, create users, assign roles.
          </div>
        </motion.button>

        <motion.button whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }}
          onClick={() => setCurrentPage('admin-history')}
          className="glass-panel rounded-xl p-6 text-left cursor-pointer border border-theme-text/5">
          <RiHistoryLine className="text-2xl text-neon-cyan mb-3" />
          <div className="font-display font-bold text-theme-text mb-1">All Query History</div>
          <div className="font-mono text-[11px] text-theme-muted">
            See every query run by every user across all databases.
          </div>
        </motion.button>
      </div>

      {/* Connected Databases */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-display font-bold text-theme-text tracking-wide flex items-center gap-2">
            <RiDatabase2Line className="text-neon-cyan" />
            Connected Databases
          </h2>
          <button onClick={load} className="text-theme-muted hover:text-neon-cyan transition-colors cursor-pointer">
            <RiRefreshLine className={loading ? 'animate-spin' : ''} />
          </button>
        </div>

        {error && <div className="font-mono text-xs text-red-400 mb-4">{error}</div>}

        {!loading && databases.length === 0 && (
          <div className="glass-panel rounded-xl p-6 text-center">
            <p className="font-mono text-[12px] text-theme-muted">
              No databases connected yet.{' '}
              <button onClick={() => setCurrentPage('admin-onboarding')} className="text-neon-cyan hover:underline cursor-pointer">
                Add one now →
              </button>
            </p>
          </div>
        )}

        <div className="space-y-3">
          {databases.map((db) => (
            <motion.div key={db.id} initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }}
              className="glass-panel rounded-xl p-4 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <RiDatabase2Line className="text-neon-cyan text-xl" />
                <div>
                  <div className="font-display font-semibold text-theme-text">{db.display_name}</div>
                  <div className="font-mono text-[10px] text-theme-muted">
                    {db.db_host}:{db.db_port} / {db.db_name}
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-3">
                <span className={`font-mono text-[10px] px-2 py-1 rounded-full border ${
                  db.is_active
                    ? 'text-green-400 border-green-400/30 bg-green-400/5'
                    : 'text-red-400 border-red-400/30 bg-red-400/5'
                }`}>
                  {db.is_active ? 'ACTIVE' : 'INACTIVE'}
                </span>
                <button onClick={() => onEditProfile(db)}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-neon-purple/30 text-neon-purple font-mono text-[10px] hover:bg-neon-purple/10 transition-all cursor-pointer">
                  <RiEditLine className="text-xs" />Edit Profile
                </button>

                {confirmDelete === db.id ? (
                  <div className="flex items-center gap-1.5">
                    <span className="font-mono text-[9px] text-red-400 flex items-center gap-1">
                      <RiAlertLine /> Delete permanently?
                    </span>
                    <button
                      onClick={() => handleDelete(db)}
                      disabled={deleting === db.id}
                      className="px-2 py-1 rounded-lg border border-red-500/50 bg-red-500/15 text-red-400 font-mono text-[10px] hover:bg-red-500/25 transition-all cursor-pointer disabled:opacity-50"
                    >
                      {deleting === db.id ? 'Deleting...' : 'Yes, delete'}
                    </button>
                    <button onClick={() => setConfirmDelete(null)}
                      className="px-2 py-1 rounded-lg border border-theme-text/10 text-theme-muted font-mono text-[10px] hover:text-theme-text transition-all cursor-pointer">
                      Cancel
                    </button>
                  </div>
                ) : (
                  <button onClick={() => setConfirmDelete(db.id)}
                    className="p-1.5 rounded-lg border border-red-500/20 text-red-500/60 hover:border-red-500/50 hover:text-red-400 hover:bg-red-500/10 transition-all cursor-pointer"
                    title="Permanently delete this database">
                    <RiDeleteBin5Line className="text-sm" />
                  </button>
                )}
              </div>
            </motion.div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default AdminHome;
