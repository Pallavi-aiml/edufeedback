import React from 'react';
import { useAuth } from '../../context/AuthContext';
import { useData } from '../../context/DataContext';

export default function MyFeedback() {
  const { user } = useAuth();
  const { feedback, courses } = useData();

  const myFeedback = feedback.filter(f => f.studentId === user?.id)
    .sort((a, b) => new Date(b.submittedAt) - new Date(a.submittedAt));

  const stars = (n) => '★'.repeat(Math.round(n)) + '☆'.repeat(5 - Math.round(n));

  return (
    <div className="page-inner animate-fadeInUp">
      <div className="page-header">
        <h1 className="page-title">My Feedback History</h1>
        <p className="page-subtitle">{myFeedback.length} submission{myFeedback.length !== 1 ? 's' : ''}</p>
      </div>

      {myFeedback.length === 0 ? (
        <div className="card">
          <div className="empty-state">
            <div className="empty-icon">💬</div>
            <div className="empty-title">No feedback submitted yet</div>
            <div className="empty-desc">Submit feedback for your courses to see your history here.</div>
          </div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          {myFeedback.map(f => {
            const course = courses.find(c => c.id === f.courseId);
            const date = new Date(f.submittedAt).toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' });
            return (
              <div key={f.id} className="card card-glow-teal" style={{ position: 'relative', overflow: 'hidden' }}>
                <div style={{
                  position: 'absolute', top: 0, left: 0, bottom: 0, width: 4,
                  background: f.sentiment === 'positive' ? 'var(--accent-teal)' : f.sentiment === 'neutral' ? 'var(--accent-gold)' : 'var(--accent-coral)',
                }} />
                <div style={{ paddingLeft: 16 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 16, flexWrap: 'wrap', gap: 10 }}>
                    <div>
                      <div style={{ fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: 17 }}>{course?.title || 'Unknown Course'}</div>
                      <div style={{ fontSize: 13, color: 'var(--text-muted)', marginTop: 4 }}>
                        {course?.code} · {course?.instructor} · {date}
                      </div>
                    </div>
                    <div style={{ display: 'flex', gap: 6 }}>
                      <span className={`badge badge-${f.sentiment === 'positive' ? 'teal' : f.sentiment === 'neutral' ? 'gold' : 'coral'}`}>
                        {f.sentiment}
                      </span>
                      {f.wouldRecommend && <span className="badge badge-purple">Recommends</span>}
                    </div>
                  </div>

                  {/* Rating breakdown */}
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(140px, 1fr))', gap: 10, marginBottom: 16 }}>
                    {[
                      { label: 'Content', val: f.ratings.content },
                      { label: 'Instructor', val: f.ratings.instructor },
                      { label: 'Resources', val: f.ratings.resources },
                      { label: 'Difficulty', val: f.ratings.difficulty },
                    ].map(d => (
                      <div key={d.label} style={{
                        background: 'var(--bg-secondary)',
                        borderRadius: 8,
                        padding: '10px 12px',
                        border: '1px solid var(--border)',
                      }}>
                        <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 4, textTransform: 'uppercase', letterSpacing: '0.07em', fontFamily: 'var(--font-display)', fontWeight: 600 }}>{d.label}</div>
                        <div style={{ color: 'var(--accent-gold)', fontSize: 15 }}>
                          {stars(d.val)}
                        </div>
                        <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--text-primary)', marginTop: 2 }}>{d.val}/5</div>
                      </div>
                    ))}
                  </div>

                  {/* Overall */}
                  <div style={{
                    display: 'flex', alignItems: 'center', gap: 10,
                    background: 'var(--accent-gold-dim)',
                    border: '1px solid rgba(245,200,66,0.2)',
                    borderRadius: 10, padding: '10px 14px', marginBottom: 14,
                  }}>
                    <span style={{ fontFamily: 'var(--font-display)', fontSize: 13, fontWeight: 700, color: 'var(--accent-gold)' }}>Overall Rating</span>
                    <span style={{ color: 'var(--accent-gold)', fontSize: 18 }}>{stars(f.ratings.overall)}</span>
                    <span style={{ fontWeight: 700, color: 'var(--accent-gold)', marginLeft: 'auto' }}>{f.ratings.overall}/5</span>
                  </div>

                  {/* Text */}
                  <div style={{
                    fontSize: 14,
                    color: 'var(--text-secondary)',
                    lineHeight: 1.6,
                    fontStyle: 'italic',
                    background: 'var(--bg-secondary)',
                    padding: '12px 16px',
                    borderRadius: 8,
                    borderLeft: '3px solid var(--border-light)',
                  }}>
                    "{f.textFeedback}"
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
