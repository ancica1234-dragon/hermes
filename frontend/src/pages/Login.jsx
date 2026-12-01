import React, { useState, useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { authAPI } from '../utils/api.js'

// ============================================================
// Hermes - Login Page (Device Code Flow)
// No app registration needed — works with MFA and SAIC accounts
// ============================================================

const POLL_INTERVAL = 5000  // poll every 5 seconds

export default function Login({ onLogin }) {
  const navigate                      = useNavigate()
  const [step, setStep]               = useState('idle')   // idle | loading | waiting | success | error
  const [deviceCode, setDeviceCode]   = useState(null)     // { user_code, verification_uri, message }
  const [copied, setCopied]           = useState(false)
  const [error, setError]             = useState(null)
  const [dots, setDots]               = useState('')
  const pollRef                       = useRef(null)
  const dotsRef                       = useRef(null)

  // Animate waiting dots
  useEffect(() => {
    if (step === 'waiting') {
      dotsRef.current = setInterval(() => {
        setDots(d => d.length >= 3 ? '' : d + '.')
      }, 500)
    } else {
      clearInterval(dotsRef.current)
      setDots('')
    }
    return () => clearInterval(dotsRef.current)
  }, [step])

  // Cleanup polling on unmount
  useEffect(() => {
    return () => {
      clearInterval(pollRef.current)
    }
  }, [])

  const handleStart = async () => {
    setStep('loading')
    setError(null)
    try {
      const resp = await authAPI.startDeviceCode()
      setDeviceCode(resp.data)
      setStep('waiting')
      startPolling()
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to start login. Is the backend running?')
      setStep('error')
    }
  }

  const startPolling = () => {
    pollRef.current = setInterval(async () => {
      try {
        const resp = await authAPI.pollDeviceCode()
        if (resp.data.authenticated) {
          clearInterval(pollRef.current)
          setStep('success')
          setTimeout(() => {
            onLogin()
            navigate('/dashboard')
          }, 1000)
        }
      } catch (err) {
        clearInterval(pollRef.current)
        const detail = err.response?.data?.detail || 'Login failed.'
        setError(detail)
        setStep('error')
      }
    }, POLL_INTERVAL)
  }

  const handleCopy = () => {
    if (deviceCode?.user_code) {
      navigator.clipboard.writeText(deviceCode.user_code)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    }
  }

  const handleReset = () => {
    clearInterval(pollRef.current)
    setStep('idle')
    setDeviceCode(null)
    setError(null)
  }

  return (
    <div
      className="d-flex justify-content-center align-items-center"
      style={{ minHeight: '100vh', background: 'linear-gradient(135deg, #1A2E4A 0%, #2E4E7A 100%)' }}
    >
      <div className="card shadow-lg" style={{ width: '460px', border: 'none', borderRadius: '16px' }}>
        <div className="card-body p-5">

          {/* Logo */}
          <div className="text-center mb-4">
            <div style={{ fontSize: '3.5rem' }}>🪶</div>
            <h3 className="fw-bold mt-1" style={{ color: '#1A2E4A' }}>Hermes</h3>
            <p className="text-muted mb-0" style={{ fontSize: '0.88rem' }}>AI Email Organizer</p>
          </div>

          {/* ── IDLE ──────────────────────────────────────── */}
          {step === 'idle' && (
            <div>
              <p className="text-muted text-center mb-4" style={{ fontSize: '0.88rem', lineHeight: '1.6' }}>
                Hermes will connect to your Outlook account.
                <br />
                Connect your email account to get started.
              </p>
              <button
                className="btn btn-lg w-100 fw-semibold"
                style={{ backgroundColor: '#1A2E4A', color: 'white', borderRadius: '10px' }}
                onClick={handleStart}
              >
                <i className="bi bi-microsoft me-2"></i>Connect with Microsoft
                <div style={{ fontSize: "0.7rem", fontWeight: "normal", opacity: 0.8 }}>Outlook, Hotmail, SAIC work accounts</div>
              </button>

              <div className="d-flex align-items-center my-3">
                <hr style={{ flex: 1 }} />
                <span className="px-2 text-muted" style={{ fontSize: "0.8rem" }}>or</span>
                <hr style={{ flex: 1 }} />
              </div>
              <button
                className="btn btn-lg w-100 fw-semibold"
                style={{ backgroundColor: "white", color: "#444", border: "1px solid #ddd", borderRadius: "10px" }}
                onClick={() => window.location.href = "http://localhost:8000/auth/google/login"}
              >
                <span style={{ marginRight: "8px", fontWeight: "bold", color: "#4285F4" }}>G</span>
                Connect with Google
                <div style={{ fontSize: "0.7rem", fontWeight: "normal", color: "#888" }}>Gmail accounts - requires one-time setup, see README</div>
              </button>
              <div className="text-center mt-2">
                <small className="text-muted" style={{ fontSize: "0.75rem" }}>
                  <a href="https://github.com/ancica1234-dragon/hermes#gmail-setup" target="_blank" rel="noreferrer">How to set up Gmail login</a>
                </small>
              </div>
            </div>
          )}

          {/* ── LOADING ───────────────────────────────────── */}
          {step === 'loading' && (
            <div className="text-center py-3">
              <span className="spinner-border" style={{ color: '#1A2E4A' }}></span>
              <div className="mt-3 text-muted">Contacting Microsoft...</div>
            </div>
          )}

          {/* ── WAITING ───────────────────────────────────── */}
          {step === 'waiting' && deviceCode && (
            <div>
              <div className="alert" style={{ background: '#EEF4FF', border: '1px solid #4A90D9', borderRadius: '10px' }}>
                <div className="text-center mb-3">
                  <small className="text-muted fw-bold" style={{ letterSpacing: '0.05em' }}>STEP 1 — Go to this URL</small>
                  <div className="mt-1">
                    <a
                      href={deviceCode.verification_uri}
                      target="_blank"
                      rel="noreferrer"
                      className="fw-bold"
                      style={{ fontSize: '1rem', color: '#1A2E4A' }}
                    >
                      {deviceCode.verification_uri}
                    </a>
                  </div>
                </div>

                <div className="text-center">
                  <small className="text-muted fw-bold" style={{ letterSpacing: '0.05em' }}>STEP 2 — Enter this code</small>
                  <div className="d-flex justify-content-center align-items-center gap-2 mt-2">
                    <div style={{
                      fontFamily: 'monospace',
                      fontSize: '2rem',
                      fontWeight: 'bold',
                      letterSpacing: '0.3em',
                      color: '#1A2E4A',
                      background: 'white',
                      padding: '8px 20px',
                      borderRadius: '8px',
                      border: '2px solid #4A90D9'
                    }}>
                      {deviceCode.user_code}
                    </div>
                    <button
                      className="btn btn-sm btn-outline-secondary"
                      onClick={handleCopy}
                      title="Copy code"
                    >
                      <i className={`bi ${copied ? 'bi-check' : 'bi-clipboard'}`}></i>
                    </button>
                  </div>
                </div>
              </div>

              <div className="text-center mt-3">
                <span className="spinner-border spinner-border-sm me-2" style={{ color: '#1A2E4A' }}></span>
                <span className="text-muted" style={{ fontSize: '0.88rem' }}>
                  Waiting for you to sign in{dots}
                </span>
              </div>

              <div className="text-center mt-3">
                <button className="btn btn-sm btn-outline-secondary" onClick={handleReset}>
                  Start over
                </button>
              </div>
            </div>
          )}

          {/* ── SUCCESS ───────────────────────────────────── */}
          {step === 'success' && (
            <div className="text-center py-3">
              <div style={{ fontSize: '3rem' }}>✅</div>
              <div className="mt-2 fw-semibold" style={{ color: '#1A2E4A' }}>Connected!</div>
              <div className="text-muted mt-1" style={{ fontSize: '0.88rem' }}>Redirecting to inbox...</div>
            </div>
          )}

          {/* ── ERROR ─────────────────────────────────────── */}
          {step === 'error' && (
            <div>
              <div className="alert alert-danger py-2 px-3" style={{ fontSize: '0.85rem', borderRadius: '8px' }}>
                <i className="bi bi-exclamation-triangle me-2"></i>{error}
              </div>
              <button
                className="btn w-100 mt-2"
                style={{ backgroundColor: '#1A2E4A', color: 'white', borderRadius: '10px' }}
                onClick={handleReset}
              >
                Try Again
              </button>
            </div>
          )}

          {/* Feature pills */}
          {(step === 'idle' || step === 'error') && (
            <div className="d-flex justify-content-center gap-2 mt-4 flex-wrap">
              {[
                { icon: 'bi-cpu',         label: 'Local AI'          },
                { icon: 'bi-shield-lock', label: 'MFA supported'     },
                { icon: 'bi-lightning',   label: 'Powered by Ollama' },
              ].map(f => (
                <span key={f.label} className="badge"
                  style={{ background: '#f0f0f0', color: '#555', fontWeight: 'normal', fontSize: '0.75rem' }}>
                  <i className={`bi ${f.icon} me-1`}></i>{f.label}
                </span>
              ))}
            </div>
          )}

          <div className="text-center mt-3" style={{ fontSize: '0.7rem', color: '#bbb' }}>
            Talaria v1.0.0 — Named after the winged sandals of Hermes
          </div>
        </div>
      </div>
    </div>
  )
}
