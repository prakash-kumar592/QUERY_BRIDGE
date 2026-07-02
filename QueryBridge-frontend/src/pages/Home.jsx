import { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import InputBox from '../components/InputBox';
import QueryCard from '../components/QueryCard';
import ResultTable from '../components/ResultTable';
import Loader from '../components/Loader';
import { fetchUserDatabases, generateSql, executeSql } from '../services/adminApi';
import { RiDatabaseLine, RiCpuLine, RiNodeTree, RiBrainLine, RiFlashlightLine, RiSearchEyeLine, RiAlertLine, RiCheckLine } from 'react-icons/ri';

const DbToast = ({ db }) => (
  <AnimatePresence>
    {db && (
      <motion.div
        key={db.id}
        initial={{ opacity: 0, y: -16 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -16 }}
        transition={{ duration: 0.3 }}
        className="fixed top-20 left-1/2 -translate-x-1/2 z-50 flex items-center gap-2 px-4 py-2 rounded-full bg-space-deep border border-neon-cyan/40 shadow-[0_0_20px_rgba(0,240,255,0.2)] font-mono text-[11px] text-neon-cyan"
      >
        <RiDatabaseLine className="text-sm" />
        Now querying: <span className="font-bold">{db.display_name}</span>
      </motion.div>
    )}
  </AnimatePresence>
);

const FEATURE_PILLS = [
  { icon: RiBrainLine,     label: 'NLP → SQL',        color: 'neon-cyan'   },
  { icon: RiFlashlightLine, label: 'Instant Results',  color: 'neon-purple' },
  { icon: RiSearchEyeLine,  label: 'Schema-Aware',     color: 'neon-cyan'   },
];

const Home = ({ prompt, setPrompt, queryResult, setQueryResult, isPending, setIsPending }) => {
  const resultsRef      = useRef(null);
  const resultsTableRef = useRef(null);
  const [showTable, setShowTable]       = useState(false);
  const [databases, setDatabases]       = useState([]);
  const [selectedDbId, setSelectedDbId] = useState(null);
  const [dbsLoading, setDbsLoading]     = useState(true);
  const [toastDb, setToastDb]           = useState(null);
  const toastTimer                      = useRef(null);

  const showToast = (db) => {
    clearTimeout(toastTimer.current);
    setToastDb(db);
    toastTimer.current = setTimeout(() => setToastDb(null), 2500);
  };

  const handleSelectDb = (db) => {
    setSelectedDbId(db.id);
    localStorage.setItem('QUERYBRIDGE_SELECTED_DB', db.id);
    showToast(db);
  };

  // Load available databases once on mount
  useEffect(() => {
    fetchUserDatabases()
      .then((data) => {
        const dbs = data.databases || [];
        setDatabases(dbs);
        if (dbs.length > 0) {
          const saved = parseInt(localStorage.getItem('QUERYBRIDGE_SELECTED_DB'));
          const match = saved && dbs.find((d) => d.id === saved);
          setSelectedDbId(match ? saved : dbs[0].id);
        }
      })
      .catch(() => {})
      .finally(() => setDbsLoading(false));
  }, []);

  const handleSubmit = async (overridePrompt) => {
    const activePrompt = typeof overridePrompt === 'string' ? overridePrompt : prompt;
    if (!activePrompt.trim()) return;
    if (!selectedDbId) {
      setQueryResult({ success: false, query: activePrompt, error: 'Please select a database first.' });
      return;
    }

    setIsPending(true);
    setQueryResult(null);
    setShowTable(false);

    try {
      // Step 1 – ask the AI to write the SQL (slow: calls Ollama)
      const genData = await generateSql(selectedDbId, activePrompt);

      // Step 2 – run the SQL against the real database
      const execData = await executeSql(selectedDbId, activePrompt, genData.sql, false);

      const selectedDb = databases.find((d) => d.id === selectedDbId);

      setQueryResult({
        success:    true,
        query:      activePrompt,
        sql:        genData.sql,
        columns:    execData.columns,
        rows:       execData.rows,
        latency:    execData.latency,
        tokensUsed: genData.tokens_used,
        database:   selectedDb?.display_name || 'Database',
        mode:       'live',
        history_id: execData.history_id,
      });
    } catch (err) {
      setQueryResult({
        success: false,
        query:   activePrompt,
        error:   err.response?.data?.message || err.message || 'Query failed.',
      });
    } finally {
      setIsPending(false);
    }
  };

  const handleTypingComplete = () => {
    setTimeout(() => setShowTable(true), 1500);
  };

  const selectedDb = databases.find((d) => d.id === selectedDbId);

  return (
    <div className="max-w-7xl mx-auto px-4 md:px-8 py-10 md:py-16">
      <DbToast db={toastDb} />

      {/* Title */}
      <div className="text-center mb-10 lg:pl-24">
        <motion.div initial={{ scale: 0.8, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} transition={{ duration: 0.8, type: 'spring' }} className="inline-block">
          <h1 className="font-display font-extrabold text-6xl md:text-8xl tracking-tight brand-title-main mb-3">QueryBridge</h1>
        </motion.div>
        <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.3, duration: 0.8 }}
          className="font-display text-sm md:text-base text-theme-muted tracking-widest uppercase font-light mb-6">
          Bridge Between Human Language and Databases
        </motion.p>
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.5, duration: 0.6 }}
          className="flex flex-wrap justify-center gap-2">
          {FEATURE_PILLS.map((pill, i) => {
            const Icon = pill.icon;
            const isCyan = pill.color === 'neon-cyan';
            return (
              <motion.div key={pill.label} initial={{ opacity: 0, scale: 0.85 }} animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: 0.55 + i * 0.07, duration: 0.4 }}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full text-[11px] font-mono font-semibold border ${
                  isCyan ? 'bg-neon-cyan/5 border-neon-cyan/20 text-neon-cyan' : 'bg-neon-purple/5 border-neon-purple/20 text-neon-purple'
                }`}>
                <Icon className="text-xs" /><span>{pill.label}</span>
              </motion.div>
            );
          })}
        </motion.div>
      </div>

      {/* Grid: Sidebar + Input */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-8 items-start mb-16">

        {/* Database Selector Sidebar */}
        <motion.div initial={{ x: -30, opacity: 0 }} animate={{ x: 0, opacity: 1 }} transition={{ delay: 0.4, duration: 0.8 }}
          className="lg:col-span-1 glass-panel rounded-2xl p-5 border border-theme-text/5 shadow-[0_10px_20px_rgba(0,0,0,0.4)] animate-float-delayed">

          <div className="flex items-center gap-2 border-b border-theme-text/10 pb-3 mb-4">
            <RiDatabaseLine className="text-neon-purple text-lg" />
            <h3 className="font-display font-bold text-xs text-theme-text tracking-wider uppercase">Target Database</h3>
          </div>

          {dbsLoading ? (
            <p className="font-mono text-[11px] text-theme-muted">Loading...</p>
          ) : databases.length === 0 ? (
            <div className="space-y-1.5">
              <p className="font-mono text-[11px] text-yellow-400 font-semibold">No databases assigned.</p>
              <p className="font-mono text-[10px] text-theme-muted leading-relaxed">
                The admin has not granted you access to any database yet. Please contact your admin.
              </p>
            </div>
          ) : (
            <div className="space-y-2">
              {databases.map((db) => (
                <button key={db.id} onClick={() => handleSelectDb(db)}
                  className={`w-full text-left rounded-lg p-3 border transition-all duration-200 cursor-pointer ${
                    db.id === selectedDbId
                      ? 'border-neon-cyan/50 bg-neon-cyan/5 text-neon-cyan'
                      : 'border-theme-text/5 bg-theme-code/15 text-theme-muted hover:border-neon-purple/30 hover:text-theme-text'
                  }`}>
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs font-semibold truncate">{db.display_name}</span>
                    {db.id === selectedDbId && <RiCheckLine className="text-neon-cyan flex-shrink-0" />}
                  </div>
                  <span className="font-mono text-[9px] text-theme-dim block mt-0.5 truncate">{db.db_name}</span>
                </button>
              ))}
            </div>
          )}

          {selectedDb && (
            <div className="mt-4 pt-3 border-t border-theme-text/5 space-y-1">
              <div className="font-mono text-[9px] text-theme-dim flex items-center gap-1">
                <RiCpuLine className="text-neon-cyan" /> DB: {selectedDb.db_host}
              </div>
              <div className="font-mono text-[9px] text-theme-dim flex items-center gap-1">
                <RiNodeTree className="text-neon-purple" /> {selectedDb.db_name}
              </div>
            </div>
          )}
        </motion.div>

        {/* Input + Results */}
        <div className="lg:col-span-3">
          <InputBox value={prompt} onChange={setPrompt} onSubmit={handleSubmit} isPending={isPending} selectedDb={selectedDb} />

          <div ref={resultsRef} className="scroll-mt-10" />

          <AnimatePresence mode="wait">
            {isPending && (
              <motion.div key="loader" initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -15 }} transition={{ duration: 0.3 }}>
                <Loader />
              </motion.div>
            )}

            {!isPending && !queryResult && (
              <motion.div key="empty" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}
                transition={{ delay: 0.4, duration: 0.6 }}
                className="mt-12 flex flex-col items-center gap-4 text-center select-none pointer-events-none">
                <div className="relative w-20 h-20 flex items-center justify-center">
                  <motion.div animate={{ scale: [1, 1.15, 1], opacity: [0.15, 0.3, 0.15] }}
                    transition={{ repeat: Infinity, duration: 3, ease: 'easeInOut' }}
                    className="absolute inset-0 rounded-full border border-neon-cyan/30" />
                  <motion.div animate={{ scale: [1, 1.25, 1], opacity: [0.1, 0.2, 0.1] }}
                    transition={{ repeat: Infinity, duration: 3, ease: 'easeInOut', delay: 0.4 }}
                    className="absolute inset-0 rounded-full border border-neon-purple/20 m-[-8px]" />
                  <RiDatabaseLine className="text-3xl text-neon-cyan/40" />
                </div>
                <p className="font-display font-semibold text-sm text-theme-muted tracking-wide">Ask anything about your database</p>
                <p className="font-mono text-[10px] text-theme-dim max-w-xs leading-relaxed">
                  {selectedDb
                    ? `Type a question in plain English above. QueryBridge will translate it to SQL and run it against "${selectedDb.display_name}".`
                    : 'Select a database from the left panel first, then ask a question.'}
                </p>
              </motion.div>
            )}

            {queryResult && queryResult.success && (
              <motion.div key="results" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -20 }} transition={{ duration: 0.4 }}>
                <QueryCard queryResult={queryResult} onTypingComplete={handleTypingComplete} />
                <div ref={resultsTableRef} className="scroll-mt-10" />
                {showTable && <ResultTable queryResult={queryResult} />}
              </motion.div>
            )}

            {queryResult && !queryResult.success && (
              <motion.div key="error" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -20 }} transition={{ duration: 0.4 }}
                className="w-full max-w-3xl mx-auto mt-8 glass-panel border border-red-500/30 rounded-2xl p-6 shadow-[0_0_30px_rgba(239,68,68,0.08)]">
                <div className="flex items-center gap-3 border-b border-theme-text/10 pb-4 mb-4">
                  <RiAlertLine className="text-2xl text-red-400 animate-pulse" />
                  <div>
                    <h4 className="font-display font-bold text-sm text-theme-text tracking-wide uppercase">Query Failed</h4>
                    <p className="text-[10px] font-mono text-theme-dim mt-0.5">RESOLVER ERROR</p>
                  </div>
                </div>
                <div className="mb-4 bg-theme-code/15 border border-theme-text/5 rounded-lg p-3">
                  <span className="font-mono text-[9px] text-theme-dim block mb-1 uppercase">Your Question:</span>
                  <p className="text-sm font-medium text-theme-text italic">"{queryResult.query}"</p>
                </div>
                <div className="bg-red-500/5 border border-red-500/20 rounded-xl p-4">
                  <p className="font-mono text-[10px] text-red-400 font-bold uppercase mb-2">Error:</p>
                  <p className="font-sans text-sm text-theme-muted">{queryResult.error}</p>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>
    </div>
  );
};

export default Home;
