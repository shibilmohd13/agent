import styles from './ItineraryList.module.css'

const slotColors = { morning: 'gold', afternoon: 'teal', evening: 'purple' }
const slotIcons  = { morning: '🌅', afternoon: '☀️', evening: '🌙' }

export default function ItineraryList({ itinerary = [] }) {
  if (!itinerary.length) return (
    <div className={styles.empty}>No itinerary data available.</div>
  )

  return (
    <div className={`glass-card ${styles.card}`}>
      <div className="section-label" style={{ padding: '24px 28px 0' }}>📅 Day-by-Day Itinerary</div>
      <div className={styles.timeline}>
        {itinerary.map((day) => (
          <div key={day.day} className={`${styles.dayBlock} anim-fade-up`}>
            {/* Day badge */}
            <div className={styles.dayBadge}>
              <span className={styles.dayNum}>{day.day}</span>
              <span className={styles.dayLabel}>Day</span>
            </div>

            {/* Slots */}
            <div className={styles.slots}>
              {['morning', 'afternoon', 'evening'].map((slot) => (
                day[slot] && (
                  <div key={slot} className={`${styles.slot} ${styles[slot]}`}>
                    <div className={styles.slotTime}>
                      <span>{slotIcons[slot]}</span>
                      <span className={styles.slotLabel}>{slot.charAt(0).toUpperCase() + slot.slice(1)}</span>
                    </div>
                    <div className={styles.slotActivity}>{day[slot]}</div>
                    {slot === 'evening' && day.evening_desc && (
                      <div className={styles.slotNote}>{day.evening_desc}</div>
                    )}
                  </div>
                )
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
