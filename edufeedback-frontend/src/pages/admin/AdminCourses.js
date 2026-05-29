import React, { useState } from 'react';
import { useData } from '../../context/DataContext';
import { useToast } from '../../hooks/useToast';
import Toast from '../../components/Toast';

const CATEGORIES = ['Computer Science', 'Mathematics', 'Business', 'Science', 'Arts', 'Engineering', 'Other'];

function CourseModal({ course, onClose, onSave }) {
  const [form, setForm] = useState({
    title: course?.title || '',
    code: course?.code || '',
    instructor: course?.instructor || '',
    description: course?.description || '',
    category: course?.category || 'Computer Science',
    credits: course?.credits || 3,
    active: course?.active ?? true,
  });

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }));

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={e => e.stopPropagation()}>
        <div className="modal-header">
          <h2 className="modal-title">{course ? 'Edit Course' : 'Create Course'}</h2>
          <button className="modal-close" onClick={onClose}>✕</button>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14 }}>
            <div className="input-group">
              <label className="input-label">Course Title</label>
              <input className="input-field" placeholder="e.g. Machine Learning" value={form.title} onChange={e => set('title', e.target.value)} />
            </div>
            <div className="input-group">
              <label className="input-label">Course Code</label>
              <input className="input-field" placeholder="e.g. CS401" value={form.code} onChange={e => set('code', e.target.value)} />
            </div>
          </div>
          <div className="input-group">
            <label className="input-label">Instructor Name</label>
            <input className="input-field" placeholder="e.g. Dr. Smith" value={form.instructor} onChange={e => set('instructor', e.target.value)} />
          </div>
          <div className="input-group">
            <label className="input-label">Description</label>
            <textarea className="input-field" placeholder="Course description..." value={form.description} onChange={e => set('description', e.target.value)} style={{ minHeight: 80 }} />
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14 }}>
            <div className="input-group">
              <label className="input-label">Category</label>
              <select className="input-field" value={form.category} onChange={e => set('category', e.target.value)}>
                {CATEGORIES.map(c => <option key={c}>{c}</option>)}
              </select>
            </div>
            <div className="input-group">
              <label className="input-label">Credits</label>
              <input type="number" className="input-field" min={1} max={6} value={form.credits} onChange={e => set('credits', parseInt(e.target.value))} />
            </div>
          </div>
          <label style={{ display: 'flex', alignItems: 'center', gap: 10, cursor: 'pointer' }}>
            <input type="checkbox" checked={form.active} onChange={e => set('active', e.target.checked)}
              style={{ width: 18, height: 18, accentColor: 'var(--accent-gold)' }} />
            <span style={{ fontSize: 14, color: 'var(--text-secondary)' }}>Course is active & visible to students</span>
          </label>
        </div>

        <div style={{ display: 'flex', gap: 10, marginTop: 24, justifyContent: 'flex-end' }}>
          <button className="btn btn-secondary" onClick={onClose}>Cancel</button>
          <button
            className="btn btn-primary"
            onClick={() => { if (form.title && form.code && form.instructor) { onSave(form); onClose(); } }}
            disabled={!form.title || !form.code || !form.instructor}
          >
            {course ? 'Save Changes' : 'Create Course'}
          </button>
        </div>
      </div>
    </div>
  );
}

export default function AdminCourses() {
  const { courses, addCourse, updateCourse, deleteCourse, getCourseStats } = useData();
  const { toast, showToast } = useToast();
  const [showModal, setShowModal] = useState(false);
  const [editCourse, setEditCourse] = useState(null);
  const [filter, setFilter] = useState('all');
  const [search, setSearch] = useState('');

  const filtered = courses.filter(c => {
    const matchFilter = filter === 'all' || (filter === 'active' ? c.active : !c.active);
    const matchSearch = !search || c.title.toLowerCase().includes(search.toLowerCase()) || c.code.toLowerCase().includes(search.toLowerCase());
    return matchFilter && matchSearch;
  });

  const handleSave = (data) => {
    if (editCourse) {
      updateCourse(editCourse.id, data);
      showToast('Course updated successfully');
    } else {
      addCourse(data);
      showToast('Course created successfully');
    }
    setEditCourse(null);
  };

  const handleDelete = (id, title) => {
    if (window.confirm(`Delete "${title}"? This cannot be undone.`)) {
      deleteCourse(id);
      showToast('Course deleted', 'error');
    }
  };

  return (
    <div className="page-inner animate-fadeInUp">
      <Toast toast={toast} />
      <div className="page-header">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div>
            <h1 className="page-title">Course Management</h1>
            <p className="page-subtitle">{courses.length} courses · {courses.filter(c => c.active).length} active</p>
          </div>
          <button className="btn btn-primary" onClick={() => { setEditCourse(null); setShowModal(true); }}>
            + Create Course
          </button>
        </div>
      </div>

      {/* Filters */}
      <div style={{ display: 'flex', gap: 10, marginBottom: 24, flexWrap: 'wrap' }}>
        <input
          className="input-field"
          placeholder="Search courses..."
          value={search}
          onChange={e => setSearch(e.target.value)}
          style={{ maxWidth: 260 }}
        />
        {['all', 'active', 'inactive'].map(f => (
          <button
            key={f}
            className={`btn ${filter === f ? 'btn-primary' : 'btn-secondary'} btn-sm`}
            onClick={() => setFilter(f)}
            style={{ textTransform: 'capitalize' }}
          >
            {f}
          </button>
        ))}
      </div>

      {/* Table */}
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>Course</th>
              <th>Instructor</th>
              <th>Category</th>
              <th>Feedback</th>
              <th>Avg Rating</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={7}>
                  <div className="empty-state">
                    <div className="empty-icon">📚</div>
                    <div className="empty-title">No courses found</div>
                    <div className="empty-desc">Create your first course to get started</div>
                  </div>
                </td>
              </tr>
            ) : filtered.map(course => {
              const stats = getCourseStats(course.id);
              return (
                <tr key={course.id}>
                  <td>
                    <div style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{course.title}</div>
                    <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 2 }}>{course.code} · {course.credits} credits</div>
                  </td>
                  <td>{course.instructor}</td>
                  <td><span className="badge badge-purple">{course.category}</span></td>
                  <td style={{ color: stats ? 'var(--text-primary)' : 'var(--text-muted)' }}>
                    {stats ? `${stats.count} response${stats.count !== 1 ? 's' : ''}` : 'No feedback'}
                  </td>
                  <td>
                    {stats ? (
                      <span style={{ color: 'var(--accent-gold)', fontWeight: 700 }}>★ {stats.avgOverall}</span>
                    ) : '—'}
                  </td>
                  <td>
                    <span className={`badge ${course.active ? 'badge-teal' : 'badge-coral'}`}>
                      {course.active ? 'Active' : 'Inactive'}
                    </span>
                  </td>
                  <td>
                    <div style={{ display: 'flex', gap: 6 }}>
                      <button
                        className="btn btn-secondary btn-sm"
                        onClick={() => { setEditCourse(course); setShowModal(true); }}
                      >Edit</button>
                      <button
                        className="btn btn-danger btn-sm"
                        onClick={() => handleDelete(course.id, course.title)}
                      >Delete</button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {showModal && (
        <CourseModal
          course={editCourse}
          onClose={() => { setShowModal(false); setEditCourse(null); }}
          onSave={handleSave}
        />
      )}
    </div>
  );
}
