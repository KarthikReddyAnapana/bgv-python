import React, { useEffect, useState } from 'react';
import PmForm from './components/PmForm';
import PmDashboard from './components/PmDashboard';
import History from './components/History';
import AdminForm from './components/AdminForm';
import SuperAdmin from './components/SuperAdmin';
import UserManagement from './components/UserManagement';
import { bgvService } from './services/bgvService';
import { getSessionUser, saveSession, routeForRole } from './services/session';

export default function App() {
  const [route, setRoute] = useState(window.location.hash || '');
  const [theme, setTheme] = useState('light');
  const [sessionUser, setSessionUser] = useState(() => getSessionUser());
  const [loginEmail, setLoginEmail] = useState('');
  const [loginPassword, setLoginPassword] = useState('');
  const [loginError, setLoginError] = useState('');

  useEffect(() => {
    // Drop credentials persisted by the previous demo-login implementation.
    window.localStorage.removeItem('bgv_token');
    window.localStorage.removeItem('bgvUserRole');
    window.localStorage.removeItem('bgvUserPs');
    // Hash navigation keeps routing client-side without requiring server-side route rewrites.
    const onHash = () => {
      setRoute(window.location.hash || '');
    };
    window.addEventListener('hashchange', onHash);
    const onLogout = () => setSessionUser(null);
    window.addEventListener('bgv:logout', onLogout);
    onHash();
    return () => {
      window.removeEventListener('hashchange', onHash);
      window.removeEventListener('bgv:logout', onLogout);
    };
  }, []);

  useEffect(() => {
    const saved = window.localStorage.getItem('app-theme');
    if (saved === 'dark' || saved === 'light') setTheme(saved);
  }, []);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme === 'dark' ? 'dark' : 'light');
    window.localStorage.setItem('app-theme', theme);
  }, [theme]);

  const toggleTheme = () => setTheme(t => (t === 'dark' ? 'light' : 'dark'));

  const handleLogin = async () => {
    const email = loginEmail.trim();
    if (!email || !loginPassword) {
      setLoginError('Email and password are required');
      return;
    }
    setLoginError('');
    try {
      const response = await bgvService.login(email, loginPassword);
      const user = response?.data?.data;
      if (!user?.token || !user?.role) {
        setLoginError('The server returned an invalid login response.');
        return;
      }
      const { token, ...authenticatedUser } = user;
      saveSession(authenticatedUser, token);
      setSessionUser(authenticatedUser);
      setLoginPassword('');
      window.location.hash = routeForRole(user.role);
    } catch (error) {
      const status = error.response?.status;
      if (status === 401) {
        setLoginError('Email or password is incorrect.');
      } else if (status === 429) {
        setLoginError(error.response?.data?.message || 'Too many login attempts. Please try again later.');
      } else if (status === 503) {
        setLoginError(error.response?.data?.message || 'Login is temporarily unavailable. Please try again later.');
      } else {
        setLoginError('Could not sign in. Check that the backend is available and try again.');
      }
    }
  };

  const renderLogin = () => (
    <div className="app-shell">
      <div className="container">
        <div className="page-header">
          <div className="brand">
            <div className="page-title">BGV Request Management System</div>
            <div className="muted" style={{ fontSize: '15px' }}>
              Sign in with your account
            </div>
          </div>

          <div style={{ display: 'flex', gap: 12, alignItems: 'center', flexWrap: 'wrap' }}>
            <button className="theme-toggle" onClick={toggleTheme} aria-label="Toggle theme">
              {theme === 'dark' ? 'Light mode' : 'Dark mode'}
            </button>
          </div>
        </div>

        <div style={{
          background: 'var(--card-bg)',
          borderRadius: '16px',
          padding: '32px',
          marginTop: 24,
          border: '1px solid var(--border-color)',
          maxWidth: '520px',
          marginLeft: 'auto',
          marginRight: 'auto'
        }}>
          <h2 style={{ marginTop: 0, marginBottom: 16, color: 'var(--text-color)' }}>
            Login
          </h2>
          <div style={{ display: 'grid', gap: 16 }}>
            <label style={{ display: 'grid', gap: 6, fontWeight: 600, color: 'var(--text-color)' }}>
              <span>Email <span style={{ color: '#ef4444' }}>*</span></span>
              <input
                type="email"
                autoComplete="username"
                value={loginEmail}
                onChange={(e) => setLoginEmail(e.target.value)}
                placeholder="name@example.com"
                style={{
                  padding: '10px 12px',
                  borderRadius: '8px',
                  border: '1px solid var(--input-border)',
                  background: 'var(--input-bg)',
                  color: 'var(--input-text)'
                }}
              />
            </label>

            <label style={{ display: 'grid', gap: 6, fontWeight: 600, color: 'var(--text-color)' }}>
              Password
              <input
                type="password"
                autoComplete="current-password"
                value={loginPassword}
                onChange={(e) => setLoginPassword(e.target.value)}
                onKeyDown={(e) => { if (e.key === 'Enter') handleLogin(); }}
                style={{
                  padding: '10px 12px',
                  borderRadius: '8px',
                  border: '1px solid var(--input-border)',
                  background: 'var(--input-bg)',
                  color: 'var(--input-text)'
                }}
              />
            </label>

            {loginError && (
              <div style={{ color: '#c33', background: '#fee', padding: '10px 12px', borderRadius: '8px' }}>
                {loginError}
              </div>
            )}

            <button
              className="btn-primary"
              onClick={handleLogin}
              style={{ padding: '12px 20px', borderRadius: '8px', fontWeight: 700 }}
            >
              Continue
            </button>
          </div>
        </div>
      </div>
    </div>
  );

  const isLoginRoute = route === '' || route === '#/login';
  if (isLoginRoute || !sessionUser) {
    return renderLogin();
  }

  // Match the dashboard before the broader /pm prefix; these checks only control the UI.
  if (route.startsWith('#/pm-dashboard')) {
    if (sessionUser.role !== 'PM') return renderLogin();
    return <PmDashboard />;
  }
  if (route.startsWith('#/pm')) {
    if (sessionUser.role !== 'PM') return renderLogin();
    return <PmForm />;
  }
  if (route.startsWith('#/history')) return <History />;
  if (route.startsWith('#/users')) {
    if (sessionUser.role !== 'PMO_ADMIN' && sessionUser.role !== 'SUPER_ADMIN') return renderLogin();
    return <UserManagement />;
  }
  if (route.startsWith('#/admin')) {
    if (sessionUser.role !== 'PMO_ADMIN' && sessionUser.role !== 'SUPER_ADMIN') return renderLogin();
    return <AdminForm />;
  }
  if (route.startsWith('#/super-admin')) {
    if (sessionUser.role !== 'SUPER_ADMIN') return renderLogin();
    return <SuperAdmin />;
  }

  window.location.hash = routeForRole(sessionUser.role);
  return null;
}