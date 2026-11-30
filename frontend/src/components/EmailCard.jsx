import React from 'react'
import { useNavigate } from 'react-router-dom'

// ============================================================
// Hermes - Email Card Component
// Displays a single email summary in the inbox list
// ============================================================

export default function EmailCard({ email }) {
  const navigate = useNavigate()

  const priorityClass = {
    'High':   'priority-high',
    'Medium': 'priority-medium',
    'Low':    'priority-low'
  }[email.priority] || 'priority-low'

  const categoryBadgeClass = {
    'Work':             'badge-work',
    'Meeting':          'badge-meeting',
    'Action Required':  'badge-action',
    'Notification':     'badge-notification',
    'Junk':             'badge-junk'
  }[email.category] || 'bg-secondary'

  const sentimentIcon = {
    'Positive': '😊',
    'Neutral':  '😐',
    'Negative': '😟',
    'Urgent':   '🚨'
  }[email.sentiment] || '📧'

  const formatDate = (dateStr) => {
    if (!dateStr) return ''
    const date = new Date(dateStr)
    return date.toLocaleDateString('en-US', {
      month: 'short',
      day:   'numeric',
      hour:  '2-digit',
      minute:'2-digit'
    })
  }

  return (
    <div
      className={`email-card ${priorityClass} ${!email.is_read ? 'unread' : ''}`}
      onClick={() => navigate(`/email/${email.id}`)}
    >
      <div className="d-flex justify-content-between align-items-start">

        {/* Sender and Subject */}
        <div className="flex-grow-1 me-3">
          <div className="d-flex align-items-center gap-2 mb-1">
            <span className="fw-bold" style={{ fontSize: '0.9rem' }}>
              {email.sender_name || email.sender_email}
            </span>
            {!email.is_read && (
              <span className="badge bg-primary" style={{ fontSize: '0.65rem' }}>NEW</span>
            )}
            {email.has_attachments && (
              <i className="bi bi-paperclip text-muted" style={{ fontSize: '0.8rem' }}></i>
            )}
          </div>
          <div className="fw-semibold mb-1" style={{ fontSize: '0.95rem' }}>
            {sentimentIcon} {email.subject}
          </div>
          {/* AI Summary */}
          {email.summary && (
            <div className="text-muted" style={{ fontSize: '0.82rem' }}>
              {email.summary}
            </div>
          )}
        </div>

        {/* Right side - date, priority, category */}
        <div className="d-flex flex-column align-items-end gap-1" style={{ minWidth: '120px' }}>
          <small className="text-muted">{formatDate(email.received_at)}</small>
          <span className={`badge ${categoryBadgeClass}`} style={{ fontSize: '0.7rem' }}>
            {email.category}
          </span>
          {email.action_needed && (
            <span className="badge bg-danger" style={{ fontSize: '0.7rem' }}>
              <i className="bi bi-exclamation-circle me-1"></i>Action
            </span>
          )}
        </div>

      </div>

      {/* Key Topics */}
      {email.key_topics && email.key_topics.length > 0 && (
        <div className="mt-2 d-flex gap-1 flex-wrap">
          {email.key_topics.slice(0, 3).map((topic, i) => (
            <span key={i} className="badge bg-light text-dark" style={{ fontSize: '0.7rem' }}>
              {topic}
            </span>
          ))}
        </div>
      )}
    </div>
  )
}