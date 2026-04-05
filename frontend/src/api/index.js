import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '../router'

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
})

// 요청 인터셉터: JWT 토큰 자동 첨부
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 응답 인터셉터: 에러 처리
api.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const msg = error.response?.data?.detail || error.response?.data?.message || '서버 오류가 발생했습니다'
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      router.push('/login')
      ElMessage.error('인증이 만료되었습니다. 다시 로그인해주세요.')
    } else {
      ElMessage.error(msg)
    }
    return Promise.reject(error)
  }
)

// Auth
export const authApi = {
  login: (data) => api.post('/auth/login', data),
  register: (data) => api.post('/auth/register', data),
  getMe: () => api.get('/auth/me'),
  changePassword: (data) => api.put('/auth/password', data),
  getUsers: () => api.get('/auth/users'),
}

// Projects
export const projectApi = {
  list: (params) => api.get('/projects', { params }),
  get: (id) => api.get(`/projects/${id}`),
  create: (data) => api.post('/projects', data),
  update: (id, data) => api.put(`/projects/${id}`, data),
  deactivate: (id) => api.patch(`/projects/${id}/deactivate`),
}

// SR
export const srApi = {
  list: (projectId, params) => api.get(`/projects/${projectId}/srs`, { params }),
  get: (id) => api.get(`/srs/${id}`),
  create: (projectId, data) => api.post(`/projects/${projectId}/srs`, data),
  update: (id, data) => api.put(`/srs/${id}`, data),
  updateStatus: (id, data) => api.patch(`/srs/${id}/status`, data),
  assign: (id, data) => api.patch(`/srs/${id}/assign`, data),
  delete: (id) => api.delete(`/srs/${id}`),
}

// Resolutions
export const resolutionApi = {
  list: (srId) => api.get(`/srs/${srId}/resolutions`),
  create: (srId, data) => api.post(`/srs/${srId}/resolutions`, data),
  update: (id, data) => api.put(`/resolutions/${id}`, data),
  delete: (id) => api.delete(`/resolutions/${id}`),
}

// Documents
export const docApi = {
  list: (projectId) => api.get(`/projects/${projectId}/docs`),
  upload: (projectId, formData) => api.post(`/projects/${projectId}/docs`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }),
  getStatus: (id) => api.get(`/docs/${id}/status`),
  delete: (id) => api.delete(`/docs/${id}`),
  reprocess: (id) => api.post(`/docs/${id}/reprocess`),
}

// Search
export const searchApi = {
  similarSrs: (data) => api.post('/search/similar-srs', data),
  rag: (data) => api.post('/search/rag', data),
  integrated: (data) => api.post('/search/integrated', data),
  recommend: (data) => api.post('/search/recommend', data),
  aiAnswer: (data) => api.post('/search/ai-answer', data),
}

// Dashboard
export const dashboardApi = {
  summary: () => api.get('/dashboard/summary'),
  recentSrs: (params) => api.get('/dashboard/recent-srs', { params }),
}

export default api
