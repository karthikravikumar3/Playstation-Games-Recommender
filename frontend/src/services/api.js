import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

export const fetchUserProfile = async (userId = null) => {
  const params = userId ? { user_id: userId } : {}
  const response = await api.get('/api/user/profile', { params })
  return response.data
}

export const fetchUserGames = async (userId = null) => {
  const params = userId ? { user_id: userId } : {}
  const response = await api.get('/api/user/games', { params })
  return response.data
}

export const syncUserData = async (userId = null) => {
  const response = await api.post('/api/user/sync', { user_id: userId })
  return response.data
}

export const fetchRecommendations = async (gameId, userId = null, topK = 10) => {
  const params = { top_k: topK }
  if (userId) params.user_id = userId
  const response = await api.get(`/api/games/${gameId}/recommendations`, { params })
  return response.data
}

export default api

