import React from 'react'
import talariaImg from '../assets/talaria_transparent.png'
import { NavLink } from 'react-router-dom'

// ============================================================
// Hermes - Sidebar Navigation
// Modern dark sidebar with gold accents
// ============================================================

const FireBoots = () => (
  <svg width="160" height="130" viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <linearGradient id="gold" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stopColor="#F5D070"/>
        <stop offset="100%" stopColor="#B8730A"/>
      </linearGradient>
      <linearGradient id="fire" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor="#FFD700"/>
        <stop offset="100%" stopColor="#FF4500"/>
      </linearGradient>
    </defs>

    {/* WING - stroke style like reference, large and sweeping */}
    {/* Wing body/membrane */}
    <path d="M42 50 C32 38 18 26 4 14 C10 18 22 28 36 42 C38 44 40 46 42 50 Z"
      fill="url(#gold)"/>
    <path d="M42 58 C30 48 16 40 4 34 C10 37 24 46 40 58 Z"
      fill="url(#gold)" opacity="0.82"/>
    <path d="M42 65 C32 58 18 54 6 52 C12 54 26 60 41 68 Z"
      fill="url(#gold)" opacity="0.62"/>
    {/* Wing strokes - feather lines like the reference */}
    <path d="M42 50 C32 38 18 26 4 14" stroke="#F5D070" strokeWidth="2" strokeLinecap="round" fill="none"/>
    <path d="M42 57 C30 47 15 39 4 34" stroke="#D4A843" strokeWidth="1.5" strokeLinecap="round" fill="none" opacity="0.7"/>
    <path d="M42 64 C32 57 18 52 6 50" stroke="#C09030" strokeWidth="1" strokeLinecap="round" fill="none" opacity="0.5"/>

    {/* ANKLE - vertical, slightly tapered */}
    <path d="M42 22 C40 22 38 23 38 26 L38 68 C38 70 40 72 42 72 C44 72 46 70 46 68 L46 26 C46 23 44 22 42 22 Z"
      fill="url(#gold)"/>

    {/* FOOT - horizontal, extends right from ankle bottom */}
    <path d="M38 65 L38 78 C38 82 41 85 45 85 L88 85 C96 85 100 80 98 76 C96 72 90 70 84 70 L46 70 L46 65 Z"
      fill="url(#gold)"/>

    {/* Toe cap - rounded right end */}
    <path d="M88 70 C94 70 100 73 100 78 C100 83 95 86 88 86 L88 70 Z"
      fill="url(#gold)"/>

    {/* Sole - darker strip at bottom */}
    <rect x="38" y="84" width="58" height="5" rx="2.5" fill="#8B5E20"/>

    {/* Ankle straps */}
    <rect x="38" y="40" width="8" height="5" rx="2.5" fill="#7A4E10" opacity="0.6"/>
    <rect x="38" y="54" width="8" height="4" rx="2" fill="#7A4E10" opacity="0.45"/>

    {/* FLAMES - coming down from sole */}
    <path d="M55 90 C52 98 54 108 58 105 C55 101 57 96 55 90 Z" fill="url(#fire)"/>
    <path d="M55 90 C53 96 56 103 59 101 C57 97 58 94 56 90 Z" fill="#FFE566" opacity="0.9"/>
    <path d="M68 90 C65 98 67 108 71 105 C68 101 70 96 68 90 Z" fill="url(#fire)"/>
    <path d="M68 90 C66 96 69 103 72 101 C70 97 71 94 69 90 Z" fill="#FFE566" opacity="0.9"/>
  </svg>
)

export default function Sidebar({ email }) {

  const navItems = [
    { to: '/dashboard',                          icon: 'bi-inbox',              label: 'Inbox'           },
    { to: '/dashboard?category=Action Required', icon: 'bi-exclamation-circle', label: 'Action Required' },
    { to: '/dashboard?category=Meeting',         icon: 'bi-calendar-event',     label: 'Meetings'        },
    { to: '/dashboard?priority=High',            icon: 'bi-fire',               label: 'High Priority'   },
    { to: '/dashboard?category=Notification',    icon: 'bi-bell',               label: 'Notifications'   },
    { to: '/dashboard?category=Junk',            icon: 'bi-trash',              label: 'Junk'            },
  ]

  const folderItems = [
    { to: '/dashboard?folder=JIRA',       icon: 'bi-kanban',       label: 'JIRA'       },
    { to: '/dashboard?folder=AutoTest',   icon: 'bi-robot',        label: 'AutoTest'   },
    { to: '/dashboard?folder=GitLab',     icon: 'bi-git',          label: 'GitLab'     },
    { to: '/dashboard?folder=Confluence', icon: 'bi-journal-text', label: 'Confluence' },
  ]

  return (
    <div className="hermes-sidebar">

      {/* Logo */}
      <div className="hermes-logo">
        <div style={{ display: 'flex', alignItems: 'flex-end', gap: '10px', paddingBottom: '2px' }}>
          <img
            src={talariaImg}
            alt="Talaria"
            style={{
              width: '40px',
              marginBottom: '20px',
              filter: 'hue-rotate(195deg) saturate(1.5) brightness(1.1) drop-shadow(0 2px 8px rgba(212,168,67,0.3))',
            }}
          />
          <div>
            <div style={{ fontSize: '1.6rem', fontWeight: 700, color: '#D4A843', letterSpacing: '-0.5px' }}>Hermes</div>
            <div className="logo-subtitle">AI Mail</div>
          </div>
        </div>
      </div>

      {/* User */}
      {email && (
        <div className="user-pill">
          <i className="bi bi-person-circle" style={{ fontSize: '1rem', color: 'rgba(255,255,255,0.4)' }}></i>
          <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{email}</span>
        </div>
      )}

      {/* Main nav */}
      <div className="nav-section-label">Mail</div>
      <ul className="nav flex-column">
        {navItems.map(item => (
          <li key={item.to} className="nav-item">
            <NavLink
              to={item.to}
              className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
              end={item.to === '/dashboard'}
            >
              <i className={`bi ${item.icon}`}></i>
              <span>{item.label}</span>
            </NavLink>
          </li>
        ))}
      </ul>

      {/* Folders */}
      <div className="nav-section-label" style={{ marginTop: '8px' }}>Folders</div>
      <ul className="nav flex-column">
        {folderItems.map(item => (
          <li key={item.to} className="nav-item">
            <NavLink
              to={item.to}
              className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
            >
              <i className={`bi ${item.icon}`}></i>
              <span>{item.label}</span>
            </NavLink>
          </li>
        ))}
      </ul>

      {/* Footer */}

      <div className="sidebar-footer">Hermes v1.0 &nbsp;·&nbsp; Local AI</div>
    </div>
  )
}
