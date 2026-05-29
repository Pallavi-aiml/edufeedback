import React, { useState } from 'react';
import { useData } from '../../context/DataContext';

export default function AdminFeedbackList() {
  const { feedback, courses } = useData();
  const [filter, setFilter]             = useState('all');
  const [selectedCourse, setSelectedCourse] = useState('all');

  const filtered = feedback.filter(f => {
    const sentimentOk   = filter === 'all' || f.sentiment === filter;
    const courseOk      = selectedCourse === 'all' ||
                          f.course_id === selectedCourse ||
                          f.courseId  === selectedCourse;
    return sentimentOk && courseOk;
  });

  const sorted = [...filtered].sort((a, b) =>
    new Date(b.submitted_at || b.submittedAt) - new Date(a.submitted_at || a.submittedAt)
  );

  const stars = (n) => '★'.repeat(Math.round(n)) + '☆'.repeat(5 - Math.round(n));

  // Helper to read either API format (snake_case) or old mock format (camelCase)
  const getRating = (f, key) =>
    f[`rating_${key}`] ?? f.ratings?.[key] ?? 0;

  const getRecommend = (f) =>
    f.would_recommend ?? f.wouldRecommend ?? false;

  const getText = (f) =>
    f.text_feedback ?? f.textFeedback ?? '';

  const getCourseId = (f) =>
    f.course_id ?? f.courseId ?? '';

  const getDate = (f) => {
    const raw = f.submitted_at ?? f.submittedAt ?? '';
    return raw ? new Date(raw).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '';
  };

  // Sentiment model label
  const getModelLabel = (f) => {
    const model = f.sentiment_model || '';
    if (model.includes('distilbert')) return '🤖 DistilBERT';
    if (model.includes('finetuned'))  return '🤖 DistilBERT';
    if (model.includes('fallback'))   return '⭐ Rating';
    if (model.includes('pending'))    return '⏳ Pending';
    return model ? `⚡ ${model}` : '';
  };

  return (
    <div className="page-inner animate-fadeInUp">
      <div className="page-header">
        <h1 className="page-title">All Feedback</h1>
        <p className="page-subtitle">{feedback.length} total submissions</p>
      </div>

      {/* Filters */}
      <div style={{ display: 'flex', gap: 10, marginBottom: 24, flexWrap: 'wrap', alignItems: 'center' }}>
        <select
          className="input-field"
          style={{ maxWidth: 260 }}
          value={selectedCourse}
          onChange={e => setSelectedCourse(e.target.value)}
        >
          <option value="all">All Courses</option>
          {courses.map(c => <option key={c.id} value={c.id}>{c.code} — {c.title}</option>)}
        </select>
        <div style={{ display: 'flex', gap: 6 }}>
          {['all', 'positive', 'neutral', 'negative'].map(f => (
            <button key={f} className={`btn btn-sm ${filter === f ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setFilter(f)} style={{ textTransform: 'capitalize' }}>
              {f}
            </button>
          ))}
        </div>
      </div>

      {sorted.length === 0 ? (
        <div className="card">
          <div className="empty-state">
            <div className="empty-icon">💬</div>
            <div className="empty-title">No feedback found</div>
            <div className="empty-desc">Adjust filters or wait for submissions.</div>
          </div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {sorted.map((f, idx) => {
            const course = courses.find(c => c.id === getCourseId(f));
            const overall = getRating(f, 'overall');
            const modelLabel = getModelLabel(f);

            return (
              <div key={f.id || idx} className="card card-glow-gold" style={{ display: 'flex', gap: 20 }}>
                <div style={{
                  width: 4, borderRadius: 2, flexShrink: 0,
                  background: f.sentiment === 'positive' ? 'var(--accent-teal)' :
                               f.sentiment === 'negative' ? 'var(--accent-coral)' : 'var(--accent-gold)',
                }} />
                <div style={{ flex: 1 }}>
                  {/* Header */}
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 10, flexWrap: 'wrap', gap: 8 }}>
                    <div>
                      <div style={{ fontWeight: 700, color: 'var(--text-primary)', fontFamily: 'var(--font-display)' }}>
                        {f.student_name ?? f.studentName}
                      </div>
                      <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 2 }}>
                        {course?.code} · {course?.title} · {getDate(f)}
                      </div>
                    </div>
                    <div style={{ display: 'flex', gap: 6, alignItems: 'center', flexWrap: 'wrap' }}>
                      <span className={`badge badge-${f.sentiment === 'positive' ? 'teal' : f.sentiment === 'neutral' ? 'gold' : 'coral'}`}>
                        {f.sentiment}
                      </span>
                      {getRecommend(f) && <span className="badge badge-purple">👍 Recommends</span>}
                      {modelLabel && (
                        <span style={{ fontSize: 10, color: 'var(--text-muted)', fontFamily: 'var(--font-display)', fontWeight: 600 }}>
                          {modelLabel}
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Rating dims */}
                  <div style={{ display: 'flex', gap: 16, marginBottom: 10, flexWrap: 'wrap' }}>
                    {[['Content', 'content'], ['Instructor', 'instructor'], ['Resources', 'resources'], ['Difficulty', 'difficulty']].map(([lbl, key]) => (
                      <div key={key} style={{ fontSize: 12 }}>
                        <span style={{ color: 'var(--text-muted)' }}>{lbl}: </span>
                        <span style={{ color: 'var(--accent-gold)', fontWeight: 600 }}>{getRating(f, key)}/5</span>
                      </div>
                    ))}
                    <div style={{ fontSize: 12 }}>
                      <span style={{ color: 'var(--text-muted)' }}>Overall: </span>
                      <span style={{ color: 'var(--accent-gold)', fontWeight: 700 }}>
                        {stars(overall)} {overall}/5
                      </span>
                    </div>
                    {f.sentiment_confidence > 0 && (
                      <div style={{ fontSize: 12 }}>
                        <span style={{ color: 'var(--text-muted)' }}>Confidence: </span>
                        <span style={{ color: 'var(--accent-teal)', fontWeight: 600 }}>
                          {(f.sentiment_confidence * 100).toFixed(0)}%
                        </span>
                      </div>
                    )}
                  </div>

                  {/* Text feedback */}
                  <p style={{ fontSize: 14, color: 'var(--text-secondary)', lineHeight: 1.6, fontStyle: 'italic',
                    background: 'var(--bg-secondary)', padding: '12px 14px', borderRadius: 8,
                    borderLeft: '3px solid var(--border-light)', marginBottom: f.summary ? 10 : 0 }}>
                    "{getText(f)}"
                  </p>

                  {/* T5 Summary (if available) */}
                  {f.summary && (
                    <div style={{ marginTop: 8, padding: '10px 14px', background: 'rgba(167,139,250,0.08)',
                      borderRadius: 8, border: '1px solid rgba(167,139,250,0.2)' }}>
                      <div style={{ fontSize: 11, fontWeight: 700, color: 'var(--accent-purple)', marginBottom: 4, fontFamily: 'var(--font-display)', letterSpacing: '0.06em' }}>
                        SUMMARY
                      </div>
                      <p style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                        {f.summary}
                      </p>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
