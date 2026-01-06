import React, { useState, useEffect } from 'react'
import UserProfile from './components/UserProfile'
import GameList from './components/GameList'
import Recommendations from './components/Recommendations'
import { fetchUserProfile, fetchUserGames, syncUserData, fetchRecommendations } from './services/api'
import './styles/App.css'

function App() {
  const [userProfile, setUserProfile] = useState(null)
  const [games, setGames] = useState([])
  const [selectedGame, setSelectedGame] = useState(null)
  const [recommendations, setRecommendations] = useState(null)
  const [loading, setLoading] = useState(true)
  const [syncing, setSyncing] = useState(false)

  useEffect(() => {
    loadUserData()
  }, [])

  const loadUserData = async () => {
    try {
      setLoading(true)
      // First sync to get latest data
      await syncUserData()
      // Wait a bit for sync to complete
      await new Promise(resolve => setTimeout(resolve, 3000))
      
      const profile = await fetchUserProfile()
      const gamesData = await fetchUserGames()
      
      setUserProfile(profile)
      setGames(gamesData)
    } catch (error) {
      console.error('Error loading user data:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleSync = async () => {
    try {
      setSyncing(true)
      await syncUserData()
      // Reload data after sync
      setTimeout(() => {
        loadUserData()
      }, 3000)
    } catch (error) {
      console.error('Error syncing data:', error)
    } finally {
      setSyncing(false)
    }
  }

  const handleGameClick = async (game) => {
    setSelectedGame(game)
    setRecommendations(null)
    
    try {
      const recs = await fetchRecommendations(game.game_id)
      setRecommendations(recs)
    } catch (error) {
      console.error('Error fetching recommendations:', error)
    }
  }

  const handleCloseRecommendations = () => {
    setSelectedGame(null)
    setRecommendations(null)
  }

  if (loading) {
    return (
      <div className="app-loading">
        <div className="spinner"></div>
        <p>Loading your PS5 game data...</p>
      </div>
    )
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1>PS5 Games Recommender</h1>
        <button 
          className="sync-button" 
          onClick={handleSync}
          disabled={syncing}
        >
          {syncing ? 'Syncing...' : 'Sync Data'}
        </button>
      </header>

      <main className="app-main">
        {userProfile && (
          <UserProfile profile={userProfile} />
        )}

        <GameList 
          games={games} 
          onGameClick={handleGameClick}
        />

        {selectedGame && (
          <Recommendations
            game={selectedGame}
            recommendations={recommendations}
            onClose={handleCloseRecommendations}
          />
        )}
      </main>
    </div>
  )
}

export default App

