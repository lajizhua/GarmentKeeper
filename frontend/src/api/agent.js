/**
 * Agent API - 智能推荐助手 API 层
 */
import api from './index'

// 延长超时时间，因为 LLM 响应可能较慢
const agentApi = {
  /**
   * 获取会话列表
   */
  getConversations(params = {}) {
    return api.get('/agent/conversations', { params })
  },

  /**
   * 创建新会话
   */
  createConversation(data = {}) {
    return api.post('/agent/conversations', data)
  },

  /**
   * 获取会话详情及消息历史
   */
  getConversation(conversationId) {
    return api.get(`/agent/conversations/${conversationId}`)
  },

  /**
   * 删除会话
   */
  deleteConversation(conversationId) {
    return api.delete(`/agent/conversations/${conversationId}`)
  },

  /**
   * 发送消息
   * 注意：LLM 响应可能需要较长时间，设置 60s 超时
   */
  sendMessage(conversationId, content) {
    return api.post(
      `/agent/conversations/${conversationId}/chat`,
      { content },
      { timeout: 65000 } // 65秒超时，略大于后端60秒限制
    )
  },

  /**
   * 获取用户偏好设置
   */
  getPreferences() {
    return api.get('/agent/preferences')
  },

  /**
   * 更新用户偏好设置
   */
  updatePreferences(data) {
    return api.put('/agent/preferences', data)
  },

  /**
   * 获取推荐历史
   */
  getRecommendations(params = {}) {
    return api.get('/agent/recommendations', { params })
  },

  /**
   * 对推荐进行反馈
   */
  feedbackRecommendation(recommendationId, feedback) {
    return api.post(`/agent/recommendations/${recommendationId}/feedback`, {
      feedback
    })
  }
}

export default agentApi
