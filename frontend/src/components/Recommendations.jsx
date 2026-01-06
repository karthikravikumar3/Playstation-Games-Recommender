import React, { useState, useEffect } from 'react'
import { fetchRecommendations } from '../services/api'
import '../styles/App.css'

function Recommendations({ game, recommendations: initialRecommendations, onClose }) {
  const [recommendations, setRecommendations] = useState(initialRecommendations)
  const [loading, setLoading] = useState(!initialRecommendations)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!initialRecommendations) {
      loadRecommendations()
    }
  }, [game])

  const loadRecommendations = async () => {
    try {
      setLoading(true)
      setError(null)
      const data = await fetchRecommendations(game.game_id)
      setRecommendations(data)
    } catch (err) {
      setError(err.message || 'Failed to load recommendations')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="recommendations-overlay" onClick={onClose}>
      <div className="recommendations-modal" onClick={(e) => e.stopPropagation()}>
        <div className="recommendations-header">
          <h2>Recommendations for {game.title}</h2>
          <button className="close-button" onClick={onClose}>×</button>
        </div>

        <div className="recommendations-content">
          {loading && (
            <div className="recommendations-loading">
              <div className="spinner"></div>
              <p>Finding similar games...</p>
            </div>
          )}

          {error && (
            <div className="recommendations-error">
              <p>Error: {error}</p>
              <button onClick={loadRecommendations}>Retry</button>
            </div>
          )}

          {recommendations && recommendations.recommendations && (
            <>
              {recommendations.recommendations.length === 0 ? (
                <div className="recommendations-empty">
                  <p>No recommendations found. Try syncing your game data first.</p>
                </div>
              ) : (
                <div className="recommendations-list">
                  {recommendations.recommendations.map((rec) => (
                    <div key={rec.game_id} className="recommendation-card">
                      <div className="recommendation-header">
                        <h3>{rec.title}</h3>
                        <span className="similarity-score">
                          {(rec.similarity * 100).toFixed(1)}% match
                        </span>
                      </div>
                      {rec.genre && (
                        <div className="recommendation-genre">{rec.genre}</div>
                      )}
                      {rec.description && (
                        <p className="recommendation-description">{rec.description}</p>
                      )}
                      <div className="recommendation-platform">{rec.platform}</div>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  )
}

export default Recommendations

