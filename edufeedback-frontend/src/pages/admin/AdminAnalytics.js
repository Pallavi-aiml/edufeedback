import React, { useState } from 'react';
import { useData } from '../../context/DataContext';
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  RadarChart, PolarGrid, PolarAngleAxis, Radar,
  PieChart, Pie, Cell,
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
          {p.name}: {typeof p.value === 'number' ? p.value.toFixed(2) : p.value}
        </div>
      ))}
    </div>
  );
};

function ModelBadge({ label, color }) {
  return (
    <span style={{
      background: `${color}18`, color,
      border: `1px solid ${color}40`,
      borderRadius: 100, fontSize: 11, fontWeight: 700,
      padding: '3px 10px', fontFamily: 'var(--font-display)',
      letterSpacing: '0.06em', textTransform: 'uppercase',
    }}>{label}</span>
  );
}

// ── Loading skeleton card ─────────────────────────────────────────────────────
function SkeletonCard({ height = 120 }) {
  return (
    <div style={{
      background: 'var(--bg-card)', border: '1px solid var(--border)',
      borderRadius: 16, height,
      background: 'linear-gradient(90deg, var(--bg-card) 25%, var(--bg-card-hover) 50%, var(--bg-card) 75%)',
      backgroundSize: '200% 100%',
      animation: 'shimmer 1.5s infinite',
    }} />
  );
}

// ── Topic keyword chip ────────────────────────────────────────────────────────
function KeywordChip({ word }) {
  return (
    <span style={{
      display: 'inline-flex', alignItems: 'center',
      background: 'var(--accent-gold-dim)',
      color: 'var(--accent-gold)',
      border: '1px solid rgba(245,200,66,0.25)',
      borderRadius: 100, fontSize: 11, fontWeight: 600,
      padding: '3px 10px', fontFamily: 'var(--font-display)',
      letterSpacing: '0.04em',
    }}>{word}</span>
  );
}

