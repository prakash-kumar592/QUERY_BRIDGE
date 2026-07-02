import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  RiArrowLeftLine, RiSaveLine, RiAddLine, RiDeleteBinLine,
  RiTableLine, RiFileTextLine, RiStarLine, RiThumbUpLine,
  RiCheckLine, RiRefreshLine, RiArrowDownSLine,
} from 'react-icons/ri';
import { getProfile, saveProfile, fetchCandidates, promoteExample, discoverSchema } from '../../services/adminApi';

const TABS = [
  { id: 'rules',     label: 'Business Rules', icon: RiFileTextLine  },
  { id: 'tables',    label: 'Tables & Columns', icon: RiTableLine   },
  { id: 'examples',  label: 'Examples',        icon: RiStarLine     },
];

const ProfileEditor = ({ db, setCurrentPage }) => {
  const [activeTab, setActiveTab]   = useState('rules');
  const [loading, setLoading]       = useState(true);
  const [saving, setSaving]           = useState(false);
  const [discovering, setDiscovering] = useState(false);
  const [expandedTables, setExpandedTables] = useState(new Set());
  const [msg, setMsg]               = useState(null); // { type: 'ok'|'err', text }

  // Profile state
  const [rules, setRules]           = useState('');
  const [tableKw, setTableKw]       = useState([]);   // [{table_name, description, keywords}]
  const [colAnns, setColAnns]       = useState([]);   // [{table_name, column_name, annotation}]
  const [examples, setExamples]     = useState([]);   // [{question, sql, ...}]

  // Candidates (upvoted history entries)
  const [candidates, setCandidates] = useState([]);
  const [candLoading, setCandLoading] = useState(false);
  const [promoted, setPromoted]     = useState(new Set()); // set of candidate ids already promoted

  // New example form
  const [newQ, setNewQ]             = useState('');
  const [newSql, setNewSql]         = useState('');

  useEffect(() => {
    if (!db) return;
    setLoading(true);
    getProfile(db.id)
      .then((data) => {
        setRules(data.business_rules || '');
        setTableKw(data.table_keywords || []);
        setColAnns(data.column_annotations || []);
        setExamples(data.custom_examples || []);
      })
      .catch(() => setMsg({ type: 'err', text: 'Failed to load profile.' }))
      .finally(() => setLoading(false));
  }, [db]);

  useEffect(() => {
    if (activeTab !== 'examples' || !db) return;
    setCandLoading(true);
    fetchCandidates(db.id)
      .then((data) => setCandidates(data.candidates || []))
      .catch(() => {})
      .finally(() => setCandLoading(false));
  }, [activeTab, db]);

  const handleRediscover = async () => {
    setDiscovering(true);
    try {
      const data = await discoverSchema(db.id);
      const newTables = data.tables || [];
      const liveTableNames = new Set(newTables.map((t) => t.name || t.table_name).filter(Boolean));

      setTableKw((prev) => {
        // Keep existing configs only for tables still in the DB
        const kept = prev.filter((t) => liveTableNames.has(t.table_name));
        const keptNames = new Set(kept.map((t) => t.table_name));
        // Add brand-new tables with empty config
        newTables.forEach((t) => {
          const tName = t.name || t.table_name;
          if (tName && !keptNames.has(tName)) {
            kept.push({ table_name: tName, description: '', keywords: '' });
          }
        });
        return kept;
      });
      setColAnns((prev) => {
        // Keep existing annotations only for tables still in the DB
        const kept = prev.filter((c) => liveTableNames.has(c.table_name));
        const keptKeys = new Set(kept.map((c) => `${c.table_name}.${c.column_name}`));
        // Add new columns
        newTables.forEach((t) => {
          const tName = t.name || t.table_name;
          if (!tName) return;
          (t.columns || []).forEach((col) => {
            const colName = col.replace(/\s*\(.*?\)$/, '').trim();
            const key = `${tName}.${colName}`;
            if (!keptKeys.has(key)) {
              kept.push({ table_name: tName, column_name: colName, annotation: '' });
            }
          });
        });
        return kept;
      });
      flash('ok', 'Schema re-discovered. New tables added — fill in descriptions then Save.');
    } catch (e) {
      flash('err', e.response?.data?.message || 'Discovery failed.');
    } finally {
      setDiscovering(false);
    }
  };

  const flash = (type, text) => {
    setMsg({ type, text });
    setTimeout(() => setMsg(null), 3500);
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await saveProfile(db.id, {
        business_rules:     rules,
        custom_examples:    examples,
        table_keywords:     tableKw,
        column_annotations: colAnns,
      });
      flash('ok', 'Profile saved successfully.');
    } catch (e) {
      flash('err', e.response?.data?.message || 'Save failed.');
    } finally {
      setSaving(false);
    }
  };

  // ── Table keyword helpers ──────────────────────────────────────────────────
  const updateTk = (table_name, field, value) =>
    setTableKw((prev) => prev.map((t) => t.table_name === table_name ? { ...t, [field]: value } : t));

  const updateCol = (table_name, column_name, value) =>
    setColAnns((prev) => prev.map((c) =>
      c.table_name === table_name && c.column_name === column_name
        ? { ...c, annotation: value } : c
    ));

  // ── Example helpers ────────────────────────────────────────────────────────
  const addExample = () => {
    if (!newQ.trim() || !newSql.trim()) return;
    if (examples.length >= 20) { flash('err', 'Cap reached (20 examples max).'); return; }
    setExamples((prev) => [...prev, { question: newQ.trim(), sql: newSql.trim() }]);
    setNewQ(''); setNewSql('');
  };

  const deleteExample = (idx) =>
    setExamples((prev) => prev.filter((_, i) => i !== idx));

  const handlePromote = async (cand) => {
    try {
      await promoteExample(db.id, cand.question, cand.sql);
      setPromoted((prev) => new Set(prev).add(cand.id));
      setExamples((prev) => [...prev, { question: cand.question, sql: cand.sql }]);
      flash('ok', 'Promoted to curated examples.');
    } catch (e) {
      flash('err', e.response?.data?.message || 'Promotion failed.');
    }
  };

  // ── Merged table view for Tab 2 ────────────────────────────────────────────
  const tableView = tableKw.map((tk) => ({
    ...tk,
    columns: colAnns.filter((c) => c.table_name === tk.table_name),
  }));

  if (!db) return null;

  return (
    <div className="max-w-5xl mx-auto px-4 py-10">

      {/* Header */}
      <div className="flex items-center gap-4 mb-8">
        <button onClick={() => setCurrentPage('admin')}
          className="p-2 rounded-lg border border-theme-text/10 text-theme-muted hover:text-neon-cyan hover:border-neon-cyan/30 transition-all cursor-pointer">
          <RiArrowLeftLine />
        </button>
        <div>
          <h1 className="font-display font-extrabold text-xl text-neon-cyan tracking-wider">
            PROFILE EDITOR
          </h1>
          <p className="font-mono text-[11px] text-theme-muted">{db.display_name} — {db.db_name}</p>
        </div>
        <div className="ml-auto flex items-center gap-3">
          {msg && (
            <span className={`font-mono text-[11px] px-3 py-1.5 rounded-lg border ${
              msg.type === 'ok'
                ? 'text-green-400 border-green-400/30 bg-green-400/5'
                : 'text-red-400 border-red-400/30 bg-red-400/5'
            }`}>{msg.text}</span>
          )}
          <button onClick={handleRediscover} disabled={discovering}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-neon-purple/10 border border-neon-purple/30 text-neon-purple font-mono text-xs hover:bg-neon-purple/20 transition-all cursor-pointer disabled:opacity-50">
            <RiRefreshLine className={discovering ? 'animate-spin' : ''} />
            {discovering ? 'Discovering...' : 'Re-discover Schema'}
          </button>
          <button onClick={handleSave} disabled={saving}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-neon-cyan/10 border border-neon-cyan/30 text-neon-cyan font-mono text-xs hover:bg-neon-cyan/20 transition-all cursor-pointer disabled:opacity-50">
            {saving ? <RiRefreshLine className="animate-spin" /> : <RiSaveLine />}
            {saving ? 'Saving...' : 'Save Profile'}
          </button>
        </div>
      </div>

      {loading ? (
        <p className="font-mono text-xs text-theme-muted text-center py-20">Loading profile...</p>
      ) : (
        <>
          {/* Tabs */}
          <div className="flex gap-1 mb-6 border-b border-theme-text/10 pb-0">
            {TABS.map((tab) => {
              const Icon = tab.icon;
              return (
                <button key={tab.id} onClick={() => setActiveTab(tab.id)}
                  className={`flex items-center gap-2 px-5 py-2.5 font-mono text-xs font-semibold border-b-2 transition-all cursor-pointer ${
                    activeTab === tab.id
                      ? 'border-neon-cyan text-neon-cyan'
                      : 'border-transparent text-theme-muted hover:text-theme-text'
                  }`}>
                  <Icon />{tab.label}
                </button>
              );
            })}
          </div>

          {/* ── TAB 1: Business Rules ─────────────────────────────────────── */}
          {activeTab === 'rules' && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-4">
              <p className="font-mono text-[11px] text-theme-muted leading-relaxed">
                Global rules that apply across all tables — join conditions, type casts,
                enum meanings, domain-specific constraints. The AI reads this before every query.
              </p>
              <textarea
                value={rules}
                onChange={(e) => setRules(e.target.value)}
                rows={14}
                placeholder={"- CGPA is stored as NUMERIC(3,1), range 0.0–10.0\n- section column values are 'A' or 'B'\n- admission_year is an INTEGER (e.g. 2021, 2022)"}
                className="w-full bg-theme-code border border-theme-code-border rounded-xl p-4 font-mono text-xs text-theme-text resize-y focus:outline-none focus:border-neon-cyan/50 placeholder:text-theme-dim/40"
              />
            </motion.div>
          )}

          {/* ── TAB 2: Tables & Columns ───────────────────────────────────── */}
          {activeTab === 'tables' && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-4">
              {tableView.length === 0 && (
                <p className="font-mono text-xs text-theme-muted text-center py-10">
                  No tables found. Run schema discovery from the onboarding wizard first.
                </p>
              )}
              {tableView.map((table) => {
                const isOpen = expandedTables.has(table.table_name);
                const toggle = () => setExpandedTables((prev) => {
                  const next = new Set(prev);
                  isOpen ? next.delete(table.table_name) : next.add(table.table_name);
                  return next;
                });
                const hasFilled = table.description || table.keywords;
                return (
                  <div key={table.table_name} className="glass-panel rounded-xl border border-theme-text/5 overflow-hidden">
                    {/* Clickable header */}
                    <button onClick={toggle}
                      className="w-full flex items-center justify-between px-5 py-3 bg-theme-code/20 hover:bg-theme-code/40 transition-all cursor-pointer">
                      <div className="flex items-center gap-2">
                        <RiTableLine className="text-neon-cyan" />
                        <span className="font-mono font-bold text-sm text-neon-cyan">{table.table_name}</span>
                        <span className="font-mono text-[10px] text-theme-dim">({table.columns.length} cols)</span>
                        {hasFilled && (
                          <span className="font-mono text-[9px] text-green-400 border border-green-400/30 bg-green-400/5 px-1.5 py-0.5 rounded-full">configured</span>
                        )}
                      </div>
                      <RiArrowDownSLine className={`text-theme-muted transition-transform duration-200 ${isOpen ? 'rotate-180' : ''}`} />
                    </button>

                    {/* Expandable content */}
                    {isOpen && (
                      <div className="p-5 space-y-4 border-t border-theme-text/5">
                        {/* Description */}
                        <div>
                          <label className="font-mono text-[10px] text-theme-dim uppercase tracking-wider block mb-1">Description</label>
                          <input
                            value={table.description || ''}
                            onChange={(e) => updateTk(table.table_name, 'description', e.target.value)}
                            placeholder="Short description of what this table contains"
                            className="w-full bg-theme-code border border-theme-code-border rounded-lg px-3 py-2 font-mono text-xs text-theme-text focus:outline-none focus:border-neon-cyan/50 placeholder:text-theme-dim/40"
                          />
                        </div>
                        {/* Keywords */}
                        <div>
                          <label className="font-mono text-[10px] text-theme-dim uppercase tracking-wider block mb-1">Keywords (comma-separated)</label>
                          <input
                            value={table.keywords || ''}
                            onChange={(e) => updateTk(table.table_name, 'keywords', e.target.value)}
                            placeholder="student, name, cgpa, roll, grade"
                            className="w-full bg-theme-code border border-theme-code-border rounded-lg px-3 py-2 font-mono text-xs text-theme-text focus:outline-none focus:border-neon-cyan/50 placeholder:text-theme-dim/40"
                          />
                        </div>
                        {/* Columns */}
                        {table.columns.length > 0 && (
                          <div>
                            <label className="font-mono text-[10px] text-theme-dim uppercase tracking-wider block mb-2">Column Annotations</label>
                            <div className="space-y-2">
                              {table.columns.map((col) => (
                                <div key={col.column_name} className="flex items-center gap-3">
                                  <span className="font-mono text-[11px] text-neon-purple/80 w-36 flex-shrink-0 truncate">{col.column_name}</span>
                                  <input
                                    value={col.annotation || ''}
                                    onChange={(e) => updateCol(table.table_name, col.column_name, e.target.value)}
                                    placeholder="Leave blank if self-explanatory"
                                    className="flex-1 bg-theme-code border border-theme-code-border rounded-lg px-3 py-1.5 font-mono text-xs text-theme-text focus:outline-none focus:border-neon-cyan/50 placeholder:text-theme-dim/30"
                                  />
                                </div>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </motion.div>
          )}

          {/* ── TAB 3: Examples ───────────────────────────────────────────── */}
          {activeTab === 'examples' && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-8">

              {/* Curated Examples */}
              <div>
                <div className="flex items-center justify-between mb-3">
                  <h3 className="font-display font-bold text-sm text-theme-text">
                    Curated Examples <span className="font-mono text-theme-dim text-xs">({examples.length}/20)</span>
                  </h3>
                </div>
                <p className="font-mono text-[11px] text-theme-muted mb-4">
                  These go into the AI prompt. Keep 3–5 covering different patterns (filter, JOIN, aggregation).
                </p>

                {examples.length === 0 && (
                  <p className="font-mono text-xs text-theme-dim text-center py-6 border border-dashed border-theme-text/10 rounded-xl">
                    No curated examples yet. Add one below or promote from candidates.
                  </p>
                )}

                <div className="space-y-3">
                  {examples.map((ex, i) => (
                    <div key={i} className="glass-panel rounded-xl p-4 border border-theme-text/5">
                      <div className="flex items-start justify-between gap-3">
                        <div className="flex-1 min-w-0">
                          <p className="font-sans text-xs font-semibold text-theme-text mb-2">"{ex.question}"</p>
                          <pre className="font-mono text-[10px] text-neon-cyan/80 bg-theme-code rounded-lg p-2 overflow-x-auto whitespace-pre-wrap break-all">{ex.sql}</pre>
                        </div>
                        <button onClick={() => deleteExample(i)}
                          className="p-1.5 rounded border border-theme-text/10 text-theme-muted hover:border-red-400/40 hover:text-red-400 transition-all cursor-pointer flex-shrink-0">
                          <RiDeleteBinLine className="text-xs" />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>

                {/* Add new example */}
                <div className="mt-4 glass-panel rounded-xl p-4 border border-neon-cyan/10 space-y-3">
                  <p className="font-mono text-[10px] text-theme-dim uppercase tracking-wider">Add New Example</p>
                  <input
                    value={newQ}
                    onChange={(e) => setNewQ(e.target.value)}
                    placeholder="Question in plain English"
                    className="w-full bg-theme-code border border-theme-code-border rounded-lg px-3 py-2 font-mono text-xs text-theme-text focus:outline-none focus:border-neon-cyan/50 placeholder:text-theme-dim/40"
                  />
                  <textarea
                    value={newSql}
                    onChange={(e) => setNewSql(e.target.value)}
                    rows={3}
                    placeholder="SELECT ... FROM ... WHERE ..."
                    className="w-full bg-theme-code border border-theme-code-border rounded-xl px-3 py-2 font-mono text-xs text-theme-text resize-none focus:outline-none focus:border-neon-cyan/50 placeholder:text-theme-dim/40"
                  />
                  <button onClick={addExample}
                    className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-neon-cyan/10 border border-neon-cyan/30 text-neon-cyan font-mono text-xs hover:bg-neon-cyan/20 transition-all cursor-pointer">
                    <RiAddLine />Add Example
                  </button>
                </div>
              </div>

              {/* Candidates from history */}
              <div>
                <h3 className="font-display font-bold text-sm text-theme-text mb-1">
                  Example Candidates
                  <span className="font-mono text-theme-dim text-xs ml-2">(thumbs-up queries from users)</span>
                </h3>
                <p className="font-mono text-[11px] text-theme-muted mb-4">
                  Queries users rated helpful. Review them and promote the good ones to the curated set.
                </p>

                {candLoading && <p className="font-mono text-xs text-theme-muted">Loading...</p>}

                {!candLoading && candidates.length === 0 && (
                  <p className="font-mono text-xs text-theme-dim text-center py-6 border border-dashed border-theme-text/10 rounded-xl">
                    No thumbs-up queries yet. Ask users to rate their results.
                  </p>
                )}

                <div className="space-y-3">
                  {candidates.map((cand) => {
                    const done = promoted.has(cand.id) || examples.some(e => e.question === cand.question);
                    return (
                      <div key={cand.id} className="glass-panel rounded-xl p-4 border border-theme-text/5 flex items-start gap-3">
                        <RiThumbUpLine className="text-neon-cyan mt-0.5 flex-shrink-0" />
                        <div className="flex-1 min-w-0">
                          <p className="font-sans text-xs font-semibold text-theme-text mb-1">"{cand.question}"</p>
                          <pre className="font-mono text-[10px] text-neon-cyan/70 bg-theme-code rounded-lg p-2 overflow-x-auto whitespace-pre-wrap break-all mb-2">{cand.sql}</pre>
                          <span className="font-mono text-[9px] text-theme-dim">by {cand.user_name} · {cand.row_count} rows</span>
                        </div>
                        <button
                          onClick={() => handlePromote(cand)}
                          disabled={done}
                          className={`flex items-center gap-1 px-3 py-1.5 rounded-lg border font-mono text-[10px] transition-all flex-shrink-0 ${
                            done
                              ? 'border-green-400/30 text-green-400 bg-green-400/5 cursor-default'
                              : 'border-neon-cyan/30 text-neon-cyan hover:bg-neon-cyan/10 cursor-pointer'
                          }`}>
                          {done ? <><RiCheckLine />Promoted</> : <>Promote</>}
                        </button>
                      </div>
                    );
                  })}
                </div>
              </div>
            </motion.div>
          )}
        </>
      )}
    </div>
  );
};

export default ProfileEditor;
