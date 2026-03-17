import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { ShieldCheck, Zap } from 'lucide-react'

const DEMO_USERS = [
  { label: 'Login as Operator', email: 'op@grid.com', password: 'password123' },
  { label: 'Login as Security Admin', email: 'admin@grid.com', password: 'password123' },
  { label: 'Login as Auditor', email: 'auditor@grid.com', password: 'password123' },
]

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await login(email, password)
      navigate('/dashboard')
    } catch (err) {
      setError(err.response?.data?.error || 'Login failed. Please check your credentials.')
    } finally {
      setLoading(false)
    }
  }

  const quickLogin = async (demoEmail, demoPassword) => {
    setEmail(demoEmail)
    setPassword(demoPassword)
    setError('')
    setLoading(true)
    try {
      await login(demoEmail, demoPassword)
      navigate('/dashboard')
    } catch (err) {
      setError(err.response?.data?.error || 'Login failed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={styles.page}>
      <div style={styles.card}>
        {/* Logo */}
        <div style={styles.logoRow}>
          <div style={styles.logoIcon}>
            <Zap size={28} color="var(--accent)" />
          </div>
          <div>
            <h1 style={styles.logoTitle}>GridGuard</h1>
            <p style={styles.logoSub}>Cyber Resilient Smart Energy System</p>
          </div>
        </div>

        <div style={styles.divider} />

        {/* Form */}
        <form onSubmit={handleSubmit} style={styles.form}>
          <div style={styles.field}>
            <label style={styles.label}>Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="operator@grid.com"
              required
              style={styles.input}
            />
          </div>
          <div style={styles.field}>
            <label style={styles.label}>Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
              style={styles.input}
            />
          </div>

          {error && <div style={styles.errorBox}>{error}</div>}

          <button type="submit" disabled={loading} style={styles.primaryBtn}>
            {loading ? 'Authenticating...' : 'Sign In'}
          </button>
        </form>

        <div style={styles.demoSection}>
          <p style={styles.demoLabel}>— Quick Demo Access —</p>
          <div style={styles.demoButtons}>
            {DEMO_USERS.map((u) => (
              <button
                key={u.email}
                onClick={() => quickLogin(u.email, u.password)}
                disabled={loading}
                style={styles.demoBtn}
              >
                {u.label}
              </button>
            ))}
          </div>
        </div>

        <div style={styles.footer}>
          <ShieldCheck size={14} color="var(--text2)" />
          <span style={styles.footerText}>Secured with JWT · Role-based Access Control</span>
        </div>
      </div>
    </div>
  )
}

const styles = {
  page: {
    minHeight: '100vh',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    background: 'radial-gradient(ellipse at top, #0a0f1e 0%, #050810 70%)',
    padding: '20px',
  },
  card: {
    background: 'var(--surface)',
    border: '1px solid var(--border)',
    borderRadius: '16px',
    padding: '40px',
    width: '100%',
    maxWidth: '420px',
    boxShadow: '0 24px 64px rgba(0,0,0,0.5)',
  },
  logoRow: {
    display: 'flex',
    alignItems: 'center',
    gap: '14px',
    marginBottom: '24px',
  },
  logoIcon: {
    background: 'rgba(0, 212, 255, 0.1)',
    border: '1px solid rgba(0, 212, 255, 0.3)',
    borderRadius: '10px',
    padding: '10px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
  logoTitle: {
    fontSize: '24px',
    fontWeight: '700',
    color: 'var(--text)',
    letterSpacing: '0.5px',
  },
  logoSub: {
    fontSize: '12px',
    color: 'var(--text2)',
    marginTop: '2px',
  },
  divider: {
    height: '1px',
    background: 'var(--border)',
    marginBottom: '28px',
  },
  form: {
    display: 'flex',
    flexDirection: 'column',
    gap: '16px',
  },
  field: {
    display: 'flex',
    flexDirection: 'column',
    gap: '6px',
  },
  label: {
    fontSize: '13px',
    color: 'var(--text2)',
    fontWeight: '500',
  },
  input: {
    background: 'var(--bg2)',
    border: '1px solid var(--border)',
    borderRadius: '8px',
    padding: '10px 14px',
    color: 'var(--text)',
    fontSize: '14px',
    outline: 'none',
    transition: 'border-color 0.2s',
  },
  errorBox: {
    background: 'rgba(239, 68, 68, 0.1)',
    border: '1px solid rgba(239, 68, 68, 0.3)',
    borderRadius: '8px',
    padding: '10px 14px',
    color: 'var(--red)',
    fontSize: '13px',
  },
  primaryBtn: {
    background: 'linear-gradient(135deg, #00d4ff 0%, #7c3aed 100%)',
    border: 'none',
    borderRadius: '8px',
    padding: '12px',
    color: '#fff',
    fontWeight: '600',
    fontSize: '15px',
    cursor: 'pointer',
    marginTop: '4px',
    letterSpacing: '0.3px',
  },
  demoSection: {
    marginTop: '28px',
  },
  demoLabel: {
    textAlign: 'center',
    color: 'var(--text2)',
    fontSize: '12px',
    marginBottom: '12px',
  },
  demoButtons: {
    display: 'flex',
    flexDirection: 'column',
    gap: '8px',
  },
  demoBtn: {
    background: 'var(--surface2)',
    border: '1px solid var(--border)',
    borderRadius: '8px',
    padding: '9px 14px',
    color: 'var(--text)',
    fontSize: '13px',
    cursor: 'pointer',
    transition: 'border-color 0.2s',
    textAlign: 'left',
  },
  footer: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
    justifyContent: 'center',
    marginTop: '24px',
  },
  footerText: {
    fontSize: '11px',
    color: 'var(--text2)',
  },
}
