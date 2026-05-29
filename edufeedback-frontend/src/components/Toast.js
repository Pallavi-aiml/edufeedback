import React from 'react';

export default function Toast({ toast }) {
  if (!toast) return null;
  const isSuccess = toast.type === 'success';
  return (
    <div className={`toast toast-${toast.type}`}>
      <span style={{ fontSize: 20 }}>{isSuccess ? '✅' : '❌'}</span>
      <span style={{ fontSize: 14, color: 'var(--text-primary)' }}>{toast.message}</span>
    </div>
  );
}
