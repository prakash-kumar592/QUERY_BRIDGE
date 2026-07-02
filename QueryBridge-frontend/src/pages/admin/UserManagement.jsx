import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { RiArrowLeftLine, RiUserLine, RiAdminLine, RiAddLine, RiRefreshLine,
         RiUserUnfollowLine, RiUserFollowLine, RiDeleteBin5Line, RiAlertLine,
         RiDatabaseLine, RiCheckLine, RiCloseLine, RiLockPasswordLine,
         RiEyeLine, RiEyeOffLine } from 'react-icons/ri';
import { listUsers, createAdminUser, toggleUserActive, deleteUser,
         listDatabases, getUserDatabases, setUserDatabases, resetUserPassword } from '../../services/adminApi';

const UserManagement = ({ setCurrentPage }) => {
  const [users, setUsers]           = useState([]);
  const [databases, setDatabases]   = useState([]);
  const [loading, setLoading]       = useState(true);
  const [error, setError]           = useState('');
  const [showForm, setShowForm]     = useState(false);
  const [form, setForm]             = useState({ name: '', email: '', password: '', role: 'user', database_ids: [] });
  const [formError, setFormError]   = useState('');
  const [formSuccess, setFormSuccess] = useState('');
  const [toggling, setToggling]     = useState(null);
  const [confirmDelete, setConfirmDelete] = useState(null);

  // Password reset state
  const [resetingId, setResetingId]     = useState(null);
  const [newPassword, setNewPassword]   = useState('');
  const [showNewPw, setShowNewPw]       = useState(false);
  const [resetSaving, setResetSaving]   = useState(false);
  const [resetMsg, setResetMsg]         = useState('');

  const startReset = (userId) => {
    setResetingId(userId);
    setNewPassword('');
    setShowNewPw(false);
    setResetMsg('');
  };

  const handleResetPassword = async (userId) => {
    if (newPassword.length < 8) { setResetMsg('Min 8 characters.'); return; }
    setResetSaving(true);
    setResetMsg('');
    try {
      await resetUserPassword(userId, newPassword);
      setResetMsg('✓ Password reset successfully.');
      setTimeout(() => { setResetingId(null); setResetMsg(''); }, 1800);
    } catch (err) {
      setResetMsg(err.response?.data?.message || 'Failed to reset password.');
    } finally {
      setResetSaving(false);
    }
  };

  // DB access editing state
  const [editingAccessId, setEditingAccessId]   = useState(null);
  const [accessIds, setAccessIds]               = useState([]);
  const [accessLoading, setAccessLoading]       = useState(false);
  const [accessSaving, setAccessSaving]         = useState(false);

  const load = () => {
    setLoading(true);
    Promise.all([
      listUsers(),
      listDatabases(),
    ])
      .then(([uData, dData]) => {
        setUsers(uData.users || []);
        setDatabases(dData.databases || []);
      })
      .catch((e) => setError(e.response?.data?.message || 'Failed to load data.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, []);

  const toggleFormDb = (id) => {
    setForm((f) => ({
      ...f,
      database_ids: f.database_ids.includes(id)
        ? f.database_ids.filter((d) => d !== id)
        : [...f.database_ids, id],
    }));
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    setFormError(''); setFormSuccess('');
    try {
      await createAdminUser(form);
      setFormSuccess('User created successfully.');
      setForm({ name: '', email: '', password: '', role: 'user', database_ids: [] });
      load();
      setTimeout(() => { setFormSuccess(''); setShowForm(false); }, 2000);
    } catch (err) {
      setFormError(err.response?.data?.message || 'Failed to create user.');
    }
  };

  const handleToggle = async (user) => {
    setToggling(user.id);
    try {
      await toggleUserActive(user.id);
      load();
    } catch (err) {
      setError(err.response?.data?.message || 'Action failed.');
    } finally {
      setToggling(null);
    }
  };

  const handleDelete = async (userId) => {
    try {
      await deleteUser(userId);
      setConfirmDelete(null);
      load();
    } catch (err) {
      setError(err.response?.data?.message || 'Delete failed.');
      setConfirmDelete(null);
    }
  };

  const startEditAccess = async (userId) => {
    setEditingAccessId(userId);
    setAccessLoading(true);
    try {
      const data = await getUserDatabases(userId);
      setAccessIds(data.database_ids || []);
    } catch {
      setAccessIds([]);
    } finally {
      setAccessLoading(false);
    }
  };

  const toggleAccessDb = (id) => {
    setAccessIds((prev) =>
      prev.includes(id) ? prev.filter((d) => d !== id) : [...prev, id]
    );
  };

  const saveAccess = async (userId) => {
    setAccessSaving(true);
    try {
      await setUserDatabases(userId, accessIds);
      setEditingAccessId(null);
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to update access.');
    } finally {
      setAccessSaving(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-10 space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3 mb-2">
        <button onClick={() => setCurrentPage('admin')} className="text-theme-muted hover:text-neon-cyan transition-colors">
          <RiArrowLeftLine className="text-xl" />
        </button>
        <div>
          <h1 className="font-display font-extrabold text-xl text-neon-cyan tracking-wider">MANAGE USERS</h1>
          <p className="font-mono text-[10px] text-theme-muted">{users.length} account(s) total</p>
        </div>
        <div className="ml-auto flex items-center gap-2">
          <button onClick={load} className="text-theme-muted hover:text-neon-cyan transition-colors p-2">
            <RiRefreshLine className={loading ? 'animate-spin' : ''} />
          </button>
          <button
            onClick={() => setShowForm((v) => !v)}
            className="flex items-center gap-2 bg-neon-cyan/10 hover:bg-neon-cyan/20 border border-neon-cyan/40 text-neon-cyan font-display font-bold text-xs px-4 py-2 rounded-lg transition-all cursor-pointer"
          >
            <RiAddLine /> New User
          </button>
        </div>
      </div>

      {error && <div className="font-mono text-xs text-red-400">{error}</div>}

      {/* Create User Form */}
      <AnimatePresence>
        {showForm && (
          <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }}
            className="glass-panel-cyan rounded-xl p-5">
            <h2 className="font-display font-bold text-theme-text mb-4">Create New User</h2>
            <form onSubmit={handleCreate} className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {[
                  { key: 'name',     label: 'Name',     placeholder: 'Arun Sharma' },
                  { key: 'email',    label: 'Email',    placeholder: 'arun@example.com' },
                  { key: 'password', label: 'Password', placeholder: '••••••••', type: 'password' },
                ].map(({ key, label, placeholder, type }) => (
                  <div key={key}>
                    <label className="block font-mono text-[10px] text-theme-muted uppercase mb-1">{label}</label>
                    <input
                      type={type || 'text'}
                      value={form[key]}
                      onChange={(e) => setForm((f) => ({ ...f, [key]: e.target.value }))}
                      placeholder={placeholder}
                      required
                      className="w-full bg-theme-input border border-theme-input-border rounded-lg p-2.5 text-sm font-mono text-theme-text focus:outline-none focus:border-neon-cyan transition-colors"
                    />
                  </div>
                ))}
                <div>
                  <label className="block font-mono text-[10px] text-theme-muted uppercase mb-1">Role</label>
                  <select
                    value={form.role}
                    onChange={(e) => setForm((f) => ({ ...f, role: e.target.value }))}
                    className="w-full bg-theme-input border border-theme-input-border rounded-lg p-2.5 text-sm font-mono text-theme-text focus:outline-none focus:border-neon-cyan transition-colors"
                  >
                    <option value="user">User</option>
                    <option value="admin">Admin</option>
                  </select>
                </div>
              </div>

              {/* Database Access Selection */}
              {form.role === 'user' && databases.length > 0 && (
                <div>
                  <label className="block font-mono text-[10px] text-theme-muted uppercase mb-2">
                    Database Access <span className="text-theme-dim normal-case">(select which databases this user can see)</span>
                  </label>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    {databases.map((db) => {
                      const checked = form.database_ids.includes(db.id);
                      return (
                        <button
                          key={db.id}
                          type="button"
                          onClick={() => toggleFormDb(db.id)}
                          className={`flex items-center gap-2.5 p-3 rounded-lg border text-left transition-all cursor-pointer ${
                            checked
                              ? 'border-neon-cyan/50 bg-neon-cyan/10 text-neon-cyan'
                              : 'border-theme-text/10 bg-theme-code/10 text-theme-muted hover:border-theme-text/30'
                          }`}
                        >
                          <div className={`w-4 h-4 rounded border flex items-center justify-center flex-shrink-0 ${
                            checked ? 'bg-neon-cyan border-neon-cyan' : 'border-theme-text/30'
                          }`}>
                            {checked && <RiCheckLine className="text-black text-[10px]" />}
                          </div>
                          <div>
                            <div className="font-mono text-xs font-semibold">{db.display_name}</div>
                            <div className="font-mono text-[9px] opacity-60">{db.db_name}</div>
                          </div>
                        </button>
                      );
                    })}
                  </div>
                  {form.database_ids.length === 0 && (
                    <p className="font-mono text-[10px] text-yellow-400 mt-1.5">
                      ⚠ No database selected — this user won't see any database after login.
                    </p>
                  )}
                </div>
              )}

              {formError   && <div className="font-mono text-xs text-red-400">{formError}</div>}
              {formSuccess && <div className="font-mono text-xs text-green-400">{formSuccess}</div>}

              <div className="flex gap-3">
                <button type="submit"
                  className="bg-gradient-to-r from-neon-cyan to-neon-blue text-black font-display font-bold text-xs px-6 py-2.5 rounded-lg transition-all cursor-pointer">
                  Create User
                </button>
                <button type="button" onClick={() => setShowForm(false)}
                  className="text-theme-muted hover:text-theme-text font-mono text-xs transition-colors cursor-pointer">
                  Cancel
                </button>
              </div>
            </form>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Users List */}
      {!loading && users.length === 0 && (
        <div className="glass-panel rounded-xl p-6 text-center font-mono text-[12px] text-theme-muted">
          No users yet.
        </div>
      )}

      <div className="space-y-3">
        {users.map((u) => (
          <motion.div
            key={u.id}
            initial={{ opacity: 0, x: -10 }}
            animate={{ opacity: 1, x: 0 }}
            className="glass-panel rounded-xl overflow-hidden"
          >
            {/* User row */}
            <div className="px-4 py-3 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className={`p-1.5 rounded-lg ${u.role === 'admin' ? 'bg-neon-purple/10' : 'bg-neon-cyan/10'}`}>
                  {u.role === 'admin'
                    ? <RiAdminLine className="text-neon-purple" />
                    : <RiUserLine className="text-neon-cyan" />}
                </div>
                <div>
                  <div className="font-display font-semibold text-sm text-theme-text">{u.name}</div>
                  <div className="font-mono text-[10px] text-theme-muted">{u.email}</div>
                </div>
              </div>

              <div className="flex items-center gap-2 flex-wrap justify-end">
                <span className={`font-mono text-[10px] px-2 py-0.5 rounded-full border ${
                  u.role === 'admin'
                    ? 'text-neon-purple border-neon-purple/30 bg-neon-purple/5'
                    : 'text-neon-cyan border-neon-cyan/30 bg-neon-cyan/5'
                }`}>
                  {u.role.toUpperCase()}
                </span>
                <span className={`font-mono text-[10px] px-2 py-0.5 rounded-full border ${
                  u.is_active
                    ? 'text-green-400 border-green-400/30'
                    : 'text-red-400 border-red-400/30'
                }`}>
                  {u.is_active ? 'ACTIVE' : 'INACTIVE'}
                </span>

                {/* Reset Password button */}
                <button
                  onClick={() => resetingId === u.id ? setResetingId(null) : startReset(u.id)}
                  className={`flex items-center gap-1 px-2.5 py-1 rounded-lg border font-mono text-[10px] transition-all cursor-pointer ${
                    resetingId === u.id
                      ? 'border-neon-purple/50 bg-neon-purple/10 text-neon-purple'
                      : 'border-theme-text/15 text-theme-muted hover:border-neon-purple/30 hover:text-neon-purple'
                  }`}
                >
                  <RiLockPasswordLine className="text-xs" /> Reset PW
                </button>

                {/* DB Access button — only for regular users */}
                {u.role === 'user' && (
                  <button
                    onClick={() => editingAccessId === u.id ? setEditingAccessId(null) : startEditAccess(u.id)}
                    className={`flex items-center gap-1 px-2.5 py-1 rounded-lg border font-mono text-[10px] transition-all cursor-pointer ${
                      editingAccessId === u.id
                        ? 'border-neon-cyan/50 bg-neon-cyan/10 text-neon-cyan'
                        : 'border-theme-text/15 text-theme-muted hover:border-neon-cyan/30 hover:text-neon-cyan'
                    }`}
                  >
                    <RiDatabaseLine className="text-xs" /> DB Access
                  </button>
                )}

                <button
                  onClick={() => handleToggle(u)}
                  disabled={toggling === u.id}
                  className={`flex items-center gap-1 px-2.5 py-1 rounded-lg border font-mono text-[10px] transition-all cursor-pointer disabled:opacity-50 ${
                    u.is_active
                      ? 'border-red-400/30 text-red-400 hover:bg-red-400/10'
                      : 'border-green-400/30 text-green-400 hover:bg-green-400/10'
                  }`}
                >
                  {u.is_active
                    ? <><RiUserUnfollowLine className="text-xs" /> Remove</>
                    : <><RiUserFollowLine  className="text-xs" /> Restore</>}
                </button>

                {confirmDelete === u.id ? (
                  <div className="flex items-center gap-1">
                    <span className="font-mono text-[9px] text-red-400 flex items-center gap-1">
                      <RiAlertLine /> Sure?
                    </span>
                    <button onClick={() => handleDelete(u.id)}
                      className="px-2 py-1 rounded-lg border border-red-500/50 bg-red-500/15 text-red-400 font-mono text-[10px] hover:bg-red-500/25 transition-all cursor-pointer">
                      Yes, delete
                    </button>
                    <button onClick={() => setConfirmDelete(null)}
                      className="px-2 py-1 rounded-lg border border-theme-text/10 text-theme-muted font-mono text-[10px] hover:text-theme-text transition-all cursor-pointer">
                      Cancel
                    </button>
                  </div>
                ) : (
                  <button onClick={() => setConfirmDelete(u.id)}
                    className="p-1.5 rounded-lg border border-red-500/20 text-red-500/60 hover:border-red-500/50 hover:text-red-400 hover:bg-red-500/10 transition-all cursor-pointer">
                    <RiDeleteBin5Line className="text-xs" />
                  </button>
                )}
              </div>
            </div>

            {/* Inline Reset Password Panel */}
            <AnimatePresence>
              {resetingId === u.id && (
                <motion.div
                  initial={{ height: 0, opacity: 0 }}
                  animate={{ height: 'auto', opacity: 1 }}
                  exit={{ height: 0, opacity: 0 }}
                  transition={{ duration: 0.2 }}
                  className="border-t border-theme-text/10 bg-theme-code/10 px-4 py-4"
                >
                  <div className="flex items-center justify-between mb-3">
                    <span className="font-mono text-[10px] text-theme-muted uppercase tracking-wider flex items-center gap-1.5">
                      <RiLockPasswordLine className="text-neon-purple" />
                      Reset Password for <span className="text-neon-purple">{u.name}</span>
                    </span>
                    <button onClick={() => setResetingId(null)} className="text-theme-muted hover:text-theme-text">
                      <RiCloseLine />
                    </button>
                  </div>
                  <div className="flex items-center gap-2 max-w-sm">
                    <div className="relative flex-1">
                      <input
                        type={showNewPw ? 'text' : 'password'}
                        value={newPassword}
                        onChange={(e) => setNewPassword(e.target.value)}
                        placeholder="Enter new password"
                        className="w-full bg-theme-input border border-theme-input-border rounded-lg p-2.5 pr-9 text-sm font-mono text-theme-text focus:outline-none focus:border-neon-purple transition-colors"
                      />
                      <button
                        type="button"
                        onClick={() => setShowNewPw((v) => !v)}
                        className="absolute right-2.5 top-1/2 -translate-y-1/2 text-theme-muted hover:text-neon-purple transition-colors"
                      >
                        {showNewPw ? <RiEyeOffLine /> : <RiEyeLine />}
                      </button>
                    </div>
                    <button
                      onClick={() => handleResetPassword(u.id)}
                      disabled={resetSaving}
                      className="bg-gradient-to-r from-neon-purple to-neon-cyan text-black font-display font-bold text-xs px-4 py-2.5 rounded-lg transition-all cursor-pointer disabled:opacity-50 whitespace-nowrap"
                    >
                      {resetSaving ? 'Saving...' : 'Set Password'}
                    </button>
                  </div>
                  {resetMsg && (
                    <p className={`font-mono text-[10px] mt-2 ${resetMsg.startsWith('✓') ? 'text-green-400' : 'text-red-400'}`}>
                      {resetMsg}
                    </p>
                  )}
                </motion.div>
              )}
            </AnimatePresence>

            {/* Inline DB Access Editor */}
            <AnimatePresence>
              {editingAccessId === u.id && (
                <motion.div
                  initial={{ height: 0, opacity: 0 }}
                  animate={{ height: 'auto', opacity: 1 }}
                  exit={{ height: 0, opacity: 0 }}
                  transition={{ duration: 0.2 }}
                  className="border-t border-theme-text/10 bg-theme-code/10 px-4 py-4"
                >
                  <div className="flex items-center justify-between mb-3">
                    <span className="font-mono text-[10px] text-theme-muted uppercase tracking-wider flex items-center gap-1.5">
                      <RiDatabaseLine className="text-neon-cyan" />
                      Database Access for <span className="text-neon-cyan">{u.name}</span>
                    </span>
                    <button onClick={() => setEditingAccessId(null)} className="text-theme-muted hover:text-theme-text">
                      <RiCloseLine />
                    </button>
                  </div>

                  {accessLoading ? (
                    <p className="font-mono text-[11px] text-theme-muted">Loading...</p>
                  ) : databases.length === 0 ? (
                    <p className="font-mono text-[11px] text-theme-muted">No databases available.</p>
                  ) : (
                    <>
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mb-3">
                        {databases.map((db) => {
                          const checked = accessIds.includes(db.id);
                          return (
                            <button
                              key={db.id}
                              type="button"
                              onClick={() => toggleAccessDb(db.id)}
                              className={`flex items-center gap-2.5 p-2.5 rounded-lg border text-left transition-all cursor-pointer ${
                                checked
                                  ? 'border-neon-cyan/50 bg-neon-cyan/10 text-neon-cyan'
                                  : 'border-theme-text/10 bg-theme-code/10 text-theme-muted hover:border-theme-text/30'
                              }`}
                            >
                              <div className={`w-4 h-4 rounded border flex items-center justify-center flex-shrink-0 ${
                                checked ? 'bg-neon-cyan border-neon-cyan' : 'border-theme-text/30'
                              }`}>
                                {checked && <RiCheckLine className="text-black text-[10px]" />}
                              </div>
                              <div>
                                <div className="font-mono text-xs font-semibold">{db.display_name}</div>
                                <div className="font-mono text-[9px] opacity-60">{db.db_name}</div>
                              </div>
                            </button>
                          );
                        })}
                      </div>
                      {accessIds.length === 0 && (
                        <p className="font-mono text-[10px] text-yellow-400 mb-2">
                          ⚠ No database selected — this user won't see any database.
                        </p>
                      )}
                      <button
                        onClick={() => saveAccess(u.id)}
                        disabled={accessSaving}
                        className="bg-gradient-to-r from-neon-cyan to-neon-blue text-black font-display font-bold text-xs px-5 py-2 rounded-lg transition-all cursor-pointer disabled:opacity-50"
                      >
                        {accessSaving ? 'Saving...' : 'Save Access'}
                      </button>
                    </>
                  )}
                </motion.div>
              )}
            </AnimatePresence>
          </motion.div>
        ))}
      </div>
    </div>
  );
};

export default UserManagement;
