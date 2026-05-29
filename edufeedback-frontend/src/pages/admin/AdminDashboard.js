import React from 'react';
import { useData } from '../../context/DataContext';
import { useAuth } from '../../context/AuthContext';
import {
  RadarChart, PolarGrid, PolarAngleAxis, Radar, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, Tooltip, PieChart, Pie, Cell,
} from 'recharts';

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;
  return (
    <div style={{
      background: 'var(--bg-card)', border: '1px solid var(--border-light)',
      borderRadius: 10, padding: '10px 14px', fontSize: 13,
    }}>
      <div style={{ color: 'var(--text-secondary)', marginBottom: 4 }}>{label}</div>
      {payload.map(p => (
        <div key={p.name} style={{ color: p.color || 'var(--accent-gold)', fontWeight: 600 }}>
          {p.name}: {p.value}
        </div>
      ))}
    </div>
  );
};

// ── Safe field readers — handle both API (snake_case) and old mock (camelCase) ──
const getOverall    = (f) => f.rating_overall    ?? f.ratings?.overall    ?? 0;
const getSentiment  = (f) => f.sentiment         ?? 'neutral';
const getStudentName = (f) => f.student_name     ?? f.studentName         ?? 'Student';
const getCourseId   = (f) => f.course_id         ?? f.courseId            ?? '';
const getTextFeedback = (f) => f.text_feedback   ?? f.textFeedback        ?? '';
const getSubmittedAt  = (f) => f.submitted_at    ?? f.submittedAt         ?? '';
const getRecommend  = (f) => f.would_recommend   ?? f.wouldRecommend      ?? false;
const getSummary    = (f) => f.summary           ?? '';

