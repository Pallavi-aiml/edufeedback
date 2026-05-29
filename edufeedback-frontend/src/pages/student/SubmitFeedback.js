import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useData } from '../../context/DataContext';
import { useToast } from '../../hooks/useToast';
import Toast from '../../components/Toast';

function StarRating({ value, onChange, label }) {
  const [hover, setHover] = useState(0);
  return (
    <div>
      <div style={{
        fontSize: 12, color: 'var(--text-muted)', marginBottom: 6,
        fontFamily: 'var(--font-display)', fontWeight: 600,
        textTransform: 'uppercase', letterSpacing: '0.07em',
      }}>
        {label}
      </div>
      <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
        {[1, 2, 3, 4, 5].map(star => (
          <span
            key={star}
            onClick={() => onChange(star)}
            onMouseEnter={() => setHover(star)}
            onMouseLeave={() => setHover(0)}
            style={{
              fontSize: 28, cursor: 'pointer', transition: 'all 0.15s',
              color: star <= (hover || value) ? 'var(--accent-gold)' : 'var(--border-light)',
              transform: star <= (hover || value) ? 'scale(1.15)' : 'scale(1)',
              lineHeight: 1,
            }}
          >★</span>
        ))}
        {value > 0 && (
          <span style={{ fontSize: 13, color: 'var(--text-muted)', marginLeft: 4 }}>
            {['', 'Poor', 'Fair', 'Good', 'Very Good', 'Excellent'][value]}
          </span>
        )}
      </div>
    </div>
  );
}

