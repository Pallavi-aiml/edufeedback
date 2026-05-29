import React from 'react';
import { useAuth } from '../../context/AuthContext';
import { useData } from '../../context/DataContext';

export default function StudentDashboard({ onNavigate }) {
  const { user } = useAuth();
  const { courses, hasSubmittedFeedback } = useData();

  const activeCourses = courses.filter(c => c.active);
  const submittedCount = activeCourses.filter(c => hasSubmittedFeedback(c.id, user?.id)).length;
  const pendingCount = activeCourses.length - submittedCount;

  const pending = activeCourses.filter(c => !hasSubmittedFeedback(c.id, user?.id));
  const submitted = activeCourses.filter(c => hasSubmittedFeedback(c.id, user?.id));

  return (
    <div className="page-inner animate-fadeInUp">
      <div className="page-header">
        <h1 className="page-title">
          Hello, <span style={{ color: 'var(--accent-teal)' }}>{user?.name?.split(' ')[0]}</span> 👋
        </h1>
        <p className="page-subtitle">Your feedback helps improve the quality of education for everyone.</p>
      </div>

      {/* Stats */}
      <div className="stats-grid">
        {[
          { label: 'Total Courses', value: activeCourses.length, color: 'var(--accent-teal)', icon: '📚' },
          { label: 'Pending Feedback', value: pendingCount, color: '#f5c842', icon: '⏳' },
          { label: 'Submitted', value: submittedCount, color: 'var(--accent-teal)', icon: '✅' },
          { label: 'Completion', value: activeCourses.length > 0 ? `${Math.round((submittedCount / activeCourses.length) * 100)}%` : '0%', color: 'var(--accent-purple)', icon: '📈' },
        ].map(s => (
          <div key={s.label} className="stat-card" style={{ borderLeft: `3px solid ${s.color}` }}>
            <div className="stat-label">{s.label}</div>
            <div className="stat-value" style={{ color: s.color }}>{s.value}</div>
            <div style={{ fontSize: 22, marginTop: 4 }}>{s.icon}</div>
          </div>
        ))}
      </div>

      {/* Pending */}
      {pending.length > 0 && (
        <div style={{ marginBottom: 28 }}>
          <div style={{ fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: 18, marginBottom: 14, display: 'flex', alignItems: 'center', gap: 10 }}>
            <span style={{ background: 'rgba(245,200,66,0.15)', color: 'var(--accent-gold)', borderRadius: 6, padding: '3px 10px', fontSize: 12 }}>
              ACTION NEEDED
            </span>
            Pending Feedback
          </div>
          <div className="courses-grid">
            {pending.map(course => (
              <div key={course.id} className="card card-glow-teal" style={{ cursor: 'pointer', position: 'relative', overflow: 'hidden' }}
                onClick={() => onNavigate('submit')}>
                <div style={{
                  position: 'absolute', top: 0, left: 0, right: 0, height: 3,
                  background: 'linear-gradient(90deg, var(--accent-gold), #ffd54f)',
                }} />
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 12 }}>
                  <span className="badge badge-gold">{course.code}</span>
                  <span style={{ fontSize: 22 }}>⏳</span>
                </div>
                <h3 style={{ fontFamily: 'var(--font-display)', fontSize: 16, fontWeight: 700, marginBottom: 6 }}>{course.title}</h3>
                <p style={{ fontSize: 13, color: 'var(--text-muted)', marginBottom: 12 }}>{course.instructor}</p>
                <p style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.5, marginBottom: 16, display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden' }}>
                  {course.description}
                </p>
                <button className="btn btn-primary btn-sm w-full" style={{ justifyContent: 'center' }}
                  onClick={e => { e.stopPropagation(); onNavigate('submit'); }}>
                  Submit Feedback →
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Submitted */}
      {submitted.length > 0 && (
        <div>
          <div style={{ fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: 18, marginBottom: 14, display: 'flex', alignItems: 'center', gap: 10 }}>
            <span style={{ background: 'var(--accent-teal-dim)', color: 'var(--accent-teal)', borderRadius: 6, padding: '3px 10px', fontSize: 12 }}>
              DONE
            </span>
            Submitted Feedback
          </div>
          <div className="courses-grid">
            {submitted.map(course => (
              <div key={course.id} className="card" style={{ position: 'relative', overflow: 'hidden', opacity: 0.8 }}>
                <div style={{
                  position: 'absolute', top: 0, left: 0, right: 0, height: 3,
                  background: 'linear-gradient(90deg, var(--accent-teal), #4aebd2)',
                }} />
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 12 }}>
                  <span className="badge badge-teal">{course.code}</span>
                  <span style={{ fontSize: 22 }}>✅</span>
                </div>
                <h3 style={{ fontFamily: 'var(--font-display)', fontSize: 16, fontWeight: 700, marginBottom: 6 }}>{course.title}</h3>
                <p style={{ fontSize: 13, color: 'var(--text-muted)' }}>{course.instructor}</p>
                <div style={{ marginTop: 16, fontSize: 13, color: 'var(--accent-teal)', fontWeight: 600 }}>
                  ✓ Feedback submitted
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {activeCourses.length === 0 && (
        <div className="card">
          <div className="empty-state">
            <div className="empty-icon">📭</div>
            <div className="empty-title">No courses assigned yet</div>
            <div className="empty-desc">Your admin hasn't created any courses yet. Check back soon!</div>
          </div>
        </div>
      )}
    </div>
  );
}
