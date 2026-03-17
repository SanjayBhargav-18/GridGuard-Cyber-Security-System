import React, { useState } from 'react'
import { Lock, ChevronLeft, ChevronRight, Download } from 'lucide-react'

const ACTION_COLORS = {
  LOGIN:             { color: '#60a5fa', bg: 'rgba(96,165,250,0.1)' },
  NODE_ISOLATED:     { color: 'var(--red)',   bg: 'rgba(239,68,68,0.1)' },
  NODE_RESTORED:     { color: 'var(--green)', bg: 'rgba(16,185,129,0.1)' },
  ATTACK_SIMULATION: { color: 'var(--amber)', bg: 'rgba(245,158,11,0.1)' },
  THREAT_DETECTED:   { color: '#f97316',      bg: 'rgba(249,115,22,0.1)' },
}

function getActionStyle(action) {
  const key = Object.keys(ACTION_COLORS).find((k) => action?.toUpperCase().includes(k)) || 'LOGIN'
  return ACTION_COLORS[key] || { color: 'var(--text2)', bg: 'transparent' }
}

const PAGE_SIZE = 20

export default function AuditLog({ entries }) {
  const [page, setPage] = useState(0)
  const totalPages = Math.ceil((entries?.length || 0) / PAGE_SIZE)
  const pageEntries = (entries || []).slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE)

  const exportCsv = () => {
    const headers = ['Timestamp', 'Action', 'Actor', 'Node', 'Details']
    const rows = pageEntries.map((e) => [
      e.timestamp,
      e.action,
      e.actor,
      e.node_id || '',
      typeof e.details === 'object' ? JSON.stringify(e.details) : (e.details || ''),
    ])
    const csv = [headers, ...rows].map((r) => r.map((v) => `"${v}"`).join(',')).join('\n')
    const blob = new Blob([csv], { type: 'text/csv' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `gridguard_audit_${Date.now()}.csv`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div>
      {/* Immutable banner */}
      <div style={{
        background: 'rgba(124,58,237,0.1)',
        border: '1px solid rgba(124,58,237,0.3)',
        borderRadius: '10px',
        padding: '12px 16px',
        display: 'flex',
        alignItems: 'center',
        gap: '10px',
        marginBottom: '20px',
      }}>
        <Lock size={16} color="var(--accent2)" />
        <span style={{ fontSize: '13px', color: 'var(--text)', fontWeight: '500' }}>
          🔒 Immutable Audit Trail — All entries are cryptographically logged and cannot be modified
        </span>
      </div>

      {/* Controls */}
      <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: '12px' }}>
        <button
          onClick={exportCsv}
          style={{
            background: 'var(--surface)',
            border: '1px solid var(--border)',
            borderRadius: '7px',
            color: 'var(--text)',
            fontSize: '12px',
            padding: '6px 14px',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
          }}
        >
          <Download size={13} />
          Export CSV
        </button>
      </div>

      {/* Table */}
      <div style={{ overflowX: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
          <thead>
            <tr style={{ borderBottom: '1px solid var(--border)' }}>
              {['Timestamp', 'Action', 'Actor', 'Node', 'Details'].map((h) => (
                <th key={h} style={{ padding: '10px 14px', textAlign: 'left', color: 'var(--text2)', fontWeight: '600', fontSize: '12px' }}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {pageEntries.length === 0 && (
              <tr>
                <td colSpan={5} style={{ textAlign: 'center', padding: '40px', color: 'var(--text2)' }}>
                  No audit entries yet.
                </td>
              </tr>
            )}
            {pageEntries.map((entry, i) => {
              const as = getActionStyle(entry.action)
              return (
                <tr key={entry.id || i} style={{ borderBottom: '1px solid var(--border)', transition: 'background 0.1s' }}>
                  <td style={{ padding: '10px 14px', color: 'var(--text2)', whiteSpace: 'nowrap', fontSize: '12px' }}>
                    {entry.timestamp ? new Date(entry.timestamp).toLocaleString() : '—'}
                  </td>
                  <td style={{ padding: '10px 14px' }}>
                    <span style={{
                      background: as.bg,
                      color: as.color,
                      padding: '2px 8px',
                      borderRadius: '4px',
                      fontSize: '11px',
                      fontWeight: '700',
                      textTransform: 'uppercase',
                    }}>{entry.action}</span>
                  </td>
                  <td style={{ padding: '10px 14px', color: 'var(--text)' }}>{entry.actor}</td>
                  <td style={{ padding: '10px 14px', color: 'var(--accent)', fontSize: '12px' }}>
                    {entry.node_id || '—'}
                  </td>
                  <td style={{ padding: '10px 14px', color: 'var(--text2)', maxWidth: '280px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', fontSize: '12px' }}>
                    {typeof entry.details === 'object'
                      ? JSON.stringify(entry.details)
                      : (entry.details || '—')}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '12px', marginTop: '16px' }}>
          <button
            onClick={() => setPage((p) => Math.max(0, p - 1))}
            disabled={page === 0}
            style={pageBtnStyle}
          >
            <ChevronLeft size={16} />
          </button>
          <span style={{ fontSize: '13px', color: 'var(--text2)' }}>
            Page {page + 1} of {totalPages}
          </span>
          <button
            onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
            disabled={page >= totalPages - 1}
            style={pageBtnStyle}
          >
            <ChevronRight size={16} />
          </button>
        </div>
      )}
    </div>
  )
}

const pageBtnStyle = {
  background: 'var(--surface)',
  border: '1px solid var(--border)',
  borderRadius: '7px',
  color: 'var(--text)',
  padding: '6px 10px',
  cursor: 'pointer',
  display: 'flex',
  alignItems: 'center',
}