export default function SubmitFeedback() {
  const { user }    = useAuth();
  const { courses, hasSubmittedFeedback, submitFeedback } = useData();
  const { toast, showToast } = useToast();

  // Only active courses not yet submitted
  const availableCourses = courses.filter(c =>
    c.active && !hasSubmittedFeedback(c.id)
  );

  // ── FIX: initialize selectedCourseId properly ─────────────────────────────
  // Don't use '' as default — use the actual first course id
  const [selectedCourseId, setSelectedCourseId] = useState(null);

  // When availableCourses loads (async), set the first course
  useEffect(() => {
    if (availableCourses.length > 0 && !selectedCourseId) {
      setSelectedCourseId(availableCourses[0].id);
    }
  }, [availableCourses]);

  const [ratings, setRatings] = useState({
    rating_content:    0,
    rating_instructor: 0,
    rating_difficulty: 0,
    rating_resources:  0,
    rating_overall:    0,
  });

  const [textFeedback,   setTextFeedback]   = useState('');
  const [wouldRecommend, setWouldRecommend] = useState(null);
  const [submitted,      setSubmitted]      = useState(false);
  const [loading,        setLoading]        = useState(false);
  const [error,          setError]          = useState('');

  const course    = courses.find(c => c.id === selectedCourseId);
  const allRated  = Object.values(ratings).every(r => r > 0);
  const canSubmit = allRated && textFeedback.trim().length >= 10 && wouldRecommend !== null && selectedCourseId;

  const handleCourseChange = (e) => {
    const val = e.target.value;
    if (val) setSelectedCourseId(val);
  };

  const handleSubmit = async () => {
    if (!canSubmit) return;

    // ── GUARD: never send empty course_id ─────────────────────────────────
    if (!selectedCourseId || selectedCourseId === '') {
      setError('Please select a course before submitting.');
      return;
    }

    setLoading(true);
    setError('');
    try {
      await submitFeedback({
        course_id:         selectedCourseId,        // ← guaranteed non-empty
        rating_content:    ratings.rating_content,
        rating_instructor: ratings.rating_instructor,
        rating_resources:  ratings.rating_resources,
        rating_difficulty: ratings.rating_difficulty,
        rating_overall:    ratings.rating_overall,
        text_feedback:     textFeedback.trim(),
        would_recommend:   wouldRecommend,
      });
      setSubmitted(true);
      showToast('Feedback submitted! DistilBERT is analyzing your response 🤖');
    } catch (err) {
      setError(err.message || 'Submission failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    const remaining = courses.filter(c => c.active && !hasSubmittedFeedback(c.id));
    const nextId    = remaining[0]?.id || null;
    setSelectedCourseId(nextId);
    setRatings({
      rating_content:    0,
      rating_instructor: 0,
      rating_difficulty: 0,
      rating_resources:  0,
      rating_overall:    0,
    });
    setTextFeedback('');
    setWouldRecommend(null);
    setSubmitted(false);
    setError('');
  };

  // ── All courses submitted ──────────────────────────────────────────────────
  if (availableCourses.length === 0 && !submitted) {
    return (
      <div className="page-inner animate-fadeInUp">
        <Toast toast={toast} />
        <div className="page-header">
          <h1 className="page-title">Submit Feedback</h1>
        </div>
        <div className="card">
          <div className="empty-state">
            <div className="empty-icon">✅</div>
            <div className="empty-title">All feedback submitted!</div>
            <div className="empty-desc">You have completed feedback for all available courses.</div>
          </div>
        </div>
      </div>
    );
  }

  // ── Success screen ─────────────────────────────────────────────────────────
  if (submitted) {
    const remaining = courses.filter(c => c.active && !hasSubmittedFeedback(c.id));
    return (
      <div className="page-inner animate-fadeInUp">
        <Toast toast={toast} />
        <div style={{ textAlign: 'center', padding: '60px 40px' }}>
          <div style={{ fontSize: 64, marginBottom: 20, animation: 'float 3s ease-in-out infinite' }}>🎉</div>
          <h2 style={{ fontFamily: 'var(--font-display)', fontSize: 28, fontWeight: 800, color: 'var(--accent-teal)', marginBottom: 12 }}>
            Thank you for your feedback!
          </h2>
          <p style={{ color: 'var(--text-secondary)', fontSize: 15, maxWidth: 420, margin: '0 auto 8px' }}>
            Your response is being analyzed by DistilBERT for sentiment and BART for summarization.
          </p>
          <p style={{ color: 'var(--text-muted)', fontSize: 13, marginBottom: 32 }}>
            Results appear in the Admin Analytics dashboard.
          </p>
          {remaining.length > 0 && (
            <button className="btn btn-teal btn-lg" onClick={handleReset}>
              Submit More Feedback →
            </button>
          )}
        </div>
      </div>
    );
  }

  // ── Main form ──────────────────────────────────────────────────────────────
  return (
    <div className="page-inner animate-fadeInUp">
      <Toast toast={toast} />
      <div className="page-header">
        <h1 className="page-title">Submit Feedback</h1>
        <p className="page-subtitle">
          Analyzed by DistilBERT (sentiment) + BART (summary)
        </p>
      </div>

      <div style={{ maxWidth: 680 }}>

        {/* Error */}
        {error && (
          <div style={{
            background: 'rgba(255,107,107,0.1)', border: '1px solid rgba(255,107,107,0.3)',
            borderRadius: 10, padding: '12px 16px',
            fontSize: 13, color: 'var(--accent-coral)', marginBottom: 20,
          }}>
            ⚠️ {error}
          </div>
        )}

        {/* Course selector */}
        <div className="card" style={{ marginBottom: 20, borderColor: 'rgba(56,217,192,0.2)' }}>
          <div className="input-group">
            <label className="input-label">Select Course</label>
            <select
              className="input-field"
              value={selectedCourseId || ''}
              onChange={handleCourseChange}
            >
              {/* ── FIX: no empty option, always show real courses ───────── */}
              {availableCourses.map(c => (
                <option key={c.id} value={c.id}>
                  {c.code} — {c.title}
                </option>
              ))}
            </select>
          </div>
          {course && (
            <div style={{ marginTop: 14, padding: '12px 16px', background: 'var(--bg-secondary)', borderRadius: 10, border: '1px solid var(--border)' }}>
              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                <span className="badge badge-teal">{course.category}</span>
                <span style={{ fontSize: 13, color: 'var(--text-secondary)' }}>👨‍🏫 {course.instructor}</span>
                <span style={{ fontSize: 13, color: 'var(--text-secondary)' }}>📖 {course.credits} credits</span>
              </div>
            </div>
          )}
          {/* ── FIX: show warning if no course selected ─────────────────── */}
          {!selectedCourseId && availableCourses.length > 0 && (
            <div style={{ marginTop: 10, fontSize: 12, color: 'var(--accent-coral)' }}>
              ⚠️ Please select a course above
            </div>
          )}
        </div>

        {/* Star ratings */}
        <div className="card" style={{ marginBottom: 20 }}>
          <div className="feedback-section-title">Rate Each Dimension</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 22 }}>
            <StarRating label="📚 Course Content Quality"          value={ratings.rating_content}    onChange={v => setRatings(r => ({ ...r, rating_content: v }))}    />
            <StarRating label="👨‍🏫 Instructor Effectiveness"      value={ratings.rating_instructor} onChange={v => setRatings(r => ({ ...r, rating_instructor: v }))} />
            <StarRating label="📂 Course Resources & Materials"    value={ratings.rating_resources}  onChange={v => setRatings(r => ({ ...r, rating_resources: v }))}  />
            <StarRating label="⚡ Difficulty (1=too easy, 5=too hard)" value={ratings.rating_difficulty} onChange={v => setRatings(r => ({ ...r, rating_difficulty: v }))} />
            <StarRating label="⭐ Overall Satisfaction"             value={ratings.rating_overall}   onChange={v => setRatings(r => ({ ...r, rating_overall: v }))}   />
          </div>
        </div>

        {/* Text feedback */}
        <div className="card" style={{ marginBottom: 20 }}>
          <div className="feedback-section-title">Detailed Feedback</div>
          <div className="input-group">
            <label className="input-label">Share your experience (min. 10 characters)</label>
            <textarea
              className="input-field"
              placeholder="What did you enjoy? What could be improved? Any suggestions?"
              value={textFeedback}
              onChange={e => setTextFeedback(e.target.value)}
              style={{ minHeight: 130 }}
            />
            <div style={{ fontSize: 12, textAlign: 'right', marginTop: 4, color: textFeedback.length >= 10 ? 'var(--accent-teal)' : 'var(--text-muted)' }}>
              {textFeedback.length} chars {textFeedback.length < 10 ? `(${10 - textFeedback.length} more needed)` : '✓'}
            </div>
          </div>
        </div>

        {/* Recommend toggle */}
        <div className="card" style={{ marginBottom: 24 }}>
          <div className="feedback-section-title">Recommendation</div>
          <div style={{ fontFamily: 'var(--font-display)', fontSize: 14, color: 'var(--text-secondary)', marginBottom: 14 }}>
            Would you recommend this course to other students?
          </div>
          <div style={{ display: 'flex', gap: 12 }}>
            {[
              { val: true,  label: '👍 Yes, I recommend it', color: 'var(--accent-teal)',  bg: 'var(--accent-teal-dim)',    border: 'rgba(56,217,192,0.3)'  },
              { val: false, label: '👎 No, I would not',     color: 'var(--accent-coral)', bg: 'rgba(255,107,107,0.1)',    border: 'rgba(255,107,107,0.3)' },
            ].map(opt => (
              <button
                key={String(opt.val)}
                className="btn"
                onClick={() => setWouldRecommend(opt.val)}
                style={{
                  flex: 1, justifyContent: 'center', padding: '12px',
                  background: wouldRecommend === opt.val ? opt.bg    : 'var(--bg-secondary)',
                  color:      wouldRecommend === opt.val ? opt.color : 'var(--text-secondary)',
                  border: `1px solid ${wouldRecommend === opt.val ? opt.border : 'var(--border)'}`,
                }}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        {/* Submit button */}
        <button
          className="btn btn-teal btn-lg w-full"
          onClick={handleSubmit}
          disabled={!canSubmit || loading}
          style={{ justifyContent: 'center' }}
        >
          {loading ? (
            <><div className="spinner" style={{ borderTopColor: '#0a0a0f' }} /> Submitting...</>
          ) : canSubmit ? (
            '→ Submit Feedback'
          ) : (
            'Complete all fields to submit'
          )}
        </button>

        {/* Validation hints */}
        {!canSubmit && (
          <div style={{ marginTop: 12, fontSize: 13, color: 'var(--text-muted)', textAlign: 'center' }}>
            {!selectedCourseId          && '⚠ Select a course  ·  '}
            {!allRated                  && '⚠ Rate all 5 dimensions  ·  '}
            {textFeedback.length < 10   && '✏ Write detailed feedback  ·  '}
            {wouldRecommend === null     && '👍 Choose a recommendation'}
          </div>
        )}

      </div>
    </div>
  );
}
