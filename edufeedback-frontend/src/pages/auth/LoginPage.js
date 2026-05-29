import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';

export default function LoginPage({ onSwitchToSignup }) {
  const { login, signup } = useAuth();
  const [email,    setEmail]    = useState('');
  const [password, setPassword] = useState('');
  const [error,    setError]    = useState('');
  const [loading,  setLoading]  = useState(false);
  const [demoLoading, setDemoLoading] = useState(null);
  const [selectedDemo, setSelectedDemo] = useState(null);

  // ── Demo login handler ────────────────────────────────────────────────────
  // Admin always exists (seeded on backend startup).
  // Student demo: auto-creates the account if it doesn't exist, then logs in.
  const handleDemo = async (demo) => {
    setSelectedDemo(demo.label);
    setError('');
    setDemoLoading(demo.label);

    if (demo.label === 'Admin') {
      // Admin is always seeded — just login
      setEmail(demo.email);
      setPassword(demo.password);
      try {
        await login(demo.email, demo.password);
      } catch (err) {
        setError(err.message);
      } finally {
        setDemoLoading(null);
      }
    } else {
      // Student: try login first; if 401, auto-register then login
      setEmail(demo.email);
      setPassword(demo.password);
      try {
        await login(demo.email, demo.password);
      } catch {
        // Account doesn't exist yet — create it automatically
        try {
          await signup(demo.name, demo.email, demo.password);
        } catch (signupErr) {
          // If signup also fails (e.g. already exists but wrong password), show error
          setError(`Demo student setup failed: ${signupErr.message}`);
        }
      } finally {
        setDemoLoading(null);
      }
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await login(email, password);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const demos = [
    {
      label: 'Admin',
      name: 'Admin User',
      email: 'admin@edu.com',
      password: 'admin123',
      color: 'var(--accent-gold)',
      bg: 'var(--accent-gold-dim)',
      icon: '👑',
      note: 'Auto-seeded',
    },
    {
      label: 'Student',
      name: 'Alex Johnson',
      email: 'alex@student.com',
      password: 'student123',
      color: 'var(--accent-teal)',
      bg: 'var(--accent-teal-dim)',
      icon: '🎒',
      note: 'Auto-created',
    },
  ];

  return (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '20px',
      position: 'relative',
    }}>
      <div className="bg-grid" />

      <div style={{
        position: 'fixed', top: '20%', left: '10%',
        width: 400, height: 400,
        background: 'radial-gradient(circle, rgba(245,200,66,0.06) 0%, transparent 70%)',
        pointerEvents: 'none',
      }} />
      <div style={{
        position: 'fixed', bottom: '20%', right: '10%',
        width: 300, height: 300,
        background: 'radial-gradient(circle, rgba(56,217,192,0.06) 0%, transparent 70%)',
        pointerEvents: 'none',
      }} />

      <div style={{ width: '100%', maxWidth: 440, position: 'relative', zIndex: 1 }}>

        {/* Logo */}
        <div style={{ textAlign: 'center', marginBottom: 40 }}>
          <div style={{
            width: 60, height: 60,
            background: 'var(--accent-gold-dim)',
            border: '1px solid rgba(245,200,66,0.3)',
            borderRadius: 16,
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: 28,
            margin: '0 auto 16px',
            animation: 'float 3s ease-in-out infinite',
          }}>🎓</div>
          <h1 style={{
            fontFamily: 'var(--font-display)',
            fontSize: 32,
            fontWeight: 800,
            background: 'linear-gradient(135deg, #f5c842, #ffd54f)',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent',
          }}>EduFeedback</h1>
          <p style={{ color: 'var(--text-muted)', marginTop: 6, fontSize: 14 }}>
            Sign in to your account
          </p>
        </div>

        {/* Demo buttons — one-click login, auto-creates student if needed */}
        <div style={{ marginBottom: 16 }}>
          <div style={{ fontSize: 11, color: 'var(--text-muted)', textAlign: 'center', marginBottom: 10, letterSpacing: '0.06em', fontFamily: 'var(--font-display)', fontWeight: 600, textTransform: 'uppercase' }}>
            Quick Demo Login
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
            {demos.map(demo => (
              <button
                key={demo.label}
                onClick={() => handleDemo(demo)}
                disabled={demoLoading !== null}
                className="btn"
                style={{
                  background: selectedDemo === demo.label ? demo.bg : 'var(--bg-card)',
                  border: `1px solid ${selectedDemo === demo.label ? demo.color : 'var(--border)'}`,
                  color: selectedDemo === demo.label ? demo.color : 'var(--text-secondary)',
                  justifyContent: 'center',
                  flexDirection: 'column',
                  gap: 2,
                  padding: '12px 10px',
                  transition: 'all 0.2s',
                  fontSize: 13,
                }}
              >
                {demoLoading === demo.label ? (
                  <><div className="spinner" style={{ borderTopColor: demo.color, width: 16, height: 16, borderWidth: 2 }} /> Logging in...</>
                ) : (
                  <>{demo.icon} Demo {demo.label}</>
                )}
              </button>
            ))}
          </div>
          <div style={{ fontSize: 11, color: 'var(--text-muted)', textAlign: 'center', marginTop: 8 }}>
            Demo Student account is auto-created on first click
          </div>
        </div>

        {/* Divider */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 24 }}>
          <div style={{ flex: 1, height: 1, background: 'var(--border)' }} />
          <span style={{ color: 'var(--text-muted)', fontSize: 12 }}>or sign in manually</span>
          <div style={{ flex: 1, height: 1, background: 'var(--border)' }} />
        </div>

        {/* Form */}
        <div className="card" style={{ padding: 32, borderColor: 'var(--border-light)' }}>
          {error && (
            <div style={{
              background: 'rgba(255,107,107,0.1)',
              border: '1px solid rgba(255,107,107,0.3)',
              borderRadius: 10,
              padding: '12px 16px',
              fontSize: 13,
              color: 'var(--accent-coral)',
              marginBottom: 20,
            }}>
              ⚠️ {error}
            </div>
          )}

          <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
            <div className="input-group">
              <label className="input-label">Email Address</label>
              <input
                type="email"
                className="input-field"
                placeholder="your@email.com"
                value={email}
                onChange={e => setEmail(e.target.value)}
                required
              />
            </div>
            <div className="input-group">
              <label className="input-label">Password</label>
              <input
                type="password"
                className="input-field"
                placeholder="••••••••"
                value={password}
                onChange={e => setPassword(e.target.value)}
                required
              />
            </div>
            <button
              type="submit"
              className="btn btn-primary btn-lg w-full"
              disabled={loading}
              style={{ justifyContent: 'center', marginTop: 6 }}
            >
              {loading
                ? <><div className="spinner" style={{ borderTopColor: '#0a0a0f' }} /> Signing in...</>
                : '→ Sign In'
              }
            </button>
          </form>

          <div style={{ textAlign: 'center', marginTop: 20, fontSize: 13, color: 'var(--text-muted)' }}>
            No account?{' '}
            <button
              onClick={onSwitchToSignup}
              style={{ background: 'none', border: 'none', color: 'var(--accent-gold)', cursor: 'pointer', fontWeight: 600 }}
            >
              Create one
            </button>
          </div>
        </div>

        {/* Credentials hint */}
        <div style={{
          marginTop: 16,
          padding: '12px 16px',
          background: 'var(--bg-card)',
          border: '1px solid var(--border)',
          borderRadius: 10,
          fontSize: 12,
          color: 'var(--text-muted)',
        }}>
          <div style={{ fontFamily: 'var(--font-display)', fontWeight: 700, marginBottom: 6, color: 'var(--text-secondary)' }}>
            Manual Login Credentials
          </div>
          <div>👑 Admin: <span style={{ color: 'var(--accent-gold)' }}>admin@edu.com</span> / admin123</div>
          <div style={{ marginTop: 3 }}>🎒 Student: Sign up via "Create one" or use Demo Student button</div>
        </div>
      </div>
    </div>
  );
}
