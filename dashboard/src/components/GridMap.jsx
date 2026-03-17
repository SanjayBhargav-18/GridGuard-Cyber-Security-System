import React, { useState } from 'react'
import { Cpu, Zap } from 'lucide-react'

const STATUS_STYLES = {
  normal:   { border: '2px solid var(--green)',  label: { background: 'rgba(16,185,129,0.15)', color: 'var(--green)' } },
  warning:  { border: '2px solid var(--amber)',  label: { background: 'rgba(245,158,11,0.15)',  color: 'var(--amber)' } },
  isolated: { border: '2px solid var(--red)',    label: { background: 'rgba(239,68,68,0.15)',   color: 'var(--red)',   pulseClass: 'pulse-ring' } },
  fault:    { border: '2px solid #f97316',       label: { background: 'rgba(249,115,22,0.15)',  color: '#f97316' } },
}

function getStatusStyle(status) {
  return STATUS_STYLES[status] || STATUS_STYLES.normal
}

function NodeCard({ node, canAdmin, onIsolate, onRestore }) {
  const [showMenu, setShowMenu] = useState(false)
  const reading = node.last_reading || {}
  const statusInfo = getStatusStyle(node.status)

  return (
    <div
      style={{
        background: 'var(--surface)',
        border: statusInfo.border,
        borderRadius: '12px',
        padding: '16px',
        cursor: canAdmin ? 'pointer' : 'default',
        position: 'relative',
        transition: 'transform 0.1s',
      }}
      className={node.status === 'isolated' ? 'pulse-ring' : ''}
      onClick={() => canAdmin && setShowMenu((v) => !v)}
    >
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Cpu size={16} color="var(--accent)" />
          <span style={{ fontWeight: '600', fontSize: '14px' }}>{node.node_id}</span>
        </div>
        <span style={{
          fontSize: '11px',
          fontWeight: '600',
          padding: '2px 8px',
          borderRadius: '99px',
          textTransform: 'uppercase',
          ...statusInfo.label,
        }}>
          {node.status}
        </span>
      </div>

      {/* Sensor values */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
        {[
          { key: 'voltage',   unit: 'V',   label: 'Voltage' },
          { key: 'current',   unit: 'A',   label: 'Current' },
          { key: 'frequency', unit: 'Hz',  label: 'Freq' },
          { key: 'power_kw',  unit: 'kW',  label: 'Power' },
        ].map(({ key, unit, label }) => (
          <div key={key} style={{ background: 'var(--bg2)', borderRadius: '6px', padding: '6px 8px' }}>
            <div style={{ fontSize: '10px', color: 'var(--text2)' }}>{label}</div>
            <div style={{ fontSize: '13px', fontWeight: '600', color: 'var(--text)' }}>
              {reading[key] != null ? `${Number(reading[key]).toFixed(2)} ${unit}` : '—'}
            </div>
          </div>
        ))}
      </div>

      {/* Admin popup */}
      {showMenu && canAdmin && (
        <div
          style={{
            position: 'absolute',
            top: '100%',
            left: '0',
            right: '0',
            zIndex: 100,
            background: 'var(--surface2)',
            border: '1px solid var(--border)',
            borderRadius: '10px',
            padding: '10px',
            marginTop: '6px',
            display: 'flex',
            gap: '8px',
          }}
          onClick={(e) => e.stopPropagation()}
        >
          {node.status !== 'isolated' ? (
            <button
              style={actionBtnStyle('#ef4444')}
              onClick={() => { onIsolate(node.node_id); setShowMenu(false) }}
            >
              Isolate Node
            </button>
          ) : (
            <button
              style={actionBtnStyle('var(--green)')}
              onClick={() => { onRestore(node.node_id); setShowMenu(false) }}
            >
              Restore Node
            </button>
          )}
          <button
            style={actionBtnStyle('var(--text2)')}
            onClick={() => setShowMenu(false)}
          >
            Cancel
          </button>
        </div>
      )}
    </div>
  )
}

const actionBtnStyle = (color) => ({
  background: 'var(--bg2)',
  border: `1px solid ${color}`,
  borderRadius: '6px',
  color: color,
  fontSize: '12px',
  fontWeight: '600',
  padding: '6px 12px',
  cursor: 'pointer',
  flex: 1,
})

export default function GridMap({ nodes, onIsolate, onRestore, canAdmin }) {
  return (
    <div>
      {/* Live indicator */}
      <div style={{ display: 'flex', justifyContent: 'flex-end', alignItems: 'center', gap: '8px', marginBottom: '16px' }}>
        <span className="blink" style={{ display: 'inline-block', width: '8px', height: '8px', borderRadius: '50%', background: 'var(--green)' }} />
        <span style={{ fontSize: '12px', color: 'var(--green)', fontWeight: '600' }}>LIVE</span>
      </div>

      {/* 5×2 Grid */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(5, 1fr)',
        gap: '12px',
      }}>
        {nodes.map((node) => (
          <NodeCard
            key={node.node_id}
            node={node}
            canAdmin={canAdmin}
            onIsolate={onIsolate}
            onRestore={onRestore}
          />
        ))}
      </div>

      {nodes.length === 0 && (
        <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text2)' }}>
          <Zap size={32} style={{ marginBottom: '12px', opacity: 0.4 }} />
          <p>Waiting for node data...</p>
        </div>
      )}
    </div>
  )
}
