import React from 'react';
import { useAuth } from '../context/AuthContext';

const adminNav = [
  { icon: '⬡', label: 'Dashboard', page: 'dashboard' },
  { icon: '◈', label: 'Courses', page: 'courses' },
  { icon: '◎', label: 'Feedback Analytics', page: 'analytics' },
  { icon: '◇', label: 'All Feedback', page: 'feedbackList' },
];

const studentNav = [
  { icon: '⬡', label: 'Dashboard', page: 'dashboard' },
  { icon: '◈', label: 'My Courses', page: 'courses' },
  { icon: '◎', label: 'Submit Feedback', page: 'submit' },
  { icon: '◇', label: 'My Feedback', page: 'myFeedback' },
];

export default function Sidebar({ currentPage, onNavigate }) {
  const { user, logout } = useAuth();
  const isAdmin = user?.role === 'admin';
  const navItems = isAdmin ? adminNav : studentNav;
  const accentColor = isAdmin ? 'var(--admin-color)' : 'var(--student-color)';
  const activeClass = isAdmin ? 'active' : 'active-teal';

  return (
    <aside className="sidebar">
      <div className="sidebar-logo">
        <div className="logo-text">EduFeedback</div>
        <div className="logo-sub">Feedback Platform</div>
      </div>

      <nav className="sidebar-nav">
        <div className="nav-section-label">Navigation</div>
        {navItems.map(item => (
          <button
            key={item.page}
            className={`nav-item ${currentPage === item.page ? activeClass : ''}`}
            onClick={() => onNavigate(item.page)}
          >
            <span style={{ fontSize: 16, opacity: 0.8 }}>{item.icon}</span>
            {item.label}
          </button>
        ))}
      </nav>

      <div className="sidebar-footer">
        <div className="user-chip" style={{ marginBottom: 10 }}>
          <div
            className="user-avatar"
            style={{
              background: isAdmin ? 'var(--accent-gold-dim)' : 'var(--accent-teal-dim)',
              color: accentColor,
              border: `1px solid ${isAdmin ? 'rgba(245,200,66,0.25)' : 'rgba(56,217,192,0.2)'}`,
            }}
          >
            {user?.name?.charAt(0).toUpperCase()}
          </div>
          <div>
            <div className="user-name">{user?.name}</div>
            <div className="user-role" style={{ color: accentColor, textTransform: 'capitalize' }}>
              {user?.role}
            </div>
          </div>
        </div>
        <button className="btn btn-secondary w-full btn-sm" onClick={logout}>
          Sign Out
        </button>
      </div>
    </aside>
  );
}
