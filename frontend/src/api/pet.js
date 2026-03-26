/**
 * Pet API — 宠物 NPC 接口层
 */
import api from './index'

const petApi = {
  // ── Persona ──
  getActivePersona() {
    return api.get('/pet/persona')
  },
  listPersonas() {
    return api.get('/pet/persona/all')
  },
  createPersona(data) {
    return api.post('/pet/persona', data)
  },
  updatePersona(id, data) {
    return api.put(`/pet/persona/${id}`, data)
  },
  deletePersona(id) {
    return api.delete(`/pet/persona/${id}`)
  },
  activatePersona(id) {
    return api.post(`/pet/persona/${id}/activate`)
  },

  // ── Model Config ──
  updateModelConfig(id, data) {
    return api.put(`/pet/persona/${id}/model`, data)
  },
  testModelConnection(id) {
    return api.post(`/pet/persona/${id}/model/test`, {}, { timeout: 20000 })
  },

  // ── Chat ──
  chat(content, conversationId = null) {
    return api.post('/pet/chat', { content, conversation_id: conversationId }, { timeout: 65000 })
  },

  // ── Status & Interaction ──
  getStatus() {
    return api.get('/pet/status')
  },
  interact(action) {
    return api.post('/pet/interaction', { action })
  },

  // ── Memories ──
  getMemories(params = {}) {
    return api.get('/pet/memories', { params })
  },

  // ── Templates ──
  getTemplates() {
    return api.get('/pet/templates')
  },
  createFromTemplate(templateKey, overrides = {}) {
    return api.post('/pet/persona/from-template', { template_key: templateKey, ...overrides })
  },
}

export default petApi
