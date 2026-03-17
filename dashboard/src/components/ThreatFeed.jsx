import React from 'react'
import { ShieldAlert, ShieldCheck } from 'lucide-react'

const SEVERITY_STYLES = {
  CRITICAL: { bg: 'rgba(239,68,68,0.15)',  color: '#ef4444', label: 'CRITICAL' },
  HIGH:     { bg: 'rgba(249,115,22,0.15)', color: '#f97316', label: 'HIGH' },
  MEDIUM:   { bg: 'rgba(245,158,11,0.15)', color: '#f59e0b', label: 'MEDIUM' },
}

function timeAgo(isoTimestamp) {
  const diff = Math.floor((Date.now() - new Date(isoTimestamp).getTime()) / 1000)
  if (diff < 60) return `${diff}s ago`
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`
  return new Date(isoTimestamp).toLocaleDateString()
}

function ThreatCard({ threat, isNew }) {
  const sv = SEVERITY_STYLES[threat.severity] || SEVERITY_STYLES.HIGH
  const explanation = Array.isArray(threat.shap_explanation) ? threat.shap_explanation : []
  const topTwo = explanation.slice(0, 2)

  return (
    <div
      style={{
        background: 'var(--surface)',
        border: `1px solid ${sv.color}33`,
        borderLeft: `3px solid ${sv.color}`,
        borderRadius: '10px',
        padding: '14px 16px',
        marginBottom: '10px',
      }}
      className={isNew ? 'slide-in threat-flash' : 'slide-in'}
    >
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <span style={{
            background: sv.bg,
            color: sv.color,
            fontSize: '10px',
            fontWeight: '700',
            padding: '2px 7px',
            borderRadius: '4px',
            textTransform: 'uppercase',
          }}>{sv.label}</span>
          <span style={{ fontWeight: '700', fontSize: '15px' }}>
            {threat.node_id} — {threat.attack_type}
          </span>
        </div>
        <span style={{ fontSize: '11px', color: 'var(--text2)', whiteSpace: 'nowrap', marginLeft: '8px' }}>
          {timeAgo(threat.timestamp || threat.created_at)}
        </span>
      </div>

      {/* Confidence bar */}
      <div style={{ marginBottom: '8px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
          <span style={{ fontSize: '11px', color: 'var(--text2)' }}>Confidence</span>
          <span style={{ fontSize: '12px', fontWeight: '600', color: sv.color }}>{threat.confidence}%</span>
        </div>
        <div style={{ background: 'var(--bg2)', borderRadius: '99px', height: '4px', overflow: 'hidden' }}>
          <div style={{
            background: sv.color,
            width: `${Math.min(100, threat.confidence || 0)}%`,
            height: '100%',
            borderRadius: '99px',
            transition: 'width 0.3s ease',
          }} />
        </div>
      </div>

      {/* SHAP explanation */}
      {topTwo.length > 0 && (
        <div style={{ marginBottom: '8px' }}>
          {topTwo.map((ex, i) => {
            const pct = ex.baseline > 0 ? (((ex.value - ex.baseline) / ex.baseline) * 100).toFixed(1) : '—'
            const sign = ex.value > ex.baseline ? '+' : ''
            return (
              <div key={i} style={{ fontSize: '12px', color: 'var(--text2)', marginBottom: '2px' }}>
                <span style={{ color: 'var(--accent)', fontWeight: '600' }}>{ex.feature}</span>
                {': '}
                <span style={{ color: ex.value > ex.baseline ? '#ef4444' : '#10b981' }}>
                  {sign}{pct}% above baseline
                </span>
                {' '}&bull;{' '}
                <span>value: {Number(ex.value).toFixed(2)}</span>
              </div>
            )
          })}
        </div>
      )}

      {/* Auto action */}
      <div style={{ fontSize: '11px', color: 'var(--text2)', fontStyle: 'italic' }}>
        {threat.auto_action || 'Node auto-isolated • Audit logged'}
      </div>
    </div>
  )
}

export default function ThreatFeed({ threats }) {
  if (!threats || threats.length === 0) {
    return (
      <div style={{ textAlign: 'center', padding: '60px 20px' }}>
        <ShieldCheck size={40} color="var(--green)" style={{ marginBottom: '12px' }} />
        <p style={{ color: 'var(--green)', fontWeight: '600', fontSize: '16px' }}>No threats detected.</p>
        <p style={{ color: 'var(--text2)', marginTop: '6px', fontSize: '14px' }}>Grid operating normally.</p>
      </div>
    )
  }

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}>
        <ShieldAlert size={18} color="var(--red)" />
        <h3 style={{ fontSize: '15px', fontWeight: '600' }}>Real-Time Threat Feed</h3>
        <span style={{
          background: 'rgba(239,68,68,0.15)',
          color: 'var(--red)',
          fontSize: '11px',
          fontWeight: '700',
          padding: '2px 7px',
          borderRadius: '99px',
        }}>{threats.length} detected</span>
      </div>
      <div style={{ maxHeight: '600px', overflowY: 'auto' }}>
        {threats.map((threat, i) => (
          <ThreatCard key={threat.id || i} threat={threat} isNew={i === 0} />
        ))}
      </div>
    </div>
  )
}
