import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { RiCheckLine, RiArrowRightLine, RiArrowLeftLine, RiDatabase2Line } from 'react-icons/ri';
import { testConnection, createDatabase, discoverSchema, saveProfile } from '../../services/adminApi';

const STEPS = ['Connection', 'Discover', 'AI Profile', 'Done'];

const DatabaseOnboarding = ({ setCurrentPage }) => {
  const [step, setStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Step 0 — connection form fields
  const [connForm, setConnForm] = useState({
    display_name: '',
    db_host: '127.0.0.1',
    db_port: '5432',
    db_name: '',
    db_user: 'postgres',
    db_password: '',
    db_sslmode: 'disable',
  });
  const [testOk, setTestOk] = useState(false);
  const [savedDb, setSavedDb] = useState(null);

  // Step 1 — discovered tables
  const [tables, setTables] = useState([]);

  // Step 2 — AI profile
  const [businessRules, setBusinessRules] = useState('');
  const [tableKeywords, setTableKeywords] = useState({});   // { tableName: {description, keywords} }
  const [examples, setExamples] = useState([{ question: '', sql: '' }]);

  const setField = (key) => (e) => setConnForm((f) => ({ ...f, [key]: e.target.value }));

  // ── Step 0 handlers ──────────────────────────────────────────────────────────

  const handleTestConnection = async () => {
    setLoading(true); setError(''); setTestOk(false);
    try {
      await testConnection({ ...connForm, db_port: Number(connForm.db_port) });
      setTestOk(true);
    } catch (e) {
      setError(e.response?.data?.message || 'Connection failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleSaveDatabase = async () => {
    setLoading(true); setError('');
    try {
      const data = await createDatabase({ ...connForm, db_port: Number(connForm.db_port) });
      setSavedDb(data.database);
      setStep(1);
    } catch (e) {
      setError(e.response?.data?.message || 'Failed to save database.');
    } finally {
      setLoading(false);
    }
  };

  // ── Step 1 handler ───────────────────────────────────────────────────────────

  const handleDiscover = async () => {
    setLoading(true); setError('');
    try {
      const data = await discoverSchema(savedDb.id);
      const discovered = (data.tables || []).filter(t => !t.name.startsWith('qb_'));
      setTables(discovered);
      const kw = {};
      discovered.forEach((t) => { kw[t.name] = { description: '', keywords: '' }; });
      setTableKeywords(kw);
      setStep(2);
    } catch (e) {
      setError(e.response?.data?.message || 'Schema discovery failed.');
    } finally {
      setLoading(false);
    }
  };

  // ── Step 2 handler ───────────────────────────────────────────────────────────

  const handleSaveProfile = async () => {
    setLoading(true); setError('');
    const validExamples = examples.filter((ex) => ex.question.trim() && ex.sql.trim());
    const tableKwArray = Object.entries(tableKeywords).map(([name, v]) => ({
      table_name: name,
      description: v.description,
      keywords: v.keywords,
    }));

    try {
      await saveProfile(savedDb.id, {
        business_rules: businessRules,
        custom_examples: validExamples,
        table_keywords: tableKwArray,
        column_annotations: [],
      });
      setStep(3);
    } catch (e) {
      setError(e.response?.data?.message || 'Failed to save profile.');
    } finally {
      setLoading(false);
    }
  };

  // ── Render ───────────────────────────────────────────────────────────────────

  return (
    <div className="max-w-3xl mx-auto px-4 py-10">
      {/* Header */}
      <div className="flex items-center gap-3 mb-8">
        <button onClick={() => setCurrentPage('admin')} className="text-theme-muted hover:text-neon-cyan transition-colors">
          <RiArrowLeftLine className="text-xl" />
        </button>
        <div>
          <h1 className="font-display font-extrabold text-xl text-neon-cyan tracking-wider">ADD DATABASE</h1>
          <p className="font-mono text-[10px] text-theme-muted">Step {step + 1} of {STEPS.length}</p>
        </div>
      </div>

      {/* Step indicator */}
      <div className="flex items-center gap-2 mb-8">
        {STEPS.map((label, i) => (
          <div key={i} className="flex items-center gap-2">
            <div className={`w-7 h-7 rounded-full flex items-center justify-center text-[11px] font-bold border transition-all ${
              i < step ? 'bg-neon-cyan/20 border-neon-cyan text-neon-cyan' :
              i === step ? 'bg-neon-cyan text-black border-neon-cyan' :
              'bg-theme-text/5 border-theme-text/20 text-theme-muted'
            }`}>
              {i < step ? <RiCheckLine /> : i + 1}
            </div>
            {i < STEPS.length - 1 && (
              <div className={`h-px w-8 ${i < step ? 'bg-neon-cyan/50' : 'bg-theme-text/10'}`} />
            )}
          </div>
        ))}
        <span className="ml-2 font-mono text-[11px] text-theme-muted">{STEPS[step]}</span>
      </div>

      {error && (
        <div className="mb-4 glass-panel rounded-lg px-4 py-3 font-mono text-xs text-red-400 border border-red-400/20">
          {error}
        </div>
      )}

      <AnimatePresence mode="wait">
        {/* ── Step 0: Connection ─────────────────────────────────────────────── */}
        {step === 0 && (
          <motion.div key="step0" initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }}
            className="glass-panel rounded-2xl p-6 space-y-4">
            <h2 className="font-display font-bold text-theme-text mb-2">Database Connection</h2>

            {[
              { key: 'display_name', label: 'Display Name', placeholder: 'e.g. NIT Agartala Academic DB' },
              { key: 'db_host',      label: 'Host',         placeholder: '127.0.0.1' },
              { key: 'db_port',      label: 'Port',         placeholder: '5432' },
              { key: 'db_name',      label: 'Database Name',placeholder: 'mydb' },
              { key: 'db_user',      label: 'Username',     placeholder: 'postgres' },
              { key: 'db_password',  label: 'Password',     placeholder: '••••••••', type: 'password' },
            ].map(({ key, label, placeholder, type }) => (
              <div key={key}>
                <label className="block font-mono text-[11px] text-theme-muted uppercase mb-1">{label}</label>
                <input
                  type={type || 'text'}
                  value={connForm[key]}
                  onChange={setField(key)}
                  placeholder={placeholder}
                  className="w-full bg-theme-input border border-theme-input-border rounded-lg p-3 text-sm font-mono text-theme-text focus:outline-none focus:border-neon-cyan transition-colors"
                />
              </div>
            ))}

            <div className="flex gap-3 pt-2">
              <button
                onClick={handleTestConnection}
                disabled={loading}
                className="flex-1 border border-neon-cyan/50 text-neon-cyan hover:bg-neon-cyan/10 font-display font-bold text-xs py-3 rounded-lg transition-all disabled:opacity-50 cursor-pointer"
              >
                {loading ? 'Testing...' : testOk ? '✓ Connection OK' : 'Test Connection'}
              </button>
              <button
                onClick={handleSaveDatabase}
                disabled={loading || !connForm.display_name || !connForm.db_name}
                className="flex-1 bg-gradient-to-r from-neon-cyan to-neon-blue text-black font-display font-bold text-xs py-3 rounded-lg hover:shadow-[0_0_20px_rgba(0,240,255,0.3)] transition-all disabled:opacity-50 cursor-pointer"
              >
                {loading ? 'Saving...' : 'Save & Continue'}
                <RiArrowRightLine className="inline ml-1" />
              </button>
            </div>
          </motion.div>
        )}

        {/* ── Step 1: Discover ───────────────────────────────────────────────── */}
        {step === 1 && (
          <motion.div key="step1" initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }}
            className="glass-panel rounded-2xl p-6 space-y-4 text-center">
            <RiDatabase2Line className="text-4xl text-neon-cyan mx-auto" />
            <h2 className="font-display font-bold text-theme-text">
              Database "{savedDb?.display_name}" saved!
            </h2>
            <p className="font-mono text-[12px] text-theme-muted">
              Now let's scan it to see what tables it has.
            </p>
            <button
              onClick={handleDiscover}
              disabled={loading}
              className="bg-gradient-to-r from-neon-cyan to-neon-blue text-black font-display font-bold text-sm px-8 py-3 rounded-lg hover:shadow-[0_0_20px_rgba(0,240,255,0.3)] transition-all disabled:opacity-50 cursor-pointer"
            >
              {loading ? 'Scanning...' : 'Scan Tables'}
            </button>
          </motion.div>
        )}

        {/* ── Step 2: AI Profile ─────────────────────────────────────────────── */}
        {step === 2 && (
          <motion.div key="step2" initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }}
            className="space-y-5">
            <div className="glass-panel rounded-2xl p-5">
              <h2 className="font-display font-bold text-theme-text mb-1">Teach the AI</h2>
              <p className="font-mono text-[11px] text-theme-muted mb-4">
                Describe each table so the AI knows what questions it can answer. The more detail you add, the better the AI becomes.
              </p>

              <label className="block font-mono text-[11px] text-theme-muted uppercase mb-1">Business Rules</label>
              <textarea
                value={businessRules}
                onChange={(e) => setBusinessRules(e.target.value)}
                rows={3}
                placeholder="e.g. 'branch' means department. Always LIMIT 100. Use ILIKE for name searches."
                className="w-full bg-theme-input border border-theme-input-border rounded-lg p-3 text-sm font-mono text-theme-text focus:outline-none focus:border-neon-cyan transition-colors mb-4"
              />

              <h3 className="font-display font-semibold text-theme-text mb-3 text-sm">Tables ({tables.length})</h3>
              <div className="space-y-3 max-h-64 overflow-y-auto pr-1">
                {tables.map((t) => (
                  <div key={t.name} className="bg-space-deep/40 rounded-lg p-3">
                    <div className="font-mono text-xs text-neon-cyan mb-2">{t.name}</div>
                    <input
                      type="text"
                      placeholder="Description (what does this table store?)"
                      value={tableKeywords[t.name]?.description || ''}
                      onChange={(e) => setTableKeywords((kw) => ({ ...kw, [t.name]: { ...kw[t.name], description: e.target.value } }))}
                      className="w-full bg-theme-input border border-theme-input-border rounded p-2 text-xs font-mono text-theme-text focus:outline-none focus:border-neon-cyan mb-2"
                    />
                    <input
                      type="text"
                      placeholder="Keywords (comma separated: student cgpa roll batch)"
                      value={tableKeywords[t.name]?.keywords || ''}
                      onChange={(e) => setTableKeywords((kw) => ({ ...kw, [t.name]: { ...kw[t.name], keywords: e.target.value } }))}
                      className="w-full bg-theme-input border border-theme-input-border rounded p-2 text-xs font-mono text-theme-text focus:outline-none focus:border-neon-cyan"
                    />
                  </div>
                ))}
              </div>
            </div>

            <div className="glass-panel rounded-2xl p-5">
              <h3 className="font-display font-semibold text-theme-text mb-1 text-sm">Example Questions (optional, max 20)</h3>
              <p className="font-mono text-[10px] text-theme-muted mb-3">
                Give the AI real examples. It will use these as a guide when answering similar questions.
              </p>
              <div className="space-y-3 max-h-52 overflow-y-auto pr-1">
                {examples.map((ex, i) => (
                  <div key={i} className="bg-space-deep/40 rounded-lg p-3 space-y-2">
                    <input
                      type="text"
                      placeholder="Question (e.g. Show all students with CGPA above 8)"
                      value={ex.question}
                      onChange={(e) => setExamples((arr) => arr.map((x, j) => j === i ? { ...x, question: e.target.value } : x))}
                      className="w-full bg-theme-input border border-theme-input-border rounded p-2 text-xs font-mono text-theme-text focus:outline-none focus:border-neon-cyan"
                    />
                    <textarea
                      rows={2}
                      placeholder="SQL answer"
                      value={ex.sql}
                      onChange={(e) => setExamples((arr) => arr.map((x, j) => j === i ? { ...x, sql: e.target.value } : x))}
                      className="w-full bg-theme-input border border-theme-input-border rounded p-2 text-xs font-mono text-theme-text focus:outline-none focus:border-neon-cyan"
                    />
                  </div>
                ))}
              </div>
              {examples.length < 20 && (
                <button
                  onClick={() => setExamples((arr) => [...arr, { question: '', sql: '' }])}
                  className="mt-3 text-neon-cyan hover:underline font-mono text-[11px]"
                >
                  + Add another example
                </button>
              )}
            </div>

            <button
              onClick={handleSaveProfile}
              disabled={loading}
              className="w-full bg-gradient-to-r from-neon-cyan to-neon-blue text-black font-display font-bold text-sm py-3 rounded-lg hover:shadow-[0_0_20px_rgba(0,240,255,0.3)] transition-all disabled:opacity-50 cursor-pointer"
            >
              {loading ? 'Saving...' : 'Save AI Profile'}
              <RiArrowRightLine className="inline ml-1" />
            </button>
          </motion.div>
        )}

        {/* ── Step 3: Done ───────────────────────────────────────────────────── */}
        {step === 3 && (
          <motion.div key="step3" initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }}
            className="glass-panel-cyan rounded-2xl p-8 text-center space-y-4">
            <div className="text-4xl">🎉</div>
            <h2 className="font-display font-extrabold text-xl text-neon-cyan">Database Ready!</h2>
            <p className="font-mono text-[12px] text-theme-muted">
              <strong className="text-theme-text">{savedDb?.display_name}</strong> is now connected and the AI knows about it.
              Users can now ask questions about this database.
            </p>
            <div className="flex gap-3 justify-center pt-2">
              <button
                onClick={() => { setStep(0); setConnForm({ display_name:'',db_host:'127.0.0.1',db_port:'5432',db_name:'',db_user:'postgres',db_password:'',db_sslmode:'disable' }); setTestOk(false); setSavedDb(null); }}
                className="border border-neon-cyan/50 text-neon-cyan hover:bg-neon-cyan/10 font-display font-bold text-xs px-6 py-3 rounded-lg transition-all cursor-pointer"
              >
                Add Another
              </button>
              <button
                onClick={() => setCurrentPage('admin')}
                className="bg-gradient-to-r from-neon-cyan to-neon-blue text-black font-display font-bold text-xs px-6 py-3 rounded-lg hover:shadow-[0_0_20px_rgba(0,240,255,0.3)] transition-all cursor-pointer"
              >
                Back to Admin
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

export default DatabaseOnboarding;
