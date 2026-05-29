import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { useAuth } from './AuthContext';

const DataContext = createContext(null);

export function DataProvider({ children }) {
  const { user, apiFetch } = useAuth();
  const [courses,          setCourses]          = useState([]);
  const [feedback,         setFeedback]         = useState([]);
  const [analytics,        setAnalytics]        = useState(null);
  const [analyticsLoading, setAnalyticsLoading] = useState(false);

  // ── Load courses ───────────────────────────────────────────────────────────
  const loadCourses = useCallback(async () => {
    if (!user) return;
    try {
      const res = await apiFetch('/courses/');
      if (res.ok) setCourses(await res.json());
    } catch (e) { console.error('loadCourses:', e); }
  }, [user, apiFetch]);

  // ── Load feedback ──────────────────────────────────────────────────────────
  const loadFeedback = useCallback(async () => {
    if (!user) return;
    try {
      const path = user.role === 'admin' ? '/feedback/all' : '/feedback/my';
      const res  = await apiFetch(path);
      if (res.ok) setFeedback(await res.json());
    } catch (e) { console.error('loadFeedback:', e); }
  }, [user, apiFetch]);

  // ── Load ML analytics (admin only) ────────────────────────────────────────
  // Calls backend → ML service (BERTopic + distilbart-cnn-12-6 + DistilBERT)
  // over ALL feedback in MongoDB for ALL courses.
  // This is intentionally NOT called automatically on login:
  //   • It is a heavy pipeline (30–120 s depending on corpus size).
  //   • Auto-calling it on login cached stale sentiment counts summed across
  //     ALL historical feedback, which made the sentiment pie show wrong totals
  //     (e.g. 4+1+4=9 when only 3 real submissions existed) because the backend
  //     was counting old sample data too.
  //   • Admin triggers it explicitly via the "↻ Refresh ML Analysis" button.
  //     The sentiment pie and KPI cards always stay correct because they read
  //     from getCourseStats() → live feedback[] array, not from analytics.
  const loadAnalytics = useCallback(async () => {
    if (!user || user.role !== 'admin') return;
    setAnalyticsLoading(true);
    try {
      const res = await apiFetch('/feedback/analytics/overview');
      if (res.ok) {
        const data = await res.json();
        setAnalytics(data);
        console.log('Analytics loaded:', {
          insights:          data.insights?.length,
          ml_course_results: Object.keys(data.ml_course_results || {}),
          course_stats:      data.course_stats?.length,
        });
      }
    } catch (e) {
      console.error('loadAnalytics:', e);
    } finally {
      setAnalyticsLoading(false);
    }
  }, [user, apiFetch]);

  // ── On login: load courses + feedback only ─────────────────────────────────
  // FIX: loadAnalytics() removed from here. Previously it auto-ran on every
  // admin login, which:
  //   1. Fired the heavy BERTopic + BART pipeline over all MongoDB feedback.
  //   2. Stored sentiment counts summed across all courses + all history into
  //      analytics.course_stats.
  //   3. AdminAnalytics.js used those stale summed counts for the sentiment pie
  //      instead of the live per-course feedback[] — showing wrong totals.
  // The sentiment pie, stat cards, radar, and bar charts all derive from
  // getCourseStats() which reads the live feedback[] loaded here — so they
  // are always accurate without needing loadAnalytics() on mount.
  // BERTopic topics and BART summaries (which DO need the ML run) appear only
  // after the admin clicks "↻ Refresh ML Analysis".
  useEffect(() => {
    if (user) {
      loadCourses();
      loadFeedback();
      // loadAnalytics() is NOT called here — admin triggers it manually.
    } else {
      setCourses([]);
      setFeedback([]);
      setAnalytics(null);
    }
  }, [user]);

  // ── Course CRUD (Admin) ────────────────────────────────────────────────────
  const addCourse = async (courseData) => {
    const res = await apiFetch('/courses/', {
      method: 'POST',
      body:   JSON.stringify(courseData),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to create course');
    }
    const newCourse = await res.json();
    setCourses(prev => [newCourse, ...prev]);
    return newCourse;
  };

  const updateCourse = async (id, updates) => {
    const res = await apiFetch(`/courses/${id}`, {
      method: 'PUT',
      body:   JSON.stringify(updates),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to update course');
    }
    const updated = await res.json();
    setCourses(prev => prev.map(c => c.id === id ? updated : c));
    return updated;
  };

  const deleteCourse = async (id) => {
    const res = await apiFetch(`/courses/${id}`, { method: 'DELETE' });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to delete course');
    }
    setCourses(prev => prev.filter(c => c.id !== id));
  };

  // ── Submit feedback (Student) ──────────────────────────────────────────────
  const submitFeedback = async (feedbackData) => {
    const payload = {
      course_id:         feedbackData.course_id,
      rating_content:    feedbackData.rating_content,
      rating_instructor: feedbackData.rating_instructor,
      rating_resources:  feedbackData.rating_resources,
      rating_difficulty: feedbackData.rating_difficulty,
      rating_overall:    feedbackData.rating_overall,
      text_feedback:     feedbackData.text_feedback,
      would_recommend:   feedbackData.would_recommend,
    };

    const res = await apiFetch('/feedback/', {
      method: 'POST',
      body:   JSON.stringify(payload),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      if (res.status === 422 && err.detail) {
        const msg = Array.isArray(err.detail)
          ? err.detail.map(d => `${d.loc?.join('.')} — ${d.msg}`).join(', ')
          : String(err.detail);
        throw new Error(msg);
      }
      if (res.status === 409) throw new Error(err.detail || 'Already submitted');
      throw new Error(err.detail || 'Failed to submit feedback');
    }

    const newFeedback = await res.json();
    setFeedback(prev => [newFeedback, ...prev]);
    return newFeedback;
  };

  // ── Check submission status ────────────────────────────────────────────────
  const hasSubmittedFeedback = useCallback((courseId) => {
    if (!user) return false;
    return feedback.some(f =>
      f.course_id === courseId || f.courseId === courseId
    );
  }, [feedback, user]);

  // ── Local stats helpers ────────────────────────────────────────────────────
  const getFeedbackForCourse = useCallback((courseId) => {
    return feedback.filter(f =>
      f.course_id === courseId || f.courseId === courseId
    );
  }, [feedback]);

  const getCourseStats = useCallback((courseId) => {
    const cf = getFeedbackForCourse(courseId);
    if (cf.length === 0) return null;

    const getVal = (f, key) =>
      f[`rating_${key}`] !== undefined
        ? f[`rating_${key}`]
        : (f.ratings?.[key] ?? 0);

    const avg = (key) => {
      const vals = cf.map(f => getVal(f, key));
      return (vals.reduce((a, b) => a + b, 0) / vals.length).toFixed(1);
    };

    const recommend = cf.filter(f =>
      f.would_recommend !== undefined ? f.would_recommend : f.wouldRecommend
    ).length;

    return {
      count:         cf.length,
      avgOverall:    avg('overall'),
      avgContent:    avg('content'),
      avgInstructor: avg('instructor'),
      avgDifficulty: avg('difficulty'),
      avgResources:  avg('resources'),
      // sentimentBreakdown counts from live feedback[] — always matches DB
      sentimentBreakdown: {
        positive: cf.filter(f => f.sentiment === 'positive').length,
        neutral:  cf.filter(f => f.sentiment === 'neutral').length,
        negative: cf.filter(f => f.sentiment === 'negative').length,
      },
      recommendPercent: Math.round((recommend / cf.length) * 100),
    };
  }, [feedback, getFeedbackForCourse]);

  const getOverallStats = useCallback(() => {
    const totalFeedback = feedback.length;
    const getOverall = (f) =>
      f.rating_overall !== undefined ? f.rating_overall : (f.ratings?.overall ?? 0);
    const avgRating = totalFeedback > 0
      ? (feedback.reduce((s, f) => s + getOverall(f), 0) / totalFeedback).toFixed(1)
      : 0;
    return {
      totalCourses:  courses.length,
      activeCourses: courses.filter(c => c.active).length,
      totalFeedback,
      avgRating,
      positiveCount: feedback.filter(f => f.sentiment === 'positive').length,
    };
  }, [courses, feedback]);

  return (
    <DataContext.Provider value={{
      courses, feedback, analytics, analyticsLoading,
      addCourse, updateCourse, deleteCourse,
      submitFeedback, hasSubmittedFeedback,
      getFeedbackForCourse, getCourseStats, getOverallStats,
      loadCourses, loadFeedback, loadAnalytics,
    }}>
      {children}
    </DataContext.Provider>
  );
}

export const useData = () => useContext(DataContext);