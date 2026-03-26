import { defineStore } from 'pinia'
import api from '@/api'
import { getCached, setCached, removeCachedPattern } from '@/utils/storeCache'

const GARMENTS_TTL = 5 * 60 * 1000

export const useGarmentStore = defineStore('garment', {
  state: () => ({
    garments: [],
    total: 0,
    currentPage: 1,
    loading: false,
    categories: [],
    stats: null,
    aiEnabled: false
  }),

  actions: {
    async fetchGarments(params = {}) {
      const cacheKey = 'garments:' + JSON.stringify(params)
      const cached = getCached(cacheKey)
      if (cached) {
        this.garments = cached.garments
        this.total = cached.total
        this.currentPage = cached.current_page
        return cached
      }

      this.loading = true
      try {
        const response = await api.get('/garments', { params })
        this.garments = response.data.garments
        this.total = response.data.total
        this.currentPage = response.data.current_page
        setCached(cacheKey, response.data, GARMENTS_TTL)
        return response.data
      } finally {
        this.loading = false
      }
    },

    async createGarment(formData) {
      const response = await api.post('/garments', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      removeCachedPattern('garments:')
      return response.data.garment
    },

    async updateGarment(id, data) {
      const response = await api.put(`/garments/${id}`, data)
      const index = this.garments.findIndex(g => g.id === id)
      if (index !== -1) {
        this.garments[index] = response.data.garment
      }
      removeCachedPattern('garments:')
      return response.data.garment
    },

    async deleteGarment(id) {
      await api.delete(`/garments/${id}`)
      this.garments = this.garments.filter(g => g.id !== id)
      this.total--
      removeCachedPattern('garments:')
    },

    async batchDelete(ids) {
      await api.delete('/garments/batch', { data: { ids } })
      this.garments = this.garments.filter(g => !ids.includes(g.id))
      this.total -= ids.length
      removeCachedPattern('garments:')
    },

    async fetchCategories() {
      const response = await api.get('/garments/categories')
      this.categories = response.data.categories
      return this.categories
    },

    async fetchStats() {
      const response = await api.get('/garments/stats')
      this.stats = response.data
      return this.stats
    },

    async fetchAiStatus() {
      try {
        const response = await api.get('/garments/ai-status')
        this.aiEnabled = response.data.ai_enabled
        return response.data
      } catch {
        this.aiEnabled = false
        return { ai_enabled: false }
      }
    },

    async analyzeImage(formData) {
      const response = await api.post('/garments/analyze', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 60000
      })
      return response.data
    }
  }
})
