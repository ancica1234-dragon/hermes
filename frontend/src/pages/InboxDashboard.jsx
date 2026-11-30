import React, { useState, useEffect, useRef, useCallback } from 'react'
import { useSearchParams } from 'react-router-dom'
import EmailCard from '../components/EmailCard.jsx'
import ThreadCard from '../components/ThreadCard.jsx'
import { emailsAPI, analysisAPI, searchAPI } from '../utils/api.js'

export default function InboxDashboard() {
  const [searchParams]        = useSearchParams()
  const [items, setItems]     = useState([])
  const [stats, setStats]     = useState(null)
  const [loading, setLoading] = useState(false)
  const [syncing, setSyncing] = useState(false)
  const [syncResult, setSyncResult] = useState(null)
  const [digest, setDigest]   = useState(null)
  const [digestMeta, setDigestMeta] = useState(null)
  const [digestLoading, setDigestLoading] = useState(false)
  const [error, setError]     = useState(null)
  const [search, setSearch]   = useState('')
  const [viewMode, setViewMode]     = useState('threads')
  const [searchMode, setSearchMode] = useState('keyword')
  const [isSemanticResult, setIsSemanticResult] = useState(false)

  const category = searchParams.get('category')
  const priority = searchParams.get('priority')
  const folder   = searchParams.get('folder')

  const searchTimer = useRef(null)

  // Main fetch — runs whenever any filter changes
  const fetchItems = useCallback(async (currentSearch, currentViewMode, currentSearchMode) => {
    setLoading(true)
    setError(null)
    try {
      if (currentSearch && currentSearchMode === 'semantic') {
        const resp = await searchAPI.semantic(currentSearch, { limit: 50 })
        setItems(resp.data)
        setIsSemanticResult(true)
      } else if (currentViewMode === 'threads') {
        const params = { limit: 200 }
        if (category) params.category = category
        if (priority) params.priority = priority
        if (folder)   params.folder   = folder
        if (currentSearch) params.q   = currentSearch
        const resp = await emailsAPI.getThreads(params)
        setItems(resp.data)
        setIsSemanticResult(false)
      } else {
        const params = { limit: 200 }
        if (category) params.category = category
        if (priority) params.priority = priority
        if (folder)   params.folder   = folder
        if (currentSearch) params.q   = currentSearch
        const resp = await emailsAPI.getAll(params)
        setItems(resp.data)
        setIsSemanticResult(false)
      }
    } catch (err) {
      setError('Failed to load emails: ' + (err.message || err))
    } finally {
      setLoading(false)
    }
  }, [category, priority, folder])

  const fetchStats = useCallback(async () => {
    try {
      const resp = await emailsAPI.getStats()
      setStats(resp.data)
    } catch (err) { /* ignore */ }
  }, [])


  // Auto-load digest on initial mount (inbox only)
  useEffect(() => {
    if (!category && !priority && !folder) {
      handleDailyDigest()
    }
  }, [])

  // Reload when filters change
  useEffect(() => {
    setSearch('')
    setSyncResult(null)
    setDigest(null)
    fetchItems('', viewMode, searchMode)
    fetchStats()
  }, [category, priority, folder])

  // Reload when view mode changes
  useEffect(() => {
    fetchItems(search, viewMode, searchMode)
  }, [viewMode])

  // Debounced search
  useEffect(() => {
    if (searchTimer.current) clearTimeout(searchTimer.current)
    searchTimer.current = setTimeout(() => {
      fetchItems(search, viewMode, searchMode)
    }, 400)
    return () => clearTimeout(searchTimer.current)
  }, [search, searchMode])

  const handleSync = async () => {
    setSyncing(true)
    setSyncResult(null)
    try {
      const resp = await emailsAPI.hxSync()
      setSyncResult(resp.data)
      fetchItems(search, viewMode, searchMode)
      fetchStats()
    } catch (err) {
      setError('Sync failed.')
    } finally {
      setSyncing(false)
    }
  }

  const handleDailyDigest = async () => {
    setDigestLoading(true)
    try {
      const resp = await analysisAPI.getDigest()
      setDigest(resp.data.digest)
      setDigestMeta(resp.data)
    } catch (err) {
      setError('Failed to generate digest.')
    } finally {
      setDigestLoading(false)
    }
  }

  const getPageTitle = () => {
    if (folder)   return folder
    if (category) return category
    if (priority) return `${priority} Priority`
    return 'Inbox'
  }

  const getPageIcon = () => {
    const icons = {
      'Action Required': 'bi-exclamation-circle',
      'Meeting':         'bi-calendar-event',
      'Work':            'bi-briefcase',
      'Notification':    'bi-bell',
      'Junk':            'bi-trash',
      'JIRA':            'bi-kanban',
      'AutoTest':        'bi-robot',
      'GitLab':          'bi-git',
      'Confluence':      'bi-journal-text',
    }
    if (priority === 'High') return 'bi-fire'
    if (folder) return icons[folder] || 'bi-folder'
    return icons[category] || 'bi-inbox'
  }

  return (
    <div className="p-4">

      {/* Header */}
      <div className="d-flex justify-content-between align-items-center mb-3">
        <h4 className="mb-0 fw-bold" style={{ color: '#1A2E4A' }}>
          <i className={`bi ${getPageIcon()} me-2`}></i>
          {getPageTitle()}
          <span className="ms-2 badge bg-secondary" style={{ fontSize: '0.8rem', fontWeight: 'normal', verticalAlign: 'middle' }}>
            {items.length}
          </span>
        </h4>
        <div className="d-flex gap-2">
          <div className="btn-group btn-group-sm">
            <button
              className={`btn ${viewMode === 'threads' ? 'btn-dark' : 'btn-outline-secondary'}`}
              onClick={() => setViewMode('threads')}
            >
              <i className="bi bi-chat-left-text me-1"></i>Threads
            </button>
            <button
              className={`btn ${viewMode === 'emails' ? 'btn-dark' : 'btn-outline-secondary'}`}
              onClick={() => setViewMode('emails')}
            >
              <i className="bi bi-list-ul me-1"></i>Emails
            </button>
          </div>
          <button className="btn btn-outline-secondary btn-sm" onClick={handleDailyDigest} disabled={digestLoading}>
            {digestLoading ? <><span className="spinner-border spinner-border-sm me-1"></span>Generating...</> : <><i className="bi bi-stars me-1"></i>Digest</>}
          </button>
          <button className="btn btn-sm" style={{ backgroundColor: '#1A2E4A', color: 'white' }} onClick={handleSync} disabled={syncing}>
            {syncing ? <><span className="spinner-border spinner-border-sm me-1"></span>Syncing...</> : <><i className="bi bi-arrow-clockwise me-1"></i>Sync</>}
          </button>
        </div>
      </div>

      {/* Search Bar */}
      <div className="mb-3">
        <div className="input-group">
          <span className="input-group-text" style={{ background: 'white', border: '1px solid #dee2e6' }}>
            <i className="bi bi-search" style={{ color: '#888' }}></i>
          </span>
          <input
            type="text"
            className="form-control"
            placeholder="Search emails by subject, sender, or content..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            style={{ borderLeft: 'none' }}
          />
          <button
            className={`btn ${searchMode === 'semantic' ? 'btn-primary' : 'btn-outline-secondary'}`}
            onClick={() => setSearchMode(m => m === 'keyword' ? 'semantic' : 'keyword')}
            title={searchMode === 'keyword' ? 'Switch to AI semantic search' : 'Switch to keyword search'}
            style={{ fontSize: '0.8rem', whiteSpace: 'nowrap' }}
          >
            <i className={`bi ${searchMode === 'semantic' ? 'bi-stars' : 'bi-regex'} me-1`}></i>
            {searchMode === 'semantic' ? 'AI Search' : 'Keyword'}
          </button>
          {search && (
            <button className="btn btn-outline-secondary" onClick={() => setSearch('')}>
              <i className="bi bi-x"></i>
            </button>
          )}
        </div>
      </div>

      {/* Banners */}
      {syncResult && (
        <div className="alert alert-success alert-dismissible py-2 mb-3" style={{ fontSize: '0.88rem' }}>
          <i className="bi bi-check-circle me-2"></i>
          Sync complete — <strong>{syncResult.new || 0}</strong> new emails imported.
          <button className="btn-close btn-sm" onClick={() => setSyncResult(null)}></button>
        </div>
      )}
      {error && (
        <div className="alert alert-danger alert-dismissible py-2 mb-3" style={{ fontSize: '0.88rem' }}>
          <i className="bi bi-exclamation-triangle me-2"></i>{error}
          <button className="btn-close btn-sm" onClick={() => setError(null)}></button>
        </div>
      )}

      {/* Stats — only on main inbox */}
      {stats && !folder && !category && !priority && (
        <div className="row g-3 mb-4">
          {[
            { label: 'Total',           value: stats.total,           color: '#1A2E4A' },
            { label: 'Unread',          value: stats.unread,          color: '#4A90D9' },
            { label: 'High Priority',   value: stats.high_priority,   color: '#E74C3C' },
            { label: 'Action Required', value: stats.action_required, color: '#F39C12' },
          ].map(s => (
            <div key={s.label} className="col-6 col-md-3">
              <div className="stats-card">
                <div className="stats-number" style={{ color: s.color }}>{s.value}</div>
                <div className="stats-label">{s.label}</div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Daily Digest */}
      {digest && (
        <div className="alert mb-4" style={{ borderLeft: '4px solid #C9A84C', background: '#FEFDF0' }}>
          <div className="d-flex justify-content-between align-items-center mb-2">
            <div className="d-flex align-items-center gap-2">
              <h6 className="mb-0"><i className="bi bi-stars me-2" style={{ color: '#C9A84C' }}></i>Daily Briefing</h6>
              {digestMeta && (
                <>
                  {digestMeta.action_count > 0 && (
                    <span className="badge" style={{ background: '#E74C3C', fontSize: '0.72rem' }}>
                      {digestMeta.action_count} actions
                    </span>
                  )}
                  {digestMeta.meeting_count > 0 && (
                    <span className="badge" style={{ background: '#4A90D9', fontSize: '0.72rem' }}>
                      {digestMeta.meeting_count} meetings
                    </span>
                  )}
                  {digestMeta.high_prio_count > 0 && (
                    <span className="badge" style={{ background: '#F39C12', fontSize: '0.72rem' }}>
                      {digestMeta.high_prio_count} high priority
                    </span>
                  )}
                </>
              )}
            </div>
            <button className="btn btn-sm btn-outline-secondary" onClick={() => { setDigest(null); setDigestMeta(null) }}>Dismiss</button>
          </div>
          <pre style={{ whiteSpace: 'pre-wrap', fontSize: '0.85rem', marginBottom: 0, fontFamily: 'inherit' }}>{digest}</pre>
        </div>
      )}

      {/* Semantic search label */}
      {isSemanticResult && search && (
        <div className="text-muted mb-3" style={{ fontSize: '0.82rem' }}>
          <i className="bi bi-stars me-1" style={{ color: '#C9A84C' }}></i>
          AI semantic results for <strong>&ldquo;{search}&rdquo;</strong>
        </div>
      )}

      {/* List */}
      {loading ? (
        <div className="text-center py-5">
          <span className="spinner-border" style={{ color: '#1A2E4A' }}></span>
          <div className="mt-2 text-muted">Loading...</div>
        </div>
      ) : items.length === 0 ? (
        <div className="text-center py-5 text-muted">
          <i className="bi bi-inbox" style={{ fontSize: '3rem', color: '#ccc' }}></i>
          <div className="mt-3 fw-semibold">No emails here</div>
          <div className="mt-1" style={{ fontSize: '0.85rem' }}>
            {category || priority || folder || search ? 'No emails match this filter' : 'Click Sync to fetch your emails'}
          </div>
        </div>
      ) : isSemanticResult ? (
        <div>
          {items.map(email => (
            <EmailCard key={email.id} email={email} />
          ))}
        </div>
      ) : viewMode === 'threads' ? (
        <div>
          {items.map((thread, i) => (
            <ThreadCard key={i} thread={thread} />
          ))}
        </div>
      ) : (
        <div>
          {items.map(email => (
            <EmailCard key={email.id} email={email} />
          ))}
        </div>
      )}
    </div>
  )
}
