import React from 'react'
import '../styles/App.css'

function UserProfile({ profile }) {
  return (
    <div className="user-profile">
      <div className="profile-header">
        {profile.avatar && (
          <img 
            src={profile.avatar} 
            alt={profile.username}
            className="profile-avatar"
          />
        )}
        <div className="profile-info">
          <h2>{profile.username}</h2>
          <p className="profile-id">ID: {profile.user_id}</p>
        </div>
      </div>
      <div className="profile-stats">
        <div className="stat">
          <span className="stat-label">Total Games</span>
          <span className="stat-value">{profile.total_games}</span>
        </div>
      </div>
    </div>
  )
}

export default UserProfile

