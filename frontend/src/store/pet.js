import { defineStore } from 'pinia'
import petApi from '@/api/pet'

const SPECIES_EMOJI = { cat: '🐱', owl: '🦉', fox: '🦊', bunny: '🐰', bear: '🐻' }

export const usePetStore = defineStore('pet', {
  state: () => ({
    persona: null,
    personaLoading: false,

    emotion: {
      pleasure: 0.3, arousal: 0.3, dominance: 0.0,
      current_mood: 'neutral', energy_level: 0.8,
      intimacy_level: 0.1, total_interactions: 0,
    },

    // UI state
    isExpanded: false,
    showSettings: false,

    // Pet visual state
    petState: 'idle',
    currentAction: null,

    // Chat
    messages: [],
    sending: false,

    // Greetings
    pendingGreeting: null,

    // Templates
    templates: [],

    error: null,
    _heartbeatTimer: null,
  }),

  getters: {
    hasPet: (state) => !!state.persona,
    petName: (state) => state.persona?.name || '宠物',
    petMood: (state) => state.emotion.current_mood || 'neutral',
    petAvatar: (state) => state.persona?.avatar_type || 'cat',
    petEmoji: (state) => SPECIES_EMOJI[state.persona?.avatar_type] || '🐱',
    isIntimate: (state) => state.emotion.intimacy_level > 0.5,
  },

  actions: {
    async initPet() {
      this.personaLoading = true
      try {
        const res = await petApi.getStatus()
        const data = res.data?.data || res.data
        if (data.has_pet && data.persona) {
          this.persona = data.persona
          if (data.emotional_state) {
            this.emotion = data.emotional_state
          }
          if (data.greeting) {
            this.pendingGreeting = data.greeting
          }
          this.startHeartbeat()
        } else {
          this.persona = null
        }
      } catch (err) {
        if (err.response?.status !== 401) {
          console.error('Init pet failed:', err)
        }
        this.persona = null
      } finally {
        this.personaLoading = false
      }
    },

    async sendMessage(content) {
      if (!this.persona) return
      this.sending = true
      this.error = null

      const userMsg = {
        id: `temp-${Date.now()}`,
        role: 'user',
        content,
        created_at: new Date().toISOString(),
        _pending: true,
      }
      this.messages.push(userMsg)

      const thinkingMsg = {
        id: `think-${Date.now()}`,
        role: 'assistant',
        content: '',
        _thinking: true,
        created_at: new Date().toISOString(),
      }
      this.messages.push(thinkingMsg)
      this.petState = 'thinking'

      try {
        const res = await petApi.chat(content)
        const data = res.data?.data || res.data

        this.messages = this.messages.filter(m => !m._thinking)

        const idx = this.messages.findIndex(m => m.id === userMsg.id)
        if (idx !== -1 && data.user_message) {
          this.messages[idx] = { ...data.user_message, _pending: false }
        }

        if (data.assistant_message) {
          this.messages.push(data.assistant_message)
          const extra = data.assistant_message.extra_data
          if (extra?.mood_expression) {
            this.petState = extra.mood_expression
            setTimeout(() => { this.petState = 'idle' }, 4000)
          }
          if (extra?.action) {
            this.triggerAction(extra.action)
          }
        }

        // Sync emotion from status
        this.syncStatus()
      } catch (err) {
        this.messages = this.messages.filter(m => !m._thinking)
        const idx = this.messages.findIndex(m => m.id === userMsg.id)
        if (idx !== -1) {
          this.messages[idx]._failed = true
          this.messages[idx]._pending = false
        }
        this.error = err.response?.data?.message || '发送失败'
        this.petState = 'sad'
        setTimeout(() => { this.petState = 'idle' }, 3000)
      } finally {
        this.sending = false
      }
    },

    async interact(action) {
      try {
        const res = await petApi.interact(action)
        const data = res.data?.data || res.data
        if (data.emotional_state) {
          this.emotion = data.emotional_state
        }
        this.petState = 'happy'
        this.triggerAction('sparkle')
        setTimeout(() => { this.petState = 'idle' }, 3000)
        return data.reaction
      } catch (err) {
        console.error('Interaction failed:', err)
        return null
      }
    },

    async syncStatus() {
      try {
        const res = await petApi.getStatus()
        const data = res.data?.data || res.data
        if (data.emotional_state) {
          this.emotion = data.emotional_state
        }
      } catch { /* silent */ }
    },

    triggerAction(action) {
      this.currentAction = action
      setTimeout(() => { this.currentAction = null }, 2000)
    },

    startHeartbeat() {
      this.stopHeartbeat()
      this._heartbeatTimer = setInterval(() => {
        this.syncStatus()
      }, 5 * 60 * 1000)
    },

    stopHeartbeat() {
      if (this._heartbeatTimer) {
        clearInterval(this._heartbeatTimer)
        this._heartbeatTimer = null
      }
    },

    toggleChat() {
      this.isExpanded = !this.isExpanded
      if (this.isExpanded && this.pendingGreeting) {
        if (this.messages.length === 0) {
          this.messages.push({
            id: `greet-${Date.now()}`,
            role: 'assistant',
            content: this.pendingGreeting.message,
            created_at: new Date().toISOString(),
            extra_data: {
              mood_expression: this.pendingGreeting.mood,
              action: this.pendingGreeting.action,
            },
          })
        }
        this.pendingGreeting = null
      }
    },

    async createPersona(data) {
      const res = await petApi.createPersona(data)
      const d = res.data?.data || res.data
      this.persona = d.persona
      if (d.persona?.emotional_state) {
        this.emotion = d.persona.emotional_state
      }
      this.startHeartbeat()
      return d.persona
    },

    async createFromTemplate(key, overrides = {}) {
      const res = await petApi.createFromTemplate(key, overrides)
      const d = res.data?.data || res.data
      this.persona = d.persona
      if (d.persona?.emotional_state) {
        this.emotion = d.persona.emotional_state
      }
      this.startHeartbeat()
      return d.persona
    },

    async updatePersona(data) {
      if (!this.persona) return
      const res = await petApi.updatePersona(this.persona.id, data)
      const d = res.data?.data || res.data
      this.persona = d.persona
    },

    async deletePersona() {
      if (!this.persona) return
      await petApi.deletePersona(this.persona.id)
      this.persona = null
      this.messages = []
      this.stopHeartbeat()
    },

    async loadTemplates() {
      const res = await petApi.getTemplates()
      const d = res.data?.data || res.data
      this.templates = d.templates || []
      return this.templates
    },

    clearError() { this.error = null },
  },
})
