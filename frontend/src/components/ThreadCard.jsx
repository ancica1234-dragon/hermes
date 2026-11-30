import React from 'react'
import { useNavigate } from 'react-router-dom'

// ============================================================
// Hermes - Thread Card
// Shows a grouped email thread with count + latest message
// ============================================================

const PRIORITY_COLORS = {
  High:   '#E74C3C',
  Medium: '#F39C12',
  Low:    '#27AE60',
}

const CATEGORY_ICONS = {
  'Work':            'bi-briefcase',
  'Meeting':         'bi-calendar-event',
  'Action Required': 'bi-exclamation-circle',
  'Notification':    'bi-bell',
  'Junk':            'bi-trash',
}

export default function ThreadCard({ thread }) {
  const navigate = useNavigate()

  const formatDate = (dateStr) => {
    if (!dateStr) return ''
    const d = new Date(dateStr)
    const now = new Date()
    const diff = now - d
    const days = Math.floor(diff / 86400000)
    if (days === 0) return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    if (days === 1) return 'Yesterday'
    if (days < 7)  return d.toLocaleDateString([], { weekday: 'short' })
    return d.toLocaleDateString([], { month: 'short', day: 'numeric' })
  }

  const priorityColor = PRIORITY_COLORS[thread.priority] || '#888'
  const categoryIcon  = CATEGORY_ICONS[thread.category] || 'bi-envelope'

  return (
    <div
      className="email-card"
      onClick={() => navigate(`/email/${thread.latest_id}`)}
      style={{ cursor: 'pointer', borderLeft: `3px solid ${priorityColor}` }}
    >
      <div className="d-flex justify-content-between align-items-start">

        {/* Left: icon + thread info */}
        <div className="d-flex align-items-start gap-3" style={{ minWidth: 0 }}>
          {/* Thread count badge */}
          <div style={{
            minWidth: '32px',
            height: '32px',
            borderRadius: '50%',
            background: thread.count > 1 ? '#1A2E4A' : '#e9ecef',
            color: thread.count > 1 ? 'white' : '#666',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontSize: '0.75rem',
            fontWeight: 'bold',
            flexShrink: 0
          }}>
            {thread.count > 1 ? thread.count : <i className={`bi ${categoryIcon}`} style={{ fontSize: '0.8rem' }}></i>}
          </div>

          <div style={{ minWidth: 0 }}>
            {/* Senders */}
            <div className="fw-semibold" style={{ fontSize: '0.88rem', color: '#1A2E4A' }}>
              {thread.senders && thread.senders.length > 0
                ? thread.senders.slice(0, 2).join(', ')
                : thread.sender_name || thread.sender_email}
              {thread.senders && thread.senders.length > 2 && (
                <span className="text-muted" style={{ fontWeight: 'normal' }}> +{thread.senders.length - 2}</span>
              )}
            </div>

            {/* Subject */}
            <div style={{
              fontSize: '0.9rem',
              fontWeight: thread.has_unread ? '600' : 'normal',
              color: thread.has_unread ? '#000' : '#333',
              overflow: 'hidden',
              textOverflow: 'ellipsis',
              whiteSpace: 'nowrap',
              maxWidth: '480px'
            }}>
              {thread.thread_subject || '(No Subject)'}
            </div>

            {/* Summary */}
            {thread.summary && (
              <div className="text-muted" style={{ fontSize: '0.8rem', marginTop: '2px' }}>
                {thread.summary.slice(0, 100)}
              </div>
            )}
          </div>
        </div>

        {/* Right: date + badges */}
        <div className="d-flex flex-column align-items-end gap-1" style={{ flexShrink: 0, marginLeft: '12px' }}>
          <div style={{ fontSize: '0.78rem', color: '#888', whiteSpace: 'nowrap' }}>
            {formatDate(thread.latest_date)}
          </div>
          <div className="d-flex gap-1">
            {thread.has_action && (
              <span className="badge" style={{ background: '#F39C12', fontSize: '0.68rem' }}>Action</span>
            )}
            {thread.category && (
              <span className="badge" style={{ background: '#EEF4FF', color: '#4A90D9', fontSize: '0.68rem' }}>
                {thread.category}
              </span>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
