import React from 'react'
import '../styles/App.css'

function GameCard({ game, onClick }) {
  return (
    <div className="game-card" onClick={onClick}>
      <div className="game-card-header">
        <h3 className="game-title">{game.title}</h3>
        {game.rating && (
          <span className="game-rating">⭐ {game.rating.toFixed(1)}</span>
        )}
      </div>
      {game.genre && (
        <div className="game-genre">
          {typeof game.genre === 'string' ? game.genre : game.genre.join(', ')}
        </div>
      )}
      {game.description && (
        <p className="game-description">{game.description}</p>
      )}
      <div className="game-meta">
        {game.playtime && (
          <span className="game-playtime">⏱️ {game.playtime}h</span>
        )}
        {game.last_played && (
          <span className="game-last-played">Last: {game.last_played}</span>
        )}
      </div>
      <div className="game-card-footer">
        <span className="game-platform">{game.platform}</span>
        <span className="game-click-hint">Click for recommendations →</span>
      </div>
    </div>
  )
}

export default GameCard

