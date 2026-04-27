import styles from './LoadingSpinner.module.css'

export default function LoadingSpinner({ steps = [] }) {
  const defaultSteps = [
    '🧠 Understanding your travel request…',
    '📍 Finding top places to visit…',
    '🚌 Checking transport options…',
    '🏨 Searching budget stays…',
    '📅 Building your itinerary…',
    '💰 Estimating total cost…',
  ]
  const displaySteps = steps.length ? steps : defaultSteps

  return (
    <div className={styles.wrapper}>
      <div className={styles.orb}>
        <div className={styles.ring1} />
        <div className={styles.ring2} />
        <div className={styles.ring3} />
        <span className={styles.icon}>✈️</span>
      </div>
      <h3 className={styles.title}>AI Agent Working…</h3>
      <p className={styles.subtitle}>Planning your perfect trip step by step</p>
      <div className={styles.stepList}>
        {displaySteps.map((step, i) => (
          <div key={i} className={styles.step} style={{ animationDelay: `${i * 0.4}s` }}>
            <span className={styles.dot} />
            {step}
          </div>
        ))}
      </div>
    </div>
  )
}
