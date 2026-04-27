import { useLocation, useNavigate } from 'react-router-dom'
import { useEffect, useState } from 'react'
import TravelPlanCard from '../components/TravelPlanCard.jsx'
import ItineraryList from '../components/ItineraryList.jsx'
import LoadingSpinner from '../components/LoadingSpinner.jsx'
import styles from './Results.module.css'

export default function Results() {
  const { state } = useLocation()
  const navigate = useNavigate()
  const [activeTab, setActiveTab] = useState('overview')

  // Redirect to home if accessed directly without state
  useEffect(() => {
    if (!state?.plan) navigate('/')
  }, [state, navigate])

  if (!state?.plan) return null

  const { plan, prompt } = state
  const tabs = ['overview', 'itinerary', 'places', 'all-stays']

  return (
    <div className={`page ${styles.page}`}>
      {/* Nav bar */}
      <nav className={styles.nav}>
        <button className="btn-ghost" onClick={() => navigate('/')}>
          ← New Trip
        </button>
        <div className={styles.navTitle}>
          <span className="gradient-text">✈️ {plan.destination}</span>
        </div>
        <span className={`tag tag-teal ${styles.savedTag}`}>💾 Saved #{plan.trip_id || '–'}</span>
      </nav>

      {/* Prompt echo */}
      <div className={`glass-card ${styles.promptCard}`}>
        <span className={styles.promptIcon}>🗺️</span>
        <p className={styles.promptText}>"{prompt}"</p>
      </div>

      {/* Tabs */}
      <div className={styles.tabs}>
        {tabs.map(tab => (
          <button
            key={tab}
            className={`${styles.tab} ${activeTab === tab ? styles.active : ''}`}
            onClick={() => setActiveTab(tab)}
          >
            {{ overview: '📊 Overview', itinerary: '📅 Itinerary', places: '📍 Places', 'all-stays': '🏨 Stays' }[tab]}
          </button>
        ))}
      </div>

      {/* Tab content */}
      <div className={styles.content}>
        {activeTab === 'overview' && <TravelPlanCard plan={plan} />}

        {activeTab === 'itinerary' && <ItineraryList itinerary={plan.itinerary} />}

        {activeTab === 'places' && (
          <div className={`glass-card ${styles.section}`}>
            <div className="section-label">📍 Places to Visit ({plan.places_found?.length || 0} found)</div>
            <div className={`${styles.placeGrid} anim-stagger`}>
              {(plan.places_found || []).map((p, i) => (
                <div key={i} className={`${styles.placeCard} anim-fade-up`}>
                  <div className={styles.placeKind}>
                    <span className="tag tag-purple">{p.kind}</span>
                    <span className={styles.placeSource}>{p.source}</span>
                  </div>
                  <div className={styles.placeName}>{p.name}</div>
                  <div className={styles.placeCoords}>
                    📌 {p.lat?.toFixed(3)}, {p.lon?.toFixed(3)}
                  </div>
                </div>
              ))}
              {(!plan.places_found?.length) && (
                <p style={{ color: 'var(--text-muted)' }}>No places data available.</p>
              )}
            </div>
          </div>
        )}

        {activeTab === 'all-stays' && (
          <div className={`glass-card ${styles.section}`}>
            <div className="section-label">🏨 Stay Options ({plan.stay?.length || 0} found)</div>
            <div className={styles.stayList}>
              {(plan.stay || []).map((s, i) => (
                <div key={i} className={`${styles.stayCard} anim-fade-up`}>
                  <div className={styles.stayLeft}>
                    <span className={styles.stayIcon}>
                      {{ hostel:'🏕️', guesthouse:'🏡', hotel:'🏨', resort:'🌴', lodge:'🛖' }[s.type] || '🏨'}
                    </span>
                    <div>
                      <div className={styles.stayName}>{s.name}</div>
                      <div className={styles.stayType}>{s.type} · ⭐ {s.rating}</div>
                      <div className={styles.stayAmenities}>{s.amenities?.join(' · ')}</div>
                    </div>
                  </div>
                  <div className={styles.stayPrice}>
                    <div className={styles.stayPriceVal}>₹{s.price_per_night?.toLocaleString()}</div>
                    <div className={styles.stayPriceLabel}>per night</div>
                  </div>
                </div>
              ))}
              {(!plan.stay?.length) && (
                <p style={{ color: 'var(--text-muted)' }}>No stay data available.</p>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Transport summary at bottom */}
      {plan.transport?.length > 0 && (
        <div className={`glass-card ${styles.section} ${styles.transportSection}`}>
          <div className="section-label">🚀 All Transport Options</div>
          <div className={styles.transportGrid}>
            {plan.transport.map((t, i) => (
              <div key={i} className={styles.transportCard}>
                <div className={styles.transportMode}>
                  {{ bus:'🚌', train:'🚆', taxi:'🚕', flight:'✈️', road:'🛣️', bus_overnight:'🌙', local_auto:'🛺' }[t.mode] || '🚌'}
                  {' '}{t.mode.replace('_', ' ')}
                </div>
                <div className={styles.transportDetail}>₹{t.cost?.toLocaleString()} · {t.duration}</div>
                <div className={styles.transportDesc}>{t.description}</div>
                <div className={styles.transportDist}>{t.distance_km} km</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
