import React, { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { emailsAPI, analysisAPI } from '../utils/api.js'

// ============================================================
// Hermes - Email Detail Page
// Full email view with AI analysis panel and reply suggestion
// ============================================================

const PRIORITY_COLOR = {
  High:   '#E74C3C',
  Medium: '#F39C12',
  Low:    '#2ECC71',
}

const CATEGORY_BADGE = {
  'Work':            'badge-work',
  'Meeting':         'badge-meeting',
  'Action Required': 'badge-action',
  'Notification':    'badge-notification',
  'Junk':            'badge-junk',
}

const SENTIMENT_ICON = {
  Positive: '😊',
  Neutral:  '😐',
  Negative: '😟',
  Urgent:   '🚨',
}

export default function EmailDetail() {
  const { id }                          = useParams()
  const navigate                        = useNavigate()
  const [email, setEmail]               = useState(null)
  const [loading, setLoading]           = useState(true)
  const [reanalyzed, setReanalyzed]     = useState(false)
  const [analyzing, setAnalyzing]       = useState(false)
  const [replySuggestion, setReply]     = useState(null)
  const [replyLoading, setReplyLoading] = useState(false)
  const [copied, setCopied]             = useState(false)
  const [error, setError]               = useState(null)

  useEffect(() => { fetchEmail() }, [id])

  const fetchEmail = async () => {
    setLoading(true)
    try {
      const resp = await emailsAPI.getOne(id)
      setEmail(resp.data)
    } catch (err) {
      setError('Email not found.')
    } finally {
      setLoading(false)
    }
  }

  const handleReanalyze = async () => {
    setAnalyzing(true)
    try {
      await analysisAPI.analyze(id)
      await fetchEmail()
      setReanalyzed(true)
      setTimeout(() => setReanalyzed(false), 3000)
    } catch (err) {
      setError('Re-analysis failed.')
    } finally {
      setAnalyzing(false)
    }
  }

  const handleReplySuggestion = async () => {
    setReplyLoading(true)
    try {
      const resp = await analysisAPI.getReplySuggestion(id)
      setReply(resp.data.reply_suggestion)
    } catch (err) {
      setError('Failed to generate reply suggestion.')
    } finally {
      setReplyLoading(false)
    }
  }

  const handleCopy = () => {
    navigator.clipboard.writeText(replySuggestion)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const formatDate = (str) =>
    str ? new Date(str).toLocaleString('en-US', {
      weekday: 'short', month: 'short', day: 'numeric',
      hour: '2-digit', minute: '2-digit'
    }) : ''

  if (loading) return (
    <div className="text-center py-5">
      <span className="spinner-border" style={{ color: '#1A2E4A' }}></span>
      <div className="mt-2 text-muted">Loading email...</div>
    </div>
  )

  if (error || !email) return (
    <div className="p-4">
      <div className="alert alert-danger">{error || 'Email not found.'}</div>
      <button className="btn btn-secondary btn-sm" onClick={() => navigate('/dashboard')}>
        <i className="bi bi-arrow-left me-1"></i>Back to Inbox
      </button>
    </div>
  )

  return (
    <div className="p-4">

      {/* Back */}
      <button className="btn btn-outline-secondary btn-sm mb-3" onClick={() => navigate(-1)}>
        <i className="bi bi-arrow-left me-1"></i>Back to Inbox
      </button>

      {reanalyzed && (
        <div className="alert alert-success py-2 mb-3" style={{ fontSize: '0.88rem' }}>
          <i className="bi bi-check-circle me-2"></i>Re-analysis complete!
        </div>
      )}

      <div className="row g-4">

        {/* ── Left — Email Content ──────────────────────── */}
        <div className="col-md-8">
          <div className="card shadow-sm" style={{ borderRadius: '12px' }}>
            <div className="card-body p-4">

              {/* Subject */}
              <h5 className="fw-bold mb-3" style={{ color: '#1A2E4A' }}>{email.subject}</h5>

              {/* Sender + Date */}
              <div className="d-flex justify-content-between align-items-start mb-3 flex-wrap gap-2">
                <div>
                  <span className="fw-semibold">{email.sender_name || email.sender_email}</span>
                  {email.sender_name && (
                    <span className="text-muted ms-2" style={{ fontSize: '0.85rem' }}>
                      &lt;{email.sender_email}&gt;
                    </span>
                  )}
                </div>
                <small className="text-muted">{formatDate(email.received_at)}</small>
              </div>

              {/* Attachment pill */}
              {email.has_attachments && (
                <div className="mb-3">
                  <span className="badge bg-light text-dark">
                    <i className="bi bi-paperclip me-1"></i>Has attachments
                  </span>
                </div>
              )}

              <hr />

              {/* Body */}
              <div
                style={{ fontSize: '0.9rem', lineHeight: '1.7', overflowX: 'auto' }}
                dangerouslySetInnerHTML={{ __html: email.body_full }}
              />
            </div>
          </div>
        </div>

        {/* ── Right — AI Analysis Panel ─────────────────── */}
        <div className="col-md-4">

          {/* AI Analysis Card */}
          <div className="card shadow-sm mb-3" style={{ borderRadius: '12px', overflow: 'hidden' }}>
            <div className="card-header d-flex justify-content-between align-items-center"
              style={{ background: '#1A2E4A', color: 'white' }}>
              <span><i className="bi bi-stars me-2" style={{ color: '#C9A84C' }}></i>AI Analysis</span>
              <button
                className="btn btn-sm"
                style={{ background: 'rgba(255,255,255,0.1)', color: 'white', fontSize: '0.75rem' }}
                onClick={handleReanalyze}
                disabled={analyzing}
              >
                {analyzing
                  ? <span className="spinner-border spinner-border-sm"></span>
                  : <><i className="bi bi-arrow-clockwise me-1"></i>Re-analyze</>}
              </button>
            </div>
            <div className="card-body p-3">

              {/* Summary */}
              {email.summary && (
                <div className="mb-3">
                  <div className="text-muted fw-bold" style={{ fontSize: '0.72rem', letterSpacing: '0.05em' }}>SUMMARY</div>
                  <p className="mt-1 mb-0" style={{ fontSize: '0.85rem', lineHeight: '1.5' }}>{email.summary}</p>
                </div>
              )}

              {/* Category + Priority */}
              {(email.category || email.priority) && (
                <div className="d-flex gap-2 mb-3 flex-wrap">
                  {email.category && (
                    <span className={`badge ${CATEGORY_BADGE[email.category] || 'bg-secondary'}`}>
                      {email.category}
                    </span>
                  )}
                  {email.priority && (
                    <span className="badge" style={{ backgroundColor: PRIORITY_COLOR[email.priority] || '#6C757D' }}>
                      {email.priority} Priority
                    </span>
                  )}
                </div>
              )}

              {/* Action Required */}
              {email.action_needed && (
                <div className="alert alert-danger py-2 px-3 mb-3" style={{ fontSize: '0.83rem', borderRadius: '8px' }}>
                  <i className="bi bi-exclamation-circle me-2"></i>
                  <strong>Action Required</strong>
                  {email.action_description && (
                    <div className="mt-1">{email.action_description}</div>
                  )}
                </div>
              )}

              {/* Sentiment */}
              {email.sentiment && (
                <div className="mb-3">
                  <div className="text-muted fw-bold" style={{ fontSize: '0.72rem', letterSpacing: '0.05em' }}>SENTIMENT</div>
                  <div className="mt-1" style={{ fontSize: '0.88rem' }}>
                    {SENTIMENT_ICON[email.sentiment] || '📧'} {email.sentiment}
                  </div>
                </div>
              )}

              {/* Key Topics */}
              {email.key_topics && email.key_topics.length > 0 && (
                <div>
                  <div className="text-muted fw-bold" style={{ fontSize: '0.72rem', letterSpacing: '0.05em' }}>KEY TOPICS</div>
                  <div className="d-flex flex-wrap gap-1 mt-2">
                    {email.key_topics.map((topic, i) => (
                      <span key={i} className="badge bg-light text-dark" style={{ fontSize: '0.75rem' }}>
                        {topic}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {!email.summary && !email.category && (
                <div className="text-muted" style={{ fontSize: '0.85rem' }}>
                  No analysis yet.
                  <button className="btn btn-link btn-sm p-0 ms-1" onClick={handleReanalyze}>
                    Analyze now
                  </button>
                </div>
              )}
            </div>
          </div>

          {/* Reply Suggestion Card */}
          <div className="card shadow-sm" style={{ borderRadius: '12px', overflow: 'hidden' }}>
            <div className="card-header" style={{ background: '#1A2E4A', color: 'white' }}>
              <i className="bi bi-reply me-2" style={{ color: '#C9A84C' }}></i>Reply Suggestion
            </div>
            <div className="card-body p-3">
              {replySuggestion ? (
                <div>
                  <pre style={{ whiteSpace: 'pre-wrap', fontSize: '0.82rem', lineHeight: '1.5', maxHeight: '300px', overflowY: 'auto' }}>
                    {replySuggestion}
                  </pre>
                  <div className="d-flex gap-2 mt-2">
                    <button className="btn btn-sm btn-outline-primary" onClick={handleCopy}>
                      <i className={`bi ${copied ? 'bi-check' : 'bi-clipboard'} me-1`}></i>
                      {copied ? 'Copied!' : 'Copy'}
                    </button>
                    <button className="btn btn-sm btn-outline-secondary" onClick={() => setReply(null)}>
                      Clear
                    </button>
                  </div>
                </div>
              ) : (
                <button
                  className="btn btn-sm w-100"
                  style={{ backgroundColor: '#1A2E4A', color: 'white' }}
                  onClick={handleReplySuggestion}
                  disabled={replyLoading}
                >
                  {replyLoading
                    ? <><span className="spinner-border spinner-border-sm me-1"></span>Generating...</>
                    : <><i className="bi bi-stars me-1"></i>Suggest a Reply</>}
                </button>
              )}
            </div>
          </div>

        </div>
      </div>
    </div>
  )
}
