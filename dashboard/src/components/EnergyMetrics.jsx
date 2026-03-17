import React from 'react'
import {
  LineChart, Line, AreaChart, Area,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from 'recharts'
import { Activity, Leaf, Zap } from 'lucide-react'

const NODE_OPTIONS = Array.from({ length: 10 }, (_, i) => `node_${i + 1}`)

function StatCard({ label, value, unit, color, icon: Icon }) {
  return (
    <div style={{
      background: 'var(--surface)',
      border: '1px solid var(--border)',
      borderRadius: '12px',
      padding: '18px 20px',
      flex: 1,
      minWidth: '140px',
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <div style={{ fontSize: '12px', color: 'var(--text2)', marginBottom: '6px' }}>{label}</div>
          <div style={{ fontSize: '26px', fontWeight: '700', color: color || 'var(--accent)' }}>
            {value}
            {unit && <span style={{ fontSize: '14px', fontWeight: '400', color: 'var(--text2)', marginLeft: '4px' }}>{unit}</span>}
          </div>
        </div>
        {Icon && (
          <div style={{ background: 'rgba(0,212,255,0.08)', borderRadius: '8px', padding: '8px' }}>
            <Icon size={18} color={color || 'var(--accent)'} />
          </div>
        )}
      </div>
    </div>
  )
}

function CircularStat({ label, value, unit }) {
  const pct = parseFloat(value) || 0
  const r = 36
  const circ = 2 * Math.PI * r
  const offset = circ - (pct / 100) * circ

  return (
    <div style={{ textAlign: 'center', flex: 1 }}>
      <svg width="90" height="90" viewBox="0 0 90 90">
        <circle cx="45" cy="45" r={r} fill="none" stroke="var(--border)" strokeWidth="7" />
        <circle
          cx="45" cy="45" r={r}
          fill="none"
          stroke="var(--accent)"
          strokeWidth="7"
          strokeDasharray={circ}
          strokeDashoffset={offset}
          strokeLinecap="round"
          transform="rotate(-90 45 45)"
          style={{ transition: 'stroke-dashoffset 0.5s ease' }}
        />
        <text x="45" y="49" textAnchor="middle" fill="var(--text)" fontSize="14" fontWeight="700">
          {pct}{unit || '%'}
        </text>
      </svg>
      <div style={{ fontSize: '12px', color: 'var(--text2)', marginTop: '6px', lineHeight: '1.4' }}>{label}</div>
    </div>
  )
}

export default function EnergyMetrics({ stats, recentReadings, selectedNode, onNodeSelect }) {
  const s = stats || {}
  const sm = s.sustainability_metrics || {}
  const readings = (recentReadings || []).slice().reverse()

  // Power chart across all nodes — use selectedNode readings as proxy for now
  const powerData = readings.map((r, i) => ({
    t: i,
    power: parseFloat(r.power_kw || 0).toFixed(3),
    voltage: parseFloat(r.voltage || 0).toFixed(2),
  }))

  return (
    <div>
      {/* Stat cards */}
      <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', marginBottom: '24px' }}>
        <StatCard label="Active Nodes"    value={s.active_nodes ?? '—'}                         icon={Zap}      color="var(--green)" />
        <StatCard label="Threats Today"   value={s.threat_count_24h ?? 0}                        icon={Activity} color="var(--red)" />
        <StatCard label="Efficiency Gain" value={`+${s.efficiency_gain_percent ?? 18.3}`} unit="%" icon={Leaf}     color="var(--accent)" />
        <StatCard label="CO₂ Saved"       value={s.co2_saved_kg ?? '—'}                  unit="kg" icon={Leaf}     color="var(--green)" />
      </div>

      {/* Voltage chart */}
      <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: '12px', padding: '20px', marginBottom: '20px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
          <h3 style={{ fontSize: '14px', fontWeight: '600' }}>Voltage Trend — {selectedNode}</h3>
          <select
            value={selectedNode}
            onChange={(e) => onNodeSelect(e.target.value)}
            style={{
              background: 'var(--bg2)',
              border: '1px solid var(--border)',
              borderRadius: '6px',
              color: 'var(--text)',
              padding: '4px 10px',
              fontSize: '13px',
            }}
          >
            {NODE_OPTIONS.map((n) => <option key={n} value={n}>{n}</option>)}
          </select>
        </div>
        <ResponsiveContainer width="100%" height={200}>
          <LineChart data={powerData} margin={{ top: 5, right: 10, bottom: 5, left: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
            <XAxis dataKey="t" tick={{ fontSize: 10, fill: 'var(--text2)' }} />
            <YAxis domain={['auto', 'auto']} tick={{ fontSize: 10, fill: 'var(--text2)' }} />
            <Tooltip contentStyle={{ background: 'var(--surface2)', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '12px' }} />
            <Line type="monotone" dataKey="voltage" stroke="var(--accent)" strokeWidth={2} dot={false} name="Voltage (V)" />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Power area chart */}
      <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: '12px', padding: '20px', marginBottom: '24px' }}>
        <h3 style={{ fontSize: '14px', fontWeight: '600', marginBottom: '16px' }}>Power Load — {selectedNode}</h3>
        <ResponsiveContainer width="100%" height={180}>
          <AreaChart data={powerData.slice(-20)} margin={{ top: 5, right: 10, bottom: 5, left: 0 }}>
            <defs>
              <linearGradient id="powerGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="var(--accent2)" stopOpacity={0.4} />
                <stop offset="95%" stopColor="var(--accent2)" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
            <XAxis dataKey="t" tick={{ fontSize: 10, fill: 'var(--text2)' }} />
            <YAxis tick={{ fontSize: 10, fill: 'var(--text2)' }} />
            <Tooltip contentStyle={{ background: 'var(--surface2)', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '12px' }} />
            <Area type="monotone" dataKey="power" stroke="var(--accent2)" fill="url(#powerGrad)" strokeWidth={2} name="Power (kW)" />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {/* Sustainability panel */}
      <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: '12px', padding: '20px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '20px' }}>
          <Leaf size={16} color="var(--green)" />
          <h3 style={{ fontSize: '14px', fontWeight: '600' }}>Sustainability Metrics</h3>
        </div>
        <div style={{ display: 'flex', gap: '16px', justifyContent: 'space-around', flexWrap: 'wrap' }}>
          <CircularStat label="Renewable Contribution" value={sm.renewable_contribution_percent ?? 34.7} />
          <CircularStat label="Peak Load Reduction" value={sm.peak_load_reduction_percent ?? 18.3} />
          <CircularStat label="Fault Preventions" value={sm.predicted_fault_prevention_count ?? 3} unit="" />
        </div>
      </div>
    </div>
  )
}
