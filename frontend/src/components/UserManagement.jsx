import React, { useEffect, useState } from 'react';
import { bgvService } from '../services/bgvService';
import { getSessionUser, logoutSession, routeForRole } from '../services/session';

export default function UserManagement() {
  const sessionUser = getSessionUser();
  const [users, setUsers] = useState([]);
  const [form, setForm] = useState({
    email: '',
    password: '',
    firstName: '',
    lastName: '',
    role: 'PM',
    psNumber: '',
  });
  const [message, setMessage] = useState('');
  const [isError, setIsError] = useState(false);
  const [isSaving, setIsSaving] = useState(false);

  const loadUsers = async () => {
    try {
      const response = await bgvService.getUsers({ limit: 200, offset: 0 });
      setUsers(response?.data?.data || []);
    } catch (error) {
      setIsError(true);
      setMessage(error.response?.data?.message || 'Unable to load users.');
    }
  };

  useEffect(() => {
    loadUsers();
  }, []);

  const change = (event) => {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  };

  const submit = async (event) => {
    event.preventDefault();
    setIsSaving(true);
    setMessage('');
    setIsError(false);
    try {
      const payload = {
        ...form,
        psNumber: form.role === 'PM' ? form.psNumber.trim() : null,
      };
      await bgvService.createUser(payload);
      setMessage('Account created successfully.');
      setForm({ email: '', password: '', firstName: '', lastName: '', role: 'PM', psNumber: '' });
      await loadUsers();
    } catch (error) {
      setIsError(true);
      setMessage(error.response?.data?.message || 'Unable to create account.');
    } finally {
      setIsSaving(false);
    }
  };

  const roleOptions = sessionUser?.role === 'SUPER_ADMIN'
    ? ['PM', 'PMO_ADMIN', 'SUPER_ADMIN']
    : ['PM'];

  return (
    <main className="admin-wrapper" style={{ maxWidth: 1000, margin: '40px auto', padding: 24 }}>
      <header style={{ display: 'flex', justifyContent: 'space-between', gap: 12, marginBottom: 24 }}>
        <h1>User management</h1>
        <div style={{ display: 'flex', gap: 8 }}>
          <button className="btn-secondary" onClick={() => { window.location.hash = routeForRole(sessionUser?.role); }}>
            Back
          </button>
          <button className="btn-secondary" onClick={logoutSession}>Logout</button>
        </div>
      </header>

      <form onSubmit={submit} style={{ display: 'grid', gap: 12, maxWidth: 600, marginBottom: 32 }}>
        <h2>Provision account</h2>
        <label>Email<input name="email" type="email" required value={form.email} onChange={change} /></label>
        <label>Temporary password (minimum 12 characters)
          <input name="password" type="password" minLength={12} required value={form.password} onChange={change} autoComplete="new-password" />
        </label>
        <label>First name<input name="firstName" required value={form.firstName} onChange={change} /></label>
        <label>Last name<input name="lastName" required value={form.lastName} onChange={change} /></label>
        <label>Role
          <select name="role" value={form.role} onChange={change}>
            {roleOptions.map((role) => <option key={role} value={role}>{role.replace(/_/g, ' ')}</option>)}
          </select>
        </label>
        {form.role === 'PM' && (
          <label>PS Number<input name="psNumber" inputMode="numeric" pattern="[0-9]+" required value={form.psNumber} onChange={change} /></label>
        )}
        {message && <div role="status" style={{ color: isError ? '#b91c1c' : '#166534' }}>{message}</div>}
        <button className="btn-primary" type="submit" disabled={isSaving}>
          {isSaving ? 'Creating…' : 'Create account'}
        </button>
      </form>

      <h2>Accounts</h2>
      <div className="table-responsive">
        <table className="admin-table">
          <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>PS Number</th><th>Enabled</th></tr></thead>
          <tbody>
            {users.map((user) => (
              <tr key={user.userId}>
                <td>{user.fullName}</td><td>{user.email}</td><td>{user.role}</td>
                <td>{user.psNumber || '—'}</td><td>{user.enabled ? 'Yes' : 'No'}</td>
              </tr>
            ))}
            {users.length === 0 && <tr><td colSpan="5">No users found.</td></tr>}
          </tbody>
        </table>
      </div>
    </main>
  );
}