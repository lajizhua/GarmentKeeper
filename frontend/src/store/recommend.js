import { defineStore } from 'pinia'
import api from '@/api'
import { getCached, setCached } from '@/utils/storeCache'

const REC_HISTORY_TTL = 24 * 60 * 60 * 1000
const MAX_REC_HISTORY = 5

export const useRecommendStore = defineStore('recommend', {
  state: () => ({
    weather: null,
    weatherLoading: false,
    weatherEnabled: false,
    recommendation: null,
    recommendLoading: false,
    location: null,
    locationError: null,
    recommendMode: 'text',
    recommendationHistory: getCached('rec_history') || []
  }),

  getters: {
    getRecommendationHistory: (state) => state.recommendationHistory
  },

  actions: {
    async fetchWeatherStatus() {
      try {
        const response = await api.get('/recommend/weather/status')
        this.weatherEnabled = response.data.weather_enabled
        return response.data
      } catch {
        this.weatherEnabled = false
        return { weather_enabled: false }
      }
    },

    async fetchWeather(params = {}) {
      this.weatherLoading = true
      try {
        const response = await api.get('/recommend/weather', { params })
        this.weather = response.data
        return response.data
      } catch (err) {
        this.weather = null
        throw err
      } finally {
        this.weatherLoading = false
      }
    },

    async fetchWeatherByLocation() {
      if (!navigator.geolocation) {
        this.locationError = '您的浏览器不支持地理位置功能'
        return null
      }

      return new Promise((resolve, reject) => {
        navigator.geolocation.getCurrentPosition(
          async (position) => {
            this.location = {
              lat: position.coords.latitude,
              lon: position.coords.longitude
            }
            this.locationError = null
            try {
              const weather = await this.fetchWeather({
                lat: this.location.lat,
                lon: this.location.lon
              })
              resolve(weather)
            } catch (err) {
              reject(err)
            }
          },
          (error) => {
            switch (error.code) {
              case error.PERMISSION_DENIED:
                this.locationError = '请允许获取位置信息以使用天气功能'
                break
              case error.POSITION_UNAVAILABLE:
                this.locationError = '无法获取位置信息'
                break
              case error.TIMEOUT:
                this.locationError = '获取位置超时'
                break
              default:
                this.locationError = '获取位置失败'
            }
            reject(new Error(this.locationError))
          },
          {
            enableHighAccuracy: false,
            timeout: 10000,
            maximumAge: 300000 // 5分钟缓存
          }
        )
      })
    },

    async fetchWeatherByCity(city) {
      return await this.fetchWeather({ city })
    },

    async getOutfitRecommendation(options = {}) {
      this.recommendLoading = true
      this.recommendMode = 'text'
      try {
        const data = {
          use_ai: options.useAi !== false,
          weather: this.weather
        }

        if (this.location) {
          data.lat = this.location.lat
          data.lon = this.location.lon
        }

        const response = await api.post('/recommend/outfit', data)
        this.recommendation = response.data
        this._pushToHistory(response.data, 'text')
        return response.data
      } catch (err) {
        this.recommendation = null
        throw err
      } finally {
        this.recommendLoading = false
      }
    },

    async getQuickRecommendation() {
      this.recommendLoading = true
      this.recommendMode = 'quick'
      try {
        const data = {
          weather: this.weather
        }

        if (this.location) {
          data.lat = this.location.lat
          data.lon = this.location.lon
        }

        const response = await api.post('/recommend/outfit/quick', data)
        this.recommendation = response.data
        this._pushToHistory(response.data, 'quick')
        return response.data
      } catch (err) {
        this.recommendation = null
        throw err
      } finally {
        this.recommendLoading = false
      }
    },

    async getImageOutfitRecommendation() {
      this.recommendLoading = true
      this.recommendMode = 'image'
      try {
        const data = {
          weather: this.weather
        }

        if (this.location) {
          data.lat = this.location.lat
          data.lon = this.location.lon
        }

        const response = await api.post('/recommend/outfit/image', data)
        this.recommendation = response.data
        this._pushToHistory(response.data, 'image')
        return response.data
      } catch (err) {
        this.recommendation = null
        throw err
      } finally {
        this.recommendLoading = false
      }
    },

    clearRecommendation() {
      this.recommendation = null
    },

    _pushToHistory(result, mode) {
      if (!result || result.error) return
      this.recommendationHistory.unshift({
        result,
        mode,
        timestamp: Date.now()
      })
      if (this.recommendationHistory.length > MAX_REC_HISTORY) {
        this.recommendationHistory = this.recommendationHistory.slice(0, MAX_REC_HISTORY)
      }
      setCached('rec_history', this.recommendationHistory, REC_HISTORY_TTL)
    }
  }
})
