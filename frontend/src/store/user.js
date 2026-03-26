import { defineStore } from 'pinia'
import api from '@/api'

export const useUserStore = defineStore('user', {
  state: () => ({
    user: JSON.parse(localStorage.getItem('user')) || null,
    token: localStorage.getItem('token') || null
  }),

  getters: {
    isLoggedIn: state => !!state.token,
    isAdmin: state => state.user?.is_admin || false
  },

  actions: {
    async login(username, password) {
      const response = await api.post('/auth/login', { username, password })
      const { access_token, user } = response.data

      this.token = access_token
      this.user = user
      localStorage.setItem('token', access_token)
      localStorage.setItem('user', JSON.stringify(user))

      return user
    },

    logout() {
      this.token = null
      this.user = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    },

    async fetchProfile() {
      const response = await api.get('/auth/me')
      this.user = response.data.user
      localStorage.setItem('user', JSON.stringify(this.user))
      return this.user
    },

    async updateProfile(data) {
      const response = await api.put('/auth/profile', data)
      this.user = response.data.user
      localStorage.setItem('user', JSON.stringify(this.user))
      return this.user
    },

    async changePassword(oldPassword, newPassword) {
      await api.put('/auth/password', {
        old_password: oldPassword,
        new_password: newPassword
      })
    }
  }
})