export default function AdminAnalytics() {
  const {
    courses, feedback, analytics, analyticsLoading,
    getCourseStats, loadAnalytics,
  } = useData();

  const [selectedCourseId, setSelectedCourseId] = useState(null);
  const [refreshing, setRefreshing]             = useState(false);

  const coursesWithFeedback = courses.filter(c => getCourseStats(c.id));

  // Use selected course or default to first with feedback
  const displayCourse = selectedCourseId
    ? courses.find(c => c.id === selectedCourseId)
    : coursesWithFeedback[0];

  const stats = displayCourse ? getCourseStats(displayCourse.id) : null;

  // ── Get ML results for currently selected course ──────────────────────────
  // ml_course_results is keyed by course_id (MongoDB ObjectId string)
  const mlCourseData = displayCourse && analytics?.ml_course_results
    ? analytics.ml_course_results[displayCourse.id]
    : null;

  // Debug: log what we have
  React.useEffect(() => {
    if (analytics) {
      console.log('Analytics state:', analytics);
      console.log('ml_course_results keys:', Object.keys(analytics.ml_course_results || {}));
      console.log('Current course id:', displayCourse?.id);
      console.log('mlCourseData:', mlCourseData);
    }
  }, [analytics, displayCourse]);

  const handleRefresh = async () => {
    setRefreshing(true);
    await loadAnalytics();
    setRefreshing(false);
  };

  // ── Chart data ────────────────────────────────────────────────────────────
  const radarData = stats ? [
    { subject: 'Content',    A: parseFloat(stats.avgContent) },
    { subject: 'Instructor', A: parseFloat(stats.avgInstructor) },
    { subject: 'Resources',  A: parseFloat(stats.avgResources) },
    { subject: 'Difficulty', A: parseFloat(stats.avgDifficulty) },
    { subject: 'Overall',    A: parseFloat(stats.avgOverall) },
  ] : [];

  const comparisonData = coursesWithFeedback.map(c => {
    const s = getCourseStats(c.id);
    return {
      name:       c.code,
      Content:    parseFloat(s.avgContent),
      Instructor: parseFloat(s.avgInstructor),
      Resources:  parseFloat(s.avgResources),
      Overall:    parseFloat(s.avgOverall),
    };
  });

  // ── FIX: Sentiment pie built from local getCourseStats() for the selected
  // course — NOT from analytics.course_stats which is a stale backend cache
  // summed across ALL courses from the last ML run.
  // stats.sentimentBreakdown is computed from the live feedback[] array in
  // DataContext, so it always reflects exactly the feedback in MongoDB right now.
  const sentimentPie = stats ? [
    { name: 'Positive', value: stats.sentimentBreakdown.positive, color: '#38d9c0' },
    { name: 'Neutral',  value: stats.sentimentBreakdown.neutral,  color: '#f5c842' },
    { name: 'Negative', value: stats.sentimentBreakdown.negative, color: '#ff6b6b' },
  ].filter(d => d.value > 0) : [];

  // ── Empty state ───────────────────────────────────────────────────────────
  if (coursesWithFeedback.length === 0) {
    return (
      <div className="page-inner animate-fadeInUp">
        <div className="page-header">
          <h1 className="page-title">Feedback Analytics</h1>
          <p className="page-subtitle">DistilBERT · BERTopic · distilbart-cnn-12-6</p>
        </div>
        <div className="card">
          <div className="empty-state">
            <div className="empty-icon">📊</div>
            <div className="empty-title">No feedback data yet</div>
            <div className="empty-desc">
              Analytics and topic extraction appear once students submit feedback.
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="page-inner animate-fadeInUp">

      {/* ── Page header ──────────────────────────────────────────────────── */}
      <div className="page-header">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
          <div>
            <h1 className="page-title">Feedback Analytics</h1>
            <div style={{ display: 'flex', gap: 8, marginTop: 8, flexWrap: 'wrap' }}>
              <ModelBadge label="DistilBERT Sentiment"    color="var(--accent-teal)"   />
              <ModelBadge label="BERTopic Themes"         color="var(--accent-gold)"   />
              <ModelBadge label="distilbart-cnn-12-6"     color="var(--accent-purple)" />
            </div>
          </div>
          <button
            className="btn btn-secondary btn-sm"
            onClick={handleRefresh}
            disabled={refreshing || analyticsLoading}
            style={{ minWidth: 160 }}
          >
            {refreshing || analyticsLoading
              ? <><div className="spinner" style={{ width: 14, height: 14, borderWidth: 2, borderTopColor: 'var(--accent-gold)' }} /> Running ML Analysis...</>
              : '↻ Refresh ML Analysis'
            }
          </button>
        </div>
      </div>

      {/* ── AI Insights cards ────────────────────────────────────────────── */}
      {analyticsLoading && !analytics && (
        <div style={{ marginBottom: 28 }}>
          <div style={{ fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: 16, marginBottom: 14, color: 'var(--text-secondary)' }}>
            🤖 Running DistilBERT + BERTopic + distilbart-cnn-12-6 analysis...
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 14 }}>
            {[1, 2, 3].map(i => <SkeletonCard key={i} height={100} />)}
          </div>
        </div>
      )}

      {analytics?.insights?.length > 0 && (
        <div style={{ marginBottom: 28 }}>
          <div style={{
            fontFamily: 'var(--font-display)', fontWeight: 700,
            fontSize: 16, marginBottom: 14,
            display: 'flex', alignItems: 'center', gap: 8,
          }}>
            <span style={{
              background: 'var(--accent-gold-dim)', color: 'var(--accent-gold)',
              borderRadius: 8, padding: '3px 10px', fontSize: 11,
              border: '1px solid rgba(245,200,66,0.2)',
            }}>AI INSIGHTS</span>
            Smart Recommendations
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 14 }}>
            {analytics.insights.map((ins, i) => (
              <div key={i} className="card" style={{
                borderLeft: `3px solid ${
                  ins.type === 'positive' ? 'var(--accent-teal)'   :
                  ins.type === 'negative' ? 'var(--accent-coral)'  :
                  ins.type === 'info'     ? 'var(--accent-purple)' :
                                           'var(--accent-gold)'
                }`,
                padding: 18,
              }}>
                <div style={{ display: 'flex', gap: 10, alignItems: 'flex-start' }}>
                  <span style={{ fontSize: 22, flexShrink: 0 }}>{ins.icon}</span>
                  <div>
                    <div style={{
                      fontFamily: 'var(--font-display)', fontWeight: 700,
                      fontSize: 14, marginBottom: 5,
                    }}>{ins.title}</div>
                    <div style={{
                      fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.5,
                    }}>{ins.description}</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── Course selector ───────────────────────────────────────────────── */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 20, flexWrap: 'wrap' }}>
        <label style={{
          fontSize: 13, color: 'var(--text-secondary)',
          fontFamily: 'var(--font-display)', fontWeight: 600,
        }}>
          Analyze Course:
        </label>
        <select
          className="input-field"
          style={{ maxWidth: 360 }}
          value={displayCourse?.id || ''}
          onChange={e => setSelectedCourseId(e.target.value || null)}
        >
          {coursesWithFeedback.map(c => (
            <option key={c.id} value={c.id}>
              {c.code} — {c.title} ({getCourseStats(c.id)?.count} feedback)
            </option>
          ))}
        </select>
        {mlCourseData && (
          <span style={{
            fontSize: 12, color: 'var(--accent-teal)',
            background: 'var(--accent-teal-dim)',
            border: '1px solid rgba(56,217,192,0.2)',
            borderRadius: 100, padding: '4px 12px',
            fontFamily: 'var(--font-display)', fontWeight: 600,
          }}>
            ✓ ML Analysis Ready
          </span>
        )}
        {!mlCourseData && analytics && (
          <span style={{
            fontSize: 12, color: 'var(--text-muted)',
            background: 'var(--bg-card)',
            border: '1px solid var(--border)',
            borderRadius: 100, padding: '4px 12px',
          }}>
            ↻ Click Refresh to run ML analysis
          </span>
        )}
      </div>

      {stats && (
        <>
          {/* ── Course KPI stats ─────────────────────────────────────────── */}
          <div className="stats-grid" style={{ marginBottom: 24 }}>
            {[
              { label: 'Responses',             value: stats.count,                       color: 'var(--accent-teal)'   },
              { label: 'Avg Overall',            value: `${stats.avgOverall}★`,           color: 'var(--accent-gold)'   },
              { label: 'Would Recommend',        value: `${stats.recommendPercent}%`,     color: 'var(--accent-purple)' },
              { label: 'Positive (DistilBERT)', value: stats.sentimentBreakdown.positive, color: '#38d9c0'              },
            ].map(s => (
              <div key={s.label} className="stat-card">
                <div className="stat-label">{s.label}</div>
                <div className="stat-value" style={{ color: s.color, fontSize: 28 }}>{s.value}</div>
              </div>
            ))}
          </div>

          {/* ── Rating dimension progress bars ───────────────────────────── */}
          <div className="card" style={{ marginBottom: 20 }}>
            <div style={{ fontFamily: 'var(--font-display)', fontWeight: 700, marginBottom: 20, fontSize: 16 }}>
              Rating Dimensions — {displayCourse?.title}
            </div>
            {[
              { label: 'Content Quality',      val: stats.avgContent,    color: 'var(--accent-gold)'   },
              { label: 'Instructor Quality',   val: stats.avgInstructor, color: 'var(--accent-teal)'   },
              { label: 'Course Resources',     val: stats.avgResources,  color: 'var(--accent-purple)' },
              { label: 'Difficulty Level',     val: stats.avgDifficulty, color: '#f97316'               },
              { label: 'Overall Satisfaction', val: stats.avgOverall,    color: '#a78bfa'               },
            ].map(d => (
              <div key={d.label} style={{ marginBottom: 16 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
                  <span style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{d.label}</span>
                  <span style={{ fontSize: 13, fontWeight: 700, color: d.color }}>{d.val}/5</span>
                </div>
                <div className="progress-bar">
                  <div className="progress-fill" style={{ width: `${(d.val / 5) * 100}%`, background: d.color }} />
                </div>
              </div>
            ))}
          </div>

          {/* ── BERTopic Topic Extraction ─────────────────────────────────── */}
          {mlCourseData?.topics?.topics?.length > 0 ? (
            <div className="card" style={{ marginBottom: 20, borderColor: 'rgba(245,200,66,0.25)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 20, flexWrap: 'wrap' }}>
                <span style={{ fontSize: 20 }}>🔍</span>
                <span style={{
                  fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: 16,
                }}>BERTopic — Extracted Themes</span>
                <ModelBadge label="Sentence-BERT + UMAP + HDBSCAN" color="var(--accent-gold)" />
                <span style={{ fontSize: 12, color: 'var(--text-muted)', marginLeft: 'auto' }}>
                  {mlCourseData.topics.total_topics} theme(s) · {mlCourseData.topics.outlier_count} unclustered
                </span>
              </div>

              <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))',
                gap: 14,
              }}>
                {mlCourseData.topics.topics.map((topic, i) => (
                  <div key={i} style={{
                    background: 'var(--bg-secondary)',
                    border: '1px solid var(--border)',
                    borderRadius: 12, padding: 16,
                    borderTop: '3px solid var(--accent-gold)',
                  }}>
                    {/* Topic header */}
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
                      <span style={{
                        fontFamily: 'var(--font-display)', fontWeight: 800,
                        fontSize: 13, color: 'var(--accent-gold)',
                      }}>
                        Theme {i + 1}
                      </span>
                      <span style={{
                        fontSize: 11, color: 'var(--text-muted)',
                        background: 'var(--bg-card)',
                        border: '1px solid var(--border)',
                        borderRadius: 100, padding: '2px 8px',
                      }}>
                        {topic.count} review{topic.count !== 1 ? 's' : ''}
                      </span>
                    </div>

                    {/* Topic label */}
                    <div style={{
                      fontSize: 12, color: 'var(--text-secondary)',
                      marginBottom: 10, fontStyle: 'italic',
                    }}>
                      "{topic.label.replace(/_/g, ' ')}"
                    </div>

                    {/* Keywords */}
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5 }}>
                      {topic.keywords.slice(0, 6).map((kw, j) => (
                        <KeywordChip key={j} word={kw} />
                      ))}
                    </div>
                  </div>
                ))}
              </div>

              {/* Topic assignments summary */}
              {mlCourseData.topics.assignments?.length > 0 && (
                <div style={{
                  marginTop: 16, padding: '10px 14px',
                  background: 'var(--bg-card)',
                  borderRadius: 10, border: '1px solid var(--border)',
                  fontSize: 12, color: 'var(--text-muted)',
                }}>
                  <strong style={{ color: 'var(--text-secondary)' }}>Topic Assignments:</strong>{' '}
                  {mlCourseData.topics.assignments.map((tid, idx) => (
                    <span key={idx} style={{
                      display: 'inline-block',
                      background: tid === -1 ? 'var(--border)' : 'var(--accent-gold-dim)',
                      color: tid === -1 ? 'var(--text-muted)' : 'var(--accent-gold)',
                      borderRadius: 4, padding: '1px 6px', margin: '2px',
                      fontSize: 11, fontWeight: 600,
                    }}>
                      F{idx + 1}→T{tid === -1 ? '?' : tid + 1}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ) : (
            // Show placeholder when no topics yet
            <div className="card" style={{
              marginBottom: 20,
              borderColor: 'rgba(245,200,66,0.15)',
              borderStyle: 'dashed',
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '10px 0' }}>
                <span style={{ fontSize: 24 }}>🔍</span>
                <div>
                  <div style={{
                    fontFamily: 'var(--font-display)', fontWeight: 700,
                    fontSize: 15, marginBottom: 4,
                  }}>
                    BERTopic — Key Themes
                  </div>
                  <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>
                    {!analytics
                      ? 'Click "Refresh ML Analysis" to extract topics using BERTopic (Sentence-BERT + HDBSCAN)'
                      : mlCourseData === null
                        ? 'No ML analysis yet for this course — click "↻ Refresh ML Analysis"'
                        : 'Not enough distinct topics found — need more varied feedback'}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* ── distilbart-cnn-12-6 Course Summary ───────────────────────── */}
          {mlCourseData?.summary?.summary ? (
            <div className="card" style={{ marginBottom: 20, borderColor: 'rgba(167,139,250,0.3)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 14, flexWrap: 'wrap' }}>
                <span style={{ fontSize: 20 }}>📝</span>
                <span style={{
                  fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: 16,
                }}>BART Course Summary</span>
                {/* FIX: label updated to match the actual locked model */}
                <ModelBadge label="distilbart-cnn-12-6" color="var(--accent-purple)" />
              </div>

              <p style={{
                fontSize: 14, color: 'var(--text-secondary)',
                lineHeight: 1.8, fontStyle: 'italic',
                borderLeft: '3px solid var(--accent-purple)',
                paddingLeft: 16, margin: 0,
              }}>
                "{mlCourseData.summary.summary}"
              </p>

              {/* Key themes from BART */}
              {mlCourseData.summary.key_themes?.length > 0 && (
                <div style={{ marginTop: 14 }}>
                  <div style={{
                    fontSize: 11, color: 'var(--text-muted)',
                    fontFamily: 'var(--font-display)', fontWeight: 700,
                    textTransform: 'uppercase', letterSpacing: '0.07em',
                    marginBottom: 8,
                  }}>
                    Key Themes Extracted
                  </div>
                  <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                    {mlCourseData.summary.key_themes.map((t, i) => (
                      <span key={i} style={{
                        background: 'rgba(167,139,250,0.1)',
                        color: 'var(--accent-purple)',
                        border: '1px solid rgba(167,139,250,0.25)',
                        borderRadius: 100, fontSize: 12,
                        fontWeight: 600, padding: '4px 12px',
                      }}>{t}</span>
                    ))}
                  </div>
                </div>
              )}

              <div style={{
                marginTop: 12, fontSize: 11, color: 'var(--text-muted)',
              }}>
                Based on {mlCourseData.summary.total_reviews} review(s) ·
                Avg {mlCourseData.summary.avg_length} words/review ·
                Model: {mlCourseData.summary.model}
              </div>
            </div>
          ) : (
            <div className="card" style={{
              marginBottom: 20,
              borderColor: 'rgba(167,139,250,0.15)',
              borderStyle: 'dashed',
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '10px 0' }}>
                <span style={{ fontSize: 24 }}>📝</span>
                <div>
                  <div style={{
                    fontFamily: 'var(--font-display)', fontWeight: 700,
                    fontSize: 15, marginBottom: 4,
                  }}>BART Course Summary</div>
                  <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>
                    {!analytics
                      ? 'Click "↻ Refresh ML Analysis" to generate an abstractive summary using distilbart-cnn-12-6'
                      : 'Click "↻ Refresh ML Analysis" to generate summary for this course'}
                  </div>
                </div>
              </div>
            </div>
          )}
        </>
      )}

      {/* ── Charts row ───────────────────────────────────────────────────── */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20, marginBottom: 20 }}>

        {/* Radar */}
        <div className="card">
          <div style={{ fontFamily: 'var(--font-display)', fontWeight: 700, marginBottom: 16, fontSize: 15 }}>
            Radar Profile
          </div>
          <ResponsiveContainer width="100%" height={220}>
            <RadarChart data={radarData}>
              <PolarGrid stroke="var(--border)" />
              <PolarAngleAxis dataKey="subject" tick={{ fill: 'var(--text-secondary)', fontSize: 11 }} />
              <Radar
                name="Score" dataKey="A"
                stroke="var(--accent-teal)" fill="var(--accent-teal)"
                fillOpacity={0.15} strokeWidth={2}
              />
            </RadarChart>
          </ResponsiveContainer>
        </div>

        {/* Cross-course comparison */}
        <div className="card">
          <div style={{ fontFamily: 'var(--font-display)', fontWeight: 700, marginBottom: 16, fontSize: 15 }}>
            Cross-Course Comparison
          </div>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={comparisonData} margin={{ left: -20 }}>
              <XAxis dataKey="name" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis domain={[0, 5]} tick={{ fill: 'var(--text-muted)', fontSize: 10 }} axisLine={false} tickLine={false} />
              <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(255,255,255,0.03)' }} />
              <Bar dataKey="Content"    fill="var(--accent-gold)"   radius={[3, 3, 0, 0]} />
              <Bar dataKey="Instructor" fill="var(--accent-teal)"   radius={[3, 3, 0, 0]} />
              <Bar dataKey="Overall"    fill="var(--accent-purple)" radius={[3, 3, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* ── DistilBERT Sentiment Pie ──────────────────────────────────────── */}
      {/* FIX: sentimentPie is now built from stats.sentimentBreakdown which   */}
      {/* comes from getCourseStats() → live feedback[] in DataContext.        */}
      {/* Previously it summed analytics.course_stats (stale backend ML cache  */}
      {/* from the last Refresh run, counting ALL historical feedback).         */}
      {sentimentPie.length > 0 && (
        <div className="card">
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 16 }}>
            <span style={{ fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: 15 }}>
              DistilBERT Sentiment Distribution
            </span>
            <ModelBadge label="3-class fine-tuned" color="var(--accent-teal)" />
            {/* Show which course this pie reflects so admin is never confused */}
            {displayCourse && (
              <span style={{ fontSize: 12, color: 'var(--text-muted)', marginLeft: 4 }}>
                — {displayCourse.code}
              </span>
            )}
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 40, flexWrap: 'wrap' }}>
            <ResponsiveContainer width={180} height={180}>
              <PieChart>
                <Pie
                  data={sentimentPie}
                  cx="50%" cy="50%"
                  innerRadius={50} outerRadius={80}
                  dataKey="value" strokeWidth={2} stroke="var(--bg-card)"
                >
                  {sentimentPie.map((entry, i) => <Cell key={i} fill={entry.color} />)}
                </Pie>
              </PieChart>
            </ResponsiveContainer>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              {sentimentPie.map(d => (
                <div key={d.name} style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                  <div style={{ width: 12, height: 12, borderRadius: 3, background: d.color }} />
                  <span style={{ fontSize: 14, color: 'var(--text-secondary)', minWidth: 70 }}>
                    {d.name}
                  </span>
                  <span style={{
                    fontWeight: 700, color: 'var(--text-primary)',
                    fontSize: 20, fontFamily: 'var(--font-display)',
                  }}>{d.value}</span>
                  <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>
                    ({Math.round((d.value / sentimentPie.reduce((a, x) => a + x.value, 0)) * 100)}%)
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}