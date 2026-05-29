import React, { useState } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { DataProvider } from './context/DataContext';
import Sidebar from './components/Sidebar';
import LoginPage from './pages/auth/LoginPage';
import SignupPage from './pages/auth/SignupPage';

// Admin pages
import AdminDashboard from './pages/admin/AdminDashboard';
import AdminCourses from './pages/admin/AdminCourses';
import AdminAnalytics from './pages/admin/AdminAnalytics';
import AdminFeedbackList from './pages/admin/AdminFeedbackList';

// Student pages
import StudentDashboard from './pages/student/StudentDashboard';
import StudentCourses from './pages/student/StudentCourses';
import SubmitFeedback from './pages/student/SubmitFeedback';
import MyFeedback from './pages/student/MyFeedback';

function AppContent() {
  const { user, loading } = useAuth();
  const [authMode, setAuthMode] = useState('login'); // 'login' | 'signup'
  const [page, setPage] = useState('dashboard');

  if (loading) {
    return (
      <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <div style={{ textAlign: 'center' }}>
          <div className="spinner" style={{ margin: '0 auto 16px', width: 36, height: 36, borderWidth: 3 }} />
          <div style={{ color: 'var(--text-muted)', fontFamily: 'var(--font-display)' }}>Loading EduFeedback...</div>
        </div>
      </div>
    );
  }

  if (!user) {
    return authMode === 'login'
      ? <LoginPage onSwitchToSignup={() => setAuthMode('signup')} />
      : <SignupPage onSwitchToLogin={() => setAuthMode('login')} />;
  }

  const isAdmin = user.role === 'admin';

  const renderPage = () => {
    if (isAdmin) {
      switch (page) {
        case 'dashboard': return <AdminDashboard onNavigate={setPage} />;
        case 'courses': return <AdminCourses />;
        case 'analytics': return <AdminAnalytics />;
        case 'feedbackList': return <AdminFeedbackList />;
        default: return <AdminDashboard onNavigate={setPage} />;
      }
    } else {
      switch (page) {
        case 'dashboard': return <StudentDashboard onNavigate={setPage} />;
        case 'courses': return <StudentCourses onNavigate={setPage} />;
        case 'submit': return <SubmitFeedback />;
        case 'myFeedback': return <MyFeedback />;
        default: return <StudentDashboard onNavigate={setPage} />;
      }
    }
  };

  return (
    <div className="app-layout">
      <div className="bg-grid" />
      <Sidebar currentPage={page} onNavigate={setPage} />
      <main className="main-content">
        {renderPage()}
      </main>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <DataProvider>
        <AppContent />
      </DataProvider>
    </AuthProvider>
  );
}
