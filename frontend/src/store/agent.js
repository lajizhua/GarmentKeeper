import { defineStore } from 'pinia'
import agentApi from '@/api/agent'
import { getCached, setCached, removeCached } from '@/utils/storeCache'

const CONVERSATIONS_TTL = 5 * 60 * 1000
const MESSAGES_TTL = 30 * 60 * 1000

export const useAgentStore = defineStore('agent', {
  state: () => ({
    // 会话相关
    conversations: [],
    currentConversation: null,
    conversationsLoading: false,
    
    // 消息相关
    messages: [],
    messagesLoading: false,
    sending: false,
    
    // 偏好相关
    preferences: [],
    preferencesLoading: false,
    
    // 推荐历史
    recommendations: [],
    recommendationsLoading: false,
    
    // 错误状态
    error: null
  }),

  getters: {
    /**
     * 当前会话的消息列表
     */
    currentMessages: (state) => state.messages,
    
    /**
     * 是否正在等待 AI 响应
     */
    isWaitingResponse: (state) => state.sending,
    
    /**
     * 是否有活跃会话
     */
    hasActiveConversation: (state) => !!state.currentConversation,
    
    /**
     * 按偏好类型分组
     */
    preferencesByType: (state) => {
      const grouped = {}
      for (const pref of state.preferences) {
        if (!grouped[pref.preference_type]) {
          grouped[pref.preference_type] = []
        }
        grouped[pref.preference_type].push(pref)
      }
      return grouped
    }
  },

  actions: {
    /**
     * 获取会话列表
     */
    async fetchConversations() {
      const cached = getCached('conversations')
      if (cached) {
        this.conversations = cached
        this.conversationsLoading = false
        return this.conversations
      }

      this.conversationsLoading = true
      this.error = null
      try {
        const response = await agentApi.getConversations()
        const resData = response.data.data || response.data
        this.conversations = resData.items || resData.conversations || []
        setCached('conversations', this.conversations, CONVERSATIONS_TTL)
        return this.conversations
      } catch (err) {
        this.error = err.response?.data?.error || '获取会话列表失败'
        throw err
      } finally {
        this.conversationsLoading = false
      }
    },

    /**
     * 创建新会话
     */
    async createConversation(title = '') {
      this.error = null
      try {
        const response = await agentApi.createConversation({ title })
        const conversation = response.data.data || response.data
        this.conversations.unshift(conversation)
        this.currentConversation = conversation
        this.messages = []
        removeCached('conversations')
        return conversation
      } catch (err) {
        this.error = err.response?.data?.error || '创建会话失败'
        throw err
      }
    },

    /**
     * 加载会话详情及消息历史
     */
    async loadConversation(conversationId) {
      const cachedMessages = getCached('messages:' + conversationId)
      if (cachedMessages) {
        this.messages = cachedMessages.messages
        this.currentConversation = cachedMessages.conversation
        this.messagesLoading = false
        return cachedMessages
      }

      this.messagesLoading = true
      this.error = null
      try {
        const response = await agentApi.getConversation(conversationId)
        const resData = response.data.data || response.data
        const { messages, ...conversationInfo } = resData
        this.currentConversation = conversationInfo
        this.messages = messages || []
        setCached('messages:' + conversationId, {
          conversation: this.currentConversation,
          messages: this.messages
        }, MESSAGES_TTL)
        return resData
      } catch (err) {
        this.error = err.response?.data?.error || '加载会话失败'
        throw err
      } finally {
        this.messagesLoading = false
      }
    },

    /**
     * 删除会话
     */
    async deleteConversation(conversationId) {
      this.error = null
      try {
        await agentApi.deleteConversation(conversationId)
        this.conversations = this.conversations.filter(c => c.id !== conversationId)
        if (this.currentConversation?.id === conversationId) {
          this.currentConversation = null
          this.messages = []
        }
        removeCached('conversations')
        removeCached('messages:' + conversationId)
      } catch (err) {
        this.error = err.response?.data?.error || '删除会话失败'
        throw err
      }
    },

    /**
     * 发送消息
     */
    async sendMessage(content) {
      if (!this.currentConversation) {
        throw new Error('没有活跃的会话')
      }
      
      this.sending = true
      this.error = null
      
      // 先添加用户消息到本地
      const userMessage = {
        id: `temp-${Date.now()}`,
        role: 'user',
        content,
        created_at: new Date().toISOString(),
        _pending: true
      }
      this.messages.push(userMessage)
      
      // 添加一个占位的 AI 响应消息
      const thinkingMessage = {
        id: `thinking-${Date.now()}`,
        role: 'assistant',
        content: '',
        _thinking: true,
        created_at: new Date().toISOString()
      }
      this.messages.push(thinkingMessage)
      
      try {
        const response = await agentApi.sendMessage(
          this.currentConversation.id,
          content
        )
        const resData = response.data.data || response.data
        
        // 移除占位消息
        this.messages = this.messages.filter(m => !m._thinking)
        
        // 更新用户消息状态
        const userMsgIndex = this.messages.findIndex(m => m.id === userMessage.id)
        if (userMsgIndex !== -1) {
          this.messages[userMsgIndex] = {
            ...resData.user_message,
            _pending: false
          }
        }
        
        // 添加 AI 响应消息
        if (resData.agent_message) {
          this.messages.push(resData.agent_message)
        }
        
        // 更新会话的最后更新时间
        if (this.currentConversation) {
          this.currentConversation.updated_at = new Date().toISOString()
          setCached('messages:' + this.currentConversation.id, {
            conversation: this.currentConversation,
            messages: this.messages
          }, MESSAGES_TTL)
        }
        
        return resData
      } catch (err) {
        // 移除占位消息
        this.messages = this.messages.filter(m => !m._thinking)
        
        // 标记用户消息发送失败
        const userMsgIndex = this.messages.findIndex(m => m.id === userMessage.id)
        if (userMsgIndex !== -1) {
          this.messages[userMsgIndex]._failed = true
          this.messages[userMsgIndex]._pending = false
        }
        
        this.error = err.response?.data?.error || '发送消息失败，请重试'
        throw err
      } finally {
        this.sending = false
      }
    },

    /**
     * 重试发送失败的消息
     */
    async retryMessage(messageId) {
      const message = this.messages.find(m => m.id === messageId)
      if (!message || !message._failed) return
      
      // 移除失败的消息
      this.messages = this.messages.filter(m => m.id !== messageId)
      
      // 重新发送
      return this.sendMessage(message.content)
    },

    /**
     * 获取用户偏好
     */
    async fetchPreferences() {
      this.preferencesLoading = true
      this.error = null
      try {
        const response = await agentApi.getPreferences()
        const resData = response.data.data || response.data
        this.preferences = resData.preferences || []
        return this.preferences
      } catch (err) {
        this.error = err.response?.data?.error || '获取偏好失败'
        throw err
      } finally {
        this.preferencesLoading = false
      }
    },

    /**
     * 更新用户偏好
     */
    async updatePreferences(data) {
      this.error = null
      try {
        const response = await agentApi.updatePreferences(data)
        // 重新获取偏好列表
        await this.fetchPreferences()
        return response.data
      } catch (err) {
        this.error = err.response?.data?.error || '更新偏好失败'
        throw err
      }
    },

    /**
     * 获取推荐历史
     */
    async fetchRecommendations(params = {}) {
      this.recommendationsLoading = true
      this.error = null
      try {
        const response = await agentApi.getRecommendations(params)
        const resData = response.data.data || response.data
        this.recommendations = resData.items || resData.recommendations || []
        return resData
      } catch (err) {
        this.error = err.response?.data?.error || '获取推荐历史失败'
        throw err
      } finally {
        this.recommendationsLoading = false
      }
    },

    /**
     * 对推荐进行反馈
     */
    async feedbackRecommendation(recommendationId, feedback) {
      this.error = null
      try {
        const response = await agentApi.feedbackRecommendation(recommendationId, feedback)
        const resData = response.data.data || response.data
        
        // 更新本地推荐状态
        const index = this.recommendations.findIndex(r => r.id === recommendationId)
        if (index !== -1) {
          this.recommendations[index].feedback = feedback
        }
        
        return resData
      } catch (err) {
        this.error = err.response?.data?.error || '提交反馈失败'
        throw err
      }
    },

    /**
     * 清除当前会话
     */
    clearCurrentConversation() {
      this.currentConversation = null
      this.messages = []
    },

    /**
     * 清除错误
     */
    clearError() {
      this.error = null
    }
  }
})
