import React from 'react';
import { useAuth } from '../../context/AuthContext';
import { useData } from '../../context/DataContext';

export default function StudentCourses({ onNavigate }) {
  const { user } = useAuth();
  const { courses, hasSubmittedFeedback } = useData();
  const activeCourses = courses.filter(c => c.active);

  return (
    <div className="page-inner animate-fadeInUp">
      <div className="page-header">
        <h1 className="page-title">My Courses</h1>
        <p className="page-subtitle">{activeCourses.length} courses available this semester</p>
      </div>

      {activeCourses.length === 0 ? (
        <div className="card">
          <div className="empty-state">
            <div className="empty-icon">📚</div>
            <div className="empty-title">No courses available</div>
            <div className="empty-desc">Your admin hasn't created any courses yet.</div>
          </div>
        </div>
      ) : (
        <div className="courses-grid">
          {activeCourses.map(course => {
            const done = hasSubmittedFeedback(course.id, user?.id);
            return (
              <div key={course.id} className="card" style={{ position: 'relative', overflow: 'hidden', borderColor: done ? 'rgba(56,217,192,0.2)' : 'var(--border)' }}>
                <div style={{
                  position: 'absolute', top: 0, left: 0, right: 0, height: 3,
                  background: done
                    ? 'linear-gradient(90deg, var(--accent-teal), #4aebd2)'
                    : 'linear-gradient(90deg, #2a2a3a, #3a3a52)',
                }} />

                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 14 }}>
                  <span className="badge badge-purple">{course.code}</span>
                  <span className={`badge ${done ? 'badge-teal' : 'badge-gold'}`}>
                    {done ? '✓ Done' : '⏳ Pending'}
                  </span>
                </div>

                <h3 style={{ fontFamily: 'var(--font-display)', fontSize: 17, fontWeight: 700, marginBottom: 8, lineHeight: 1.3 }}>
                  {course.title}
                </h3>
                <p style={{ fontSize: 13, color: 'var(--text-muted)', marginBottom: 12 }}>
                  👨‍🏫 {course.instructor}
                </p>
                <p style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.6, marginBottom: 16, display: '-webkit-box', WebkitLineClamp: 3, WebkitBoxOrient: 'vertical', overflow: 'hidden' }}>
                  {course.description}
                </p>

                <div style={{ display: 'flex', gap: 8, marginBottom: 16, flexWrap: 'wrap' }}>
                  <span className="badge badge-gold">{course.category}</span>
                  <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>📖 {course.credits} credits</span>
                </div>

                {!done ? (
                  <button
                    className="btn btn-primary btn-sm w-full"
                    style={{ justifyContent: 'center' }}
                    onClick={() => onNavigate('submit')}
                  >
                    Submit Feedback →
                  </button>
                ) : (
                  <div style={{
                    textAlign: 'center',
                    fontSize: 13,
                    color: 'var(--accent-teal)',
                    fontWeight: 600,
                    padding: '9px 0',
                    background: 'var(--accent-teal-dim)',
                    borderRadius: 8,
                    border: '1px solid rgba(56,217,192,0.2)',
                  }}>
                    ✓ Feedback submitted
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