export default function AdminDashboard({ onNavigate }) {
  const { courses, feedback, getCourseStats } = useData();
  const { user } = useAuth();

  const stats = {
    totalCourses:  courses.length,
    activeCourses: courses.filter(c => c.active).length,
    totalFeedback: feedback.length,
    avgRating: feedback.length > 0
      ? (feedback.reduce((s, f) => s + getOverall(f), 0) / feedback.length).toFixed(1)
      : 0,
    positiveCount: feedback.filter(f => getSentiment(f) === 'positive').length,
  };

  // Bar chart — avg rating per course
  const courseRatingData = courses.map(c => {
    const s = getCourseStats(c.id);
    return { name: c.code, rating: s ? parseFloat(s.avgOverall) : 0, feedback: s ? s.count : 0 };
  }).filter(d => d.feedback > 0);

  // Sentiment pie
  const totalSentiment = {
    positive: feedback.filter(f => getSentiment(f) === 'positive').length,
    neutral:  feedback.filter(f => getSentiment(f) === 'neutral').length,
    negative: feedback.filter(f => getSentiment(f) === 'negative').length,
  };
  const pieData = [
    { name: 'Positive', value: totalSentiment.positive, color: '#38d9c0' },
    { name: 'Neutral',  value: totalSentiment.neutral,  color: '#f5c842' },
    { name: 'Negative', value: totalSentiment.negative, color: '#ff6b6b' },
  ].filter(d => d.value > 0);

  // Radar — first course with feedback
  const firstCourseWithFeedback = courses.find(c => getCourseStats(c.id));
  const radarData = firstCourseWithFeedback ? (() => {
    const s = getCourseStats(firstCourseWithFeedback.id);
    return [
      { subject: 'Content',    A: parseFloat(s.avgContent) },
      { subject: 'Instructor', A: parseFloat(s.avgInstructor) },
      { subject: 'Resources',  A: parseFloat(s.avgResources) },
      { subject: 'Difficulty', A: parseFloat(s.avgDifficulty) },
      { subject: 'Overall',    A: parseFloat(s.avgOverall) },
    ];
  })() : [];

  // Recent feedback (newest first)
  const recentFeedback = [...feedback]
    .sort((a, b) => new Date(getSubmittedAt(b)) - new Date(getSubmittedAt(a)))
    .slice(0, 4);

  return (
    <div className="page-inner animate-fadeInUp">
      <div className="page-header">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div>
            <h1 className="page-title">
              Welcome back,{' '}
              <span style={{ color: 'var(--accent-gold)' }}>
                {user?.name?.split(' ')[0]}
              </span>{' '}
              👋
            </h1>
            <p className="page-subtitle">
              Here's what's happening across your platform today.
            </p>
          </div>
          <button className="btn btn-primary" onClick={() => onNavigate('courses')}>
            + New Course
          </button>
        </div>
      </div>

      {/* ── KPI Stats ─────────────────────────────────────────────────────── */}
      <div className="stats-grid">
        {[
          { label: 'Total Courses',  value: stats.totalCourses,  sub: `${stats.activeCourses} active`,     color: 'var(--accent-gold)' },
          { label: 'Total Feedback', value: stats.totalFeedback, sub: 'submissions received',               color: 'var(--accent-teal)' },
          { label: 'Avg Rating',     value: `${stats.avgRating}★`, sub: 'across all courses',              color: 'var(--accent-purple)' },
          { label: 'Positive Rate',  value: stats.totalFeedback > 0
              ? `${Math.round((stats.positiveCount / stats.totalFeedback) * 100)}%`
              : '—',
            sub: 'DistilBERT sentiment', color: '#38d9c0' },
        ].map(s => (
          <div key={s.label} className="stat-card card-glow-gold"
            style={{ borderLeft: `3px solid ${s.color}` }}>
            <div className="stat-label">{s.label}</div>
            <div className="stat-value" style={{ color: s.color }}>{s.value}</div>
            <div className="stat-sub">{s.sub}</div>
          </div>
        ))}
      </div>

      {/* ── Charts row ────────────────────────────────────────────────────── */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20, marginBottom: 28 }}>

        {/* Bar chart */}
        <div className="card">
          <div style={{ fontFamily: 'var(--font-display)', fontWeight: 700, marginBottom: 20, fontSize: 16 }}>
            Course Ratings Overview
          </div>
          {courseRatingData.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={courseRatingData} margin={{ left: -20, right: 10 }}>
                <XAxis dataKey="name" tick={{ fill: 'var(--text-muted)', fontSize: 12 }} axisLine={false} tickLine={false} />
                <YAxis domain={[0, 5]} tick={{ fill: 'var(--text-muted)', fontSize: 11 }} axisLine={false} tickLine={false} />
                <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(245,200,66,0.05)' }} />
                <Bar dataKey="rating" fill="var(--accent-gold)" radius={[4, 4, 0, 0]} name="Avg Rating" />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="empty-state" style={{ padding: 30 }}>
              <div className="empty-desc">No feedback data yet</div>
            </div>
          )}
        </div>

        {/* Sentiment Pie */}
        <div className="card">
          <div style={{ fontFamily: 'var(--font-display)', fontWeight: 700, marginBottom: 20, fontSize: 16 }}>
            DistilBERT Sentiment Distribution
          </div>
          {pieData.length > 0 ? (
            <div style={{ display: 'flex', alignItems: 'center', gap: 20 }}>
              <ResponsiveContainer width={160} height={160}>
                <PieChart>
                  <Pie data={pieData} cx="50%" cy="50%" innerRadius={45} outerRadius={72}
                    dataKey="value" strokeWidth={2} stroke="var(--bg-card)">
                    {pieData.map((entry, i) => <Cell key={i} fill={entry.color} />)}
                  </Pie>
                </PieChart>
              </ResponsiveContainer>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {pieData.map(d => (
                  <div key={d.name} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <div style={{ width: 10, height: 10, borderRadius: 2, background: d.color, flexShrink: 0 }} />
                    <span style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{d.name}</span>
                    <span style={{ fontSize: 13, fontWeight: 700, color: 'var(--text-primary)', marginLeft: 'auto' }}>{d.value}</span>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="empty-state" style={{ padding: 30 }}>
              <div className="empty-desc">No sentiment data yet</div>
            </div>
          )}
        </div>
      </div>

      {/* ── Radar + Recent Feedback ───────────────────────────────────────── */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.6fr', gap: 20 }}>

        {/* Radar chart */}
        <div className="card">
          <div style={{ fontFamily: 'var(--font-display)', fontWeight: 700, marginBottom: 4, fontSize: 16 }}>
            Quality Dimensions
          </div>
          <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 16 }}>
            {firstCourseWithFeedback?.title || 'Top course'}
          </div>
          {radarData.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <RadarChart data={radarData}>
                <PolarGrid stroke="var(--border)" />
                <PolarAngleAxis dataKey="subject" tick={{ fill: 'var(--text-secondary)', fontSize: 11 }} />
                <Radar name="Score" dataKey="A" stroke="var(--accent-gold)"
                  fill="var(--accent-gold)" fillOpacity={0.15} strokeWidth={2} />
              </RadarChart>
            </ResponsiveContainer>
          ) : (
            <div className="empty-state" style={{ padding: 30 }}>
              <div className="empty-desc">No data yet</div>
            </div>
          )}
        </div>

        {/* Recent Feedback */}
        <div className="card">
          <div style={{
            fontFamily: 'var(--font-display)', fontWeight: 700, marginBottom: 20,
            fontSize: 16, display: 'flex', justifyContent: 'space-between', alignItems: 'center',
          }}>
            Recent Feedback
            <button className="btn btn-secondary btn-sm" onClick={() => onNavigate('feedbackList')}>
              View All
            </button>
          </div>

          {recentFeedback.length > 0 ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              {recentFeedback.map((f, idx) => {
                const course    = courses.find(c => c.id === getCourseId(f));
                const overall   = getOverall(f);
                const sentiment = getSentiment(f);
                const summary   = getSummary(f);

                return (
                  <div key={f.id || idx} style={{
                    background: 'var(--bg-secondary)', borderRadius: 10,
                    padding: 14, border: '1px solid var(--border)',
                  }}>
                    <div style={{
                      display: 'flex', justifyContent: 'space-between',
                      alignItems: 'flex-start', marginBottom: 6,
                    }}>
                      <div>
                        <span style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-primary)' }}>
                          {getStudentName(f)}
                        </span>
                        <span style={{ fontSize: 12, color: 'var(--text-muted)', marginLeft: 8 }}>
                          → {course?.code ?? 'Course'}
                        </span>
                      </div>
                      <span className={`badge badge-${
                        sentiment === 'positive' ? 'teal' :
                        sentiment === 'neutral'  ? 'gold' : 'coral'
                      }`} style={{ fontSize: 10 }}>
                        {sentiment}
                      </span>
                    </div>

                    {/* Show T5 summary if available, else show raw text */}
                    <p style={{
                      fontSize: 12, color: 'var(--text-secondary)', lineHeight: 1.5,
                      display: '-webkit-box', WebkitLineClamp: 2,
                      WebkitBoxOrient: 'vertical', overflow: 'hidden',
                    }}>
                      {summary || getTextFeedback(f)}
                    </p>

                    <div style={{ display: 'flex', alignItems: 'center', gap: 4, marginTop: 8 }}>
                      {[...Array(5)].map((_, i) => (
                        <span key={i} style={{
                          color: i < overall ? 'var(--accent-gold)' : 'var(--border-light)',
                          fontSize: 12,
                        }}>★</span>
                      ))}
                      <span style={{ fontSize: 11, color: 'var(--text-muted)', marginLeft: 4 }}>
                        {overall}/5
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="empty-state">
              <div className="empty-desc">No feedback yet</div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
