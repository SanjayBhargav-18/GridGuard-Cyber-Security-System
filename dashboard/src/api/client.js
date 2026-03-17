import axios from 'axios'
import { io } from 'socket.io-client'

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000'

// Axios instance
const api = axios.create({
  baseURL: BASE_URL,
  timeout: 10000,
})

// Request interceptor — attach JWT
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('gg_token')
  if (token) {
    config.headers['Authorization'] = `Bearer ${token}`
  }
  return config
})

// Response interceptor — redirect on 401
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('gg_token')
      localStorage.removeItem('gg_user')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

// Socket.io instance
export const socket = io(BASE_URL, {
  autoConnect: false,
  transports: ['polling', 'websocket'],
})

export default api
