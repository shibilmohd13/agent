import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import styles from './Home.module.css'

const EXAMPLE_PROMPTS = [
  'Plan a 2-day trip to Munnar under ₹5000',
  'Plan a 3-day budget trip to Goa under ₹8000',
  'Plan a 4-day adventure trip to Manali under ₹15000',
  'Plan a 1-day cultural trip to Hampi under ₹3000',
]

export default function Home() {
  const [prompt, setPrompt] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const handleSubmit = async (p) => {
    const text = (p || prompt).trim()
    if (!text) { setError('Please enter a travel prompt.'); return }
    setError('')
    setLoading(true)
    try {
      const res = await fetch('/api/plan-trip', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: text }),
      })
      if (!res.ok) {
        const err = await res.json()
        throw new Error(err.detail || 'Agent failed. Try again.')
      }
      const plan = await res.json()
      navigate('/results', { state: { plan, prompt: text } })
    } catch (e) {
      setError(e.message)
      setLoading(false)
    }
  }

  const handleKey = (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSubmit() } }

  return (
    <div className={`page ${styles.page}`}>
      {/* Hero */}
      <div className={styles.hero}>
        <div className={`${styles.badge} tag tag-purple anim-fade-in`}>🤖 AI-Powered Agent</div>
        <h1 className={`${styles.headline} anim-fade-up`}>
          Plan Your Perfect Trip<br />
          <span className="gradient-text">with Free AI</span>
        </h1>
        <p className={`${styles.sub} anim-fade-up`}>
          Describe your trip in plain English. Our agent breaks it into steps,
          calls the right tools, and builds a complete itinerary — using only free APIs.
        </p>
      </div>

      {/* Input card */}
      <div className={`glass-card ${styles.inputCard} anim-fade-up`}>
        <div className={styles.inputWrap}>
          <span className={styles.inputIcon}>🗺️</span>
          <textarea
            id="trip-prompt"
            className={styles.textarea}
            rows={3}
            placeholder='e.g. "Plan a 2-day trip to Munnar under ₹5000"'
            value={prompt}
            onChange={e => { setPrompt(e.target.value); setError('') }}
            onKeyDown={handleKey}
            disabled={loading}
          />
        </div>
        {error && <p className={styles.error}>⚠️ {error}</p>}
        <div className={styles.actions}>
          <span className={styles.hint}>Press Enter or click Plan Trip ↓</span>
          <button
            id="plan-trip-btn"
            className="btn-primary"
            onClick={() => handleSubmit()}
            disabled={loading || !prompt.trim()}
          >
            {loading ? '⏳ Planning…' : '✈️ Plan My Trip'}
          </button>
        </div>
      </div>

      {/* Example chips */}
      <div className={`${styles.examples} anim-fade-in`}>
        <p className={styles.exLabel}>Try an example:</p>
        <div className={styles.chips}>
          {EXAMPLE_PROMPTS.map((ep, i) => (
            <button
              key={i}
              className={`btn-ghost ${styles.chip}`}
              onClick={() => { setPrompt(ep); handleSubmit(ep) }}
              disabled={loading}
            >
              {ep}
            </button>
          ))}
        </div>
      </div>

      {/* Feature grid */}
      <div className={`${styles.featureGrid} anim-stagger`}>
        {[
          { icon: '🧠', title: 'NLU Understanding',    desc: 'Extracts destination, days, budget & preferences from plain text' },
          { icon: '🔧', title: 'Tool-Using Agent',     desc: 'Dynamically selects & calls 5 specialised tools in sequence' },
          { icon: '🌐', title: '100% Free APIs',        desc: 'OpenTripMap, Nominatim, Overpass — no paid services needed' },
          { icon: '💾', title: 'Saved to Database',    desc: 'Every trip plan is persisted to SQLite for future reference' },
        ].map(({ icon, title, desc }) => (
          <div key={title} className={`glass-card ${styles.featureCard} anim-fade-up`}>
            <span className={styles.featureIcon}>{icon}</span>
            <h3 className={styles.featureTitle}>{title}</h3>
            <p className={styles.featureDesc}>{desc}</p>
          </div>
        ))}
      </div>
    </div>
  )
}
