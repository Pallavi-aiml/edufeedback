import React, { createContext, useContext, useState, useEffect } from 'react';

const AuthContext = createContext(null);

const API = 'http://localhost:8000/api/v1';

export function AuthProvider({ children }) {
  const [user,    setUser]    = useState(null);
  const [loading, setLoading] = useState(true);

  // Restore session from localStorage on page refresh
  useEffect(() => {
    const savedUser  = localStorage.getItem('edufeedback_user');
    const savedToken = localStorage.getItem('edufeedback_token');
    if (savedUser && savedToken) {
      setUser(JSON.parse(savedUser));
    }
    setLoading(false);
  }, []);

  // ── Login ────────────────────────────────────────────────────────────────
  const login = async (email, password) => {
    const res = await fetch(`${API}/auth/login`, {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ email, password }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Invalid email or password');
    }

    const data = await res.json();
    localStorage.setItem('edufeedback_token', data.access_token);
    localStorage.setItem('edufeedback_user',  JSON.stringify(data.user));
    setUser(data.user);
    return data.user;
  };

  // ── Signup ───────────────────────────────────────────────────────────────
  const signup = async (name, email, password, role = 'student') => {
    const res = await fetch(`${API}/auth/signup`, {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ name, email, password, role }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Signup failed');
    }

    const data = await res.json();
    localStorage.setItem('edufeedback_token', data.access_token);
    localStorage.setItem('edufeedback_user',  JSON.stringify(data.user));
    setUser(data.user);
    return data.user;
  };

  // ── Logout ───────────────────────────────────────────────────────────────
  const logout = () => {
    setUser(null);
    localStorage.removeItem('edufeedback_user');
    localStorage.removeItem('edufeedback_token');
  };

  // ── Authenticated fetch helper (used by DataContext) ─────────────────────
  const apiFetch = async (path, options = {}) => {
    const token = localStorage.getItem('edufeedback_token');
    const res = await fetch(`${API}${path}`, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(options.headers || {}),
      },
    });
    if (res.status === 401) {
      logout();
      throw new Error('Session expired. Please login again.');
    }
    return res;
  };

  return (
    <AuthContext.Provider value={{ user, login, signup, logout, loading, apiFetch }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
