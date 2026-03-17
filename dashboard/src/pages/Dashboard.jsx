import React, { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { socket } from '../api/client'
import api from '../api/client'
import GridMap from '../components/GridMap'
import ThreatFeed from '../components/ThreatFeed'
import EnergyMetrics from '../components/EnergyMetrics'
import AuditLog from '../components/AuditLog'
import { LogOut, Shield, Zap, X } from 'lucide-react'

const TABS = ['Grid Map', 'Threats', 'Energy', 'Audit Log']
const NODE_IDS = Array.from({ length: 10 }, (_, i) => `node_${i + 1}`)
const ATTACK_TYPES = ['ddos', 'false_injection', 'replay', 'equipment_fault']

// Web Audio API beep
function playBeep() {
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)()
    const osc = ctx.createOscillator()
    const gain = ctx.createGain()
    osc.connect(gain)
    gain.connect(ctx.destination)
    osc.frequency.value = 880
    gain.gain.setValueAtTime(0.3, ctx.currentTime)
    gain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.4)
    osc.start(ctx.currentTime)
    osc.stop(ctx.currentTime + 0.4)
  } catch (e) { /* silent */ }
}

export default function Dashboard() {
  const { user, logout, isRole } = useAuth()
  const navigate = useNavigate()

  const [activeTab, setActiveTab] = useState(0)
  const [nodes, setNodes] = useState([])
  const [threats, setThreats] = useState([])
  const [auditLog, setAuditLog] = useState([])
  const [stats, setStats] = useState({})
  const [selectedNode, setSelectedNode] = useState('node_1')
  const [nodeReadings, setNodeReadings] = useState([])
  const [showSimModal, setShowSimModal] = useState(false)
  const [simNode, setSimNode] = useState('node_7')
  const [simAttack, setSimAttack] = useState('ddos')
  const [simLoading, setSimLoading] = useState(false)
  const [simMsg, setSimMsg] = useState('')

  const isAdmin = isRole('security_admin')
  const hasThreats = threats.length > 0

  // ── Initial data load ─────────────────────────────────────────────
  const loadData = useCallback(async () => {
    try {
      const [nodesRes, statsRes] = await Promise.all([
        api.get('/api/grid/nodes'),
        api.get('/api/stats/energy'),
      ])
      setNodes(nodesRes.data)
      setStats(statsRes.data)
    } catch (e) {
      console.error('Failed to load nodes/stats', e)
    }

    if (isAdmin) {
      try {
        const threatsRes = await api.get('/api/threats?limit=50')
        setThreats(threatsRes.data)
      } catch (e) { console.error('Failed to load threats', e) }
      try {
        const auditRes = await api.get('/api/audit?limit=200')
        setAuditLog(auditRes.data)
      } catch (e) { console.error('Failed to load audit', e) }
    }
  }, [isAdmin])

  const loadNodeReadings = useCallback(async (nodeId) => {
    try {
      const res = await api.get(`/api/grid/nodes/${nodeId}/readings?limit=50`)
      setNodeReadings(res.data)
    } catch (e) { console.error('Failed to load readings', e) }
  }, [])

  useEffect(() => {
    loadData()
  }, [loadData])

  useEffect(() => {
    loadNodeReadings(selectedNode)
  }, [selectedNode, loadNodeReadings])

  // ── WebSocket ─────────────────────────────────────────────────────
  useEffect(() => {
    socket.connect()
    socket.emit('request_full_state')

    socket.on('full_state', (data) => {
      if (data.nodes) setNodes(data.nodes)
      if (data.recent_threats) setThreats((prev) => {
        const ids = new Set(prev.map((t) => t.id))
        const newOnes = data.recent_threats.filter((t) => !ids.has(t.id))
        return [...newOnes, ...prev]
      })
    })

    socket.on('new_threat', (threat) => {
      playBeep()
      setThreats((prev) => [threat, ...prev.slice(0, 49)])
    })

    socket.on('sensor_update', ({ node_id, data }) => {
      setNodes((prev) =>
        prev.map((n) =>
          n.node_id === node_id
            ? { ...n, last_reading: data, status: data.status !== 'normal' ? data.status : n.status }
            : n
        )
      )
    })

    socket.on('node_status_change', ({ node_id, new_status }) => {
      setNodes((prev) =>
        prev.map((n) => (n.node_id === node_id ? { ...n, status: new_status } : n))
      )
    })

    return () => {
      socket.off('full_state')
      socket.off('new_threat')
      socket.off('sensor_update')
      socket.off('node_status_change')
      socket.disconnect()
    }
  }, [])

  // ── Node actions ──────────────────────────────────────────────────
  const handleIsolate = async (nodeId) => {
    try {
      await api.post(`/api/grid/nodes/${nodeId}/isolate`)
      setNodes((prev) => prev.map((n) => n.node_id === nodeId ? { ...n, status: 'isolated' } : n))
    } catch (e) { alert('Failed to isolate node') }
  }

  const handleRestore = async (nodeId) => {
    try {
      await api.post(`/api/grid/nodes/${nodeId}/restore`)
      setNodes((prev) => prev.map((n) => n.node_id === nodeId ? { ...n, status: 'normal' } : n))
    } catch (e) { alert('Failed to restore node') }
  }

  // ── Simulate attack ───────────────────────────────────────────────
  const handleSimulate = async () => {
    setSimLoading(true)
    setSimMsg('')
    try {
      const res = await api.post('/api/threats/simulate', { node_id: simNode, attack_type: simAttack, duration: 15 })
      setSimMsg(res.data.message)
      setTimeout(() => { setShowSimModal(false); setSimMsg('') }, 2000)
    } catch (e) {
      setSimMsg(e.response?.data?.error || 'Simulation failed')
    } finally {
      setSimLoading(false)
    }
  }

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const roleBadgeColor = {
    operator: 'var(--green)',
    security_admin: 'var(--red)',
    auditor: 'var(--accent)',
  }[user?.role] || 'var(--text2)'

  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg)', display: 'flex', flexDirection: 'column' }}>
      {/* Navbar */}
      <nav style={{
        background: 'var(--surface)',
        borderBottom: '1px solid var(--border)',
        padding: '0 24px',
        height: '60px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        flexShrink: 0,
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <Zap size={22} color="var(--accent)" />
          <span style={{ fontWeight: '800', fontSize: '18px', letterSpacing: '1px', color: 'var(--accent)' }}>
            GridGuard
          </span>
        </div>

        <span style={{
          background: `${roleBadgeColor}22`,
          color: roleBadgeColor,
          border: `1px solid ${roleBadgeColor}55`,
          borderRadius: '99px',
          fontSize: '12px',
          fontWeight: '700',
          padding: '3px 12px',
          textTransform: 'uppercase',
        }}>
          {user?.role?.replace('_', ' ')}
        </span>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          {isAdmin && (
            <button
              onClick={() => setShowSimModal(true)}
              style={{
                background: 'rgba(239,68,68,0.15)',
                border: '1px solid var(--red)',
                borderRadius: '7px',
                color: 'var(--red)',
                fontSize: '12px',
                fontWeight: '600',
                padding: '6px 14px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
              }}
            >
              <Shield size={14} />
              Simulate Attack
            </button>
          )}
          <span style={{ fontSize: '13px', color: 'var(--text2)' }}>{user?.name}</span>
          <button
            onClick={handleLogout}
            style={{ background: 'transparent', border: '1px solid var(--border)', borderRadius: '7px', color: 'var(--text2)', padding: '6px 10px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '4px', fontSize: '12px' }}
          >
            <LogOut size={13} />
            Logout
          </button>
        </div>
      </nav>

      {/* Role notice + system status */}
      <div style={{
        background: hasThreats ? 'rgba(239,68,68,0.1)' : 'rgba(16,185,129,0.08)',
        borderBottom: `1px solid ${hasThreats ? 'rgba(239,68,68,0.3)' : 'rgba(16,185,129,0.2)'}`,
        padding: '8px 24px',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
      }}>
        <span style={{ fontSize: '12px', color: 'var(--text2)' }}>
          {isRole('operator') ? '👁 Read-only view — Contact security admin for actions' : ''}
          {isRole('auditor') ? '📋 Audit read-only view' : ''}
          {isAdmin ? '🔐 Full access — Security Admin' : ''}
        </span>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {hasThreats && (
            <span className="status-pulse" style={{ display: 'inline-block', width: '8px', height: '8px', borderRadius: '50%', background: 'var(--red)' }} />
          )}
          <span style={{
            fontSize: '13px',
            fontWeight: '700',
            color: hasThreats ? 'var(--red)' : 'var(--green)',
          }}>
            System Status: {hasThreats ? '⚠ THREAT DETECTED' : '✓ SECURE'}
          </span>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ background: 'var(--surface)', borderBottom: '1px solid var(--border)', padding: '0 24px', display: 'flex', gap: '0' }}>
        {TABS.map((tab, i) => (
          <button
            key={tab}
            onClick={() => setActiveTab(i)}
            style={{
              background: 'transparent',
              border: 'none',
              borderBottom: activeTab === i ? '2px solid var(--accent)' : '2px solid transparent',
              color: activeTab === i ? 'var(--accent)' : 'var(--text2)',
              fontWeight: activeTab === i ? '600' : '400',
              fontSize: '14px',
              padding: '14px 20px',
              cursor: 'pointer',
              transition: 'color 0.2s',
            }}
          >
            {tab}
          </button>
        ))}
      </div>

      {/* Content */}
      <div style={{ flex: 1, padding: '24px', overflowY: 'auto' }}>
        {activeTab === 0 && (
          <GridMap
            nodes={nodes}
            canAdmin={isAdmin}
            onIsolate={handleIsolate}
            onRestore={handleRestore}
          />
        )}
        {activeTab === 1 && <ThreatFeed threats={threats} />}
        {activeTab === 2 && (
          <EnergyMetrics
            stats={stats}
            recentReadings={nodeReadings}
            selectedNode={selectedNode}
            onNodeSelect={(n) => { setSelectedNode(n); loadNodeReadings(n) }}
          />
        )}
        {activeTab === 3 && <AuditLog entries={auditLog} />}
      </div>

      {/* Simulate Attack Modal */}
      {showSimModal && (
        <div style={{
          position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)',
          display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000,
        }}
          onClick={() => setShowSimModal(false)}
        >
          <div
            style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: '14px', padding: '28px', width: '360px' }}
            onClick={(e) => e.stopPropagation()}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
              <h3 style={{ fontWeight: '700', fontSize: '16px', color: 'var(--red)' }}>⚠ Simulate Attack</h3>
              <button onClick={() => setShowSimModal(false)} style={{ background: 'transparent', border: 'none', color: 'var(--text2)', cursor: 'pointer' }}>
                <X size={18} />
              </button>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div>
                <label style={{ fontSize: '12px', color: 'var(--text2)', display: 'block', marginBottom: '6px' }}>Target Node</label>
                <select value={simNode} onChange={(e) => setSimNode(e.target.value)} style={selectStyle}>
                  {NODE_IDS.map((n) => <option key={n} value={n}>{n}</option>)}
                </select>
              </div>
              <div>
                <label style={{ fontSize: '12px', color: 'var(--text2)', display: 'block', marginBottom: '6px' }}>Attack Type</label>
                <select value={simAttack} onChange={(e) => setSimAttack(e.target.value)} style={selectStyle}>
                  {ATTACK_TYPES.map((a) => <option key={a} value={a}>{a}</option>)}
                </select>
              </div>
              {simMsg && (
                <div style={{ background: 'rgba(16,185,129,0.1)', border: '1px solid var(--green)', borderRadius: '7px', padding: '10px', color: 'var(--green)', fontSize: '13px' }}>
                  {simMsg}
                </div>
              )}
              <button
                onClick={handleSimulate}
                disabled={simLoading}
                style={{
                  background: 'var(--red)', border: 'none', borderRadius: '8px',
                  color: '#fff', fontWeight: '700', fontSize: '14px', padding: '12px',
                  cursor: 'pointer', marginTop: '4px',
                }}
              >
                {simLoading ? 'Launching...' : '🚀 Launch Simulation'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

const selectStyle = {
  width: '100%',
  background: 'var(--bg2)',
  border: '1px solid var(--border)',
  borderRadius: '7px',
  color: 'var(--text)',
  padding: '8px 12px',
  fontSize: '13px',
}
