import React from 'react'
import GameCard from './GameCard'
import '../styles/App.css'

function GameList({ games, onGameClick }) {
  if (!games || games.length === 0) {
    return (
      <div className="game-list-empty">
        <p>No games found. Click "Sync Data" to load your PS5 game library.</p>
      </div>
    )
  }

  return (
    <div className="game-list">
      <h2 className="section-title">Your Games</h2>
      <div className="game-grid">
        {games.map((game) => (
          <GameCard
            key={game.game_id}
            game={game}
            onClick={() => onGameClick(game)}
          />
        ))}
      </div>
    </div>
  )
}

export default GameList

