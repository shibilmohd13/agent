import styles from './TravelPlanCard.module.css'

const modeIcons = { bus: '🚌', train: '🚆', taxi: '🚕', flight: '✈️', road: '🛣️', bus_overnight: '🌙', local_auto: '🛺' }
const stayIcons = { hostel: '🏕️', guesthouse: '🏡', hotel: '🏨', resort: '🌴', lodge: '🛖' }

export default function TravelPlanCard({ plan }) {
  if (!plan) return null

  const { destination, days, budget, cost_breakdown, transport, stay, nlu_confidence, agent_steps } = plan
  const cost = cost_breakdown || {}
  const bestTransport = transport?.[0]
  const bestStay = stay?.[0]

  return (
    <div className={`glass-card ${styles.card} anim-fade-up`}>
      {/* Header */}
      <div className={styles.header}>
        <div>
          <div className={styles.dest}>
            <span className={styles.pin}>📍</span>
            <h2 className={`gradient-text ${styles.destName}`}>{destination}</h2>
          </div>
          <div className={styles.meta}>
            <span className="tag tag-purple">🗓 {days} {days === 1 ? 'Day' : 'Days'}</span>
            <span className="tag tag-teal">💰 Budget ₹{budget?.toLocaleString()}</span>
            {cost.within_budget === false && <span className="tag tag-red">⚠️ Over Budget</span>}
            {cost.within_budget === true && <span className="tag tag-teal">✅ Within Budget</span>}
          </div>
        </div>
        {nlu_confidence < 0.5 && (
          <div className={styles.lowConf}>
            <span>🤔</span> Low confidence ({Math.round(nlu_confidence * 100)}%)
            <br/><small>Try adding destination, days & budget</small>
          </div>
        )}
      </div>

      <div className="divider" />

      {/* Cost Breakdown */}
      <div className={styles.section}>
        <div className="section-label">💸 Cost Breakdown</div>
        <div className={styles.costGrid}>
          {[
            { label: 'Transport', val: cost.transport, icon: '🚌' },
            { label: 'Stay',      val: cost.stay,      icon: '🏨' },
            { label: 'Food',      val: cost.food,      icon: '🍽️' },
            { label: 'Activities',val: cost.activities, icon: '🎭' },
          ].map(({ label, val, icon }) => (
            <div key={label} className={styles.costItem}>
              <span className={styles.costIcon}>{icon}</span>
              <div>
                <div className={styles.costLabel}>{label}</div>
                <div className={styles.costVal}>₹{(val || 0).toLocaleString()}</div>
              </div>
            </div>
          ))}
        </div>
        <div className={styles.totalBar}>
          <span className={styles.totalLabel}>Total Estimated Cost</span>
          <span className={styles.totalVal}>₹{(cost.total || 0).toLocaleString()}</span>
        </div>
        {cost.note && <p className={styles.costNote}>{cost.note}</p>}
      </div>

      <div className="divider" />

      {/* Best Transport + Stay */}
      <div className={styles.twoCol}>
        {bestTransport && (
          <div className={styles.highlight}>
            <div className="section-label">🚀 Recommended Transport</div>
            <div className={styles.highlightCard}>
              <span className={styles.bigIcon}>{modeIcons[bestTransport.mode] || '🚌'}</span>
              <div>
                <div className={styles.hlTitle}>{bestTransport.mode.replace('_', ' ').replace(/\b\w/g, c => c.toUpperCase())}</div>
                <div className={styles.hlDetail}>₹{bestTransport.cost?.toLocaleString()} · {bestTransport.duration}</div>
                <div className={styles.hlSub}>{bestTransport.description}</div>
              </div>
            </div>
          </div>
        )}
        {bestStay && (
          <div className={styles.highlight}>
            <div className="section-label">🏨 Recommended Stay</div>
            <div className={styles.highlightCard}>
              <span className={styles.bigIcon}>{stayIcons[bestStay.type] || '🏨'}</span>
              <div>
                <div className={styles.hlTitle}>{bestStay.name}</div>
                <div className={styles.hlDetail}>₹{bestStay.price_per_night?.toLocaleString()}/night · ⭐ {bestStay.rating}</div>
                <div className={styles.hlSub}>{bestStay.amenities?.slice(0,3).join(' · ')}</div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Agent Steps */}
      {agent_steps?.length > 0 && (
        <>
          <div className="divider" />
          <div className={styles.section}>
            <div className="section-label">🤖 Agent Execution Trace</div>
            <div className={`${styles.stepList} anim-stagger`}>
              {agent_steps.map((step, i) => (
                <div key={i} className={`${styles.agentStep} anim-fade-up`}>{step}</div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  )
}
