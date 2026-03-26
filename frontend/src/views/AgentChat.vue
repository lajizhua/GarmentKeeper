<template>
  <div class="agent-chat-page">
    <!-- 侧边栏：会话列表 -->
    <aside class="sidebar" :class="{ 'collapsed': sidebarCollapsed }">
      <div class="sidebar-header">
        <h2>对话历史</h2>
        <button @click="createNewConversation" class="new-chat-btn" title="新建对话">
          <span>+</span>
        </button>
      </div>
      
      <div class="conversations-list">
        <div v-if="agentStore.conversationsLoading" class="loading-state">
          <div class="loading-spinner"></div>
        </div>
        
        <div v-else-if="agentStore.conversations.length === 0" class="empty-state">
          <p>暂无对话记录</p>
          <button @click="createNewConversation" class="btn-primary">开始对话</button>
        </div>
        
        <template v-else>
          <div
            v-for="conv in agentStore.conversations"
            :key="conv.id"
            :class="['conversation-item', { 'active': agentStore.currentConversation?.id === conv.id }]"
            @click="selectConversation(conv.id)"
          >
            <div class="conv-info">
              <span class="conv-title">{{ conv.title || '新对话' }}</span>
              <span class="conv-time">{{ formatDate(conv.updated_at) }}</span>
            </div>
            <button 
              @click.stop="deleteConversation(conv.id)" 
              class="delete-btn"
              title="删除对话"
            >
              🗑️
            </button>
          </div>
        </template>
      </div>
      
      <!-- 偏好设置入口 -->
      <div class="sidebar-footer">
        <button @click="showPreferences = true" class="preferences-btn">
          ⚙️ 穿搭偏好设置
        </button>
      </div>
    </aside>

    <!-- 移动端侧边栏切换按钮 -->
    <button 
      class="sidebar-toggle" 
      @click="sidebarCollapsed = !sidebarCollapsed"
    >
      {{ sidebarCollapsed ? '☰' : '✕' }}
    </button>

    <!-- 主聊天区域 -->
    <main class="chat-main">
      <ChatMessages
        ref="chatRef"
        :messages="agentStore.messages"
        :loading="agentStore.messagesLoading"
        :sending="agentStore.sending"
        @send="handleSendMessage"
        @retry="handleRetry"
        @feedback="handleFeedback"
        @view-garment="viewGarment"
      />
    </main>

    <!-- 偏好设置弹窗 -->
    <div v-if="showPreferences" class="modal-overlay" @click.self="showPreferences = false">
      <div class="modal preferences-modal">
        <div class="modal-header">
          <h3>穿搭偏好设置</h3>
          <button class="modal-close" @click="showPreferences = false">&times;</button>
        </div>
        <div class="modal-body">
          <div v-if="agentStore.preferencesLoading" class="loading-state">
            <div class="loading-spinner"></div>
          </div>
          <template v-else>
            <p class="preferences-desc">
              设置你的穿搭偏好，AI 助手会根据这些信息为你提供更个性化的推荐。
            </p>
            
            <div class="preference-section">
              <h4>风格偏好</h4>
              <div class="preference-tags">
                <button
                  v-for="style in styleOptions"
                  :key="style"
                  :class="['tag', { 'active': selectedStyles.includes(style) }]"
                  @click="togglePreference('style', style)"
                >
                  {{ style }}
                </button>
              </div>
            </div>
            
            <div class="preference-section">
              <h4>颜色偏好</h4>
              <div class="preference-tags">
                <button
                  v-for="color in colorOptions"
                  :key="color"
                  :class="['tag', { 'active': selectedColors.includes(color) }]"
                  @click="togglePreference('color', color)"
                >
                  {{ color }}
                </button>
              </div>
            </div>
            
            <div class="preference-section">
              <h4>不喜欢的元素</h4>
              <div class="preference-tags">
                <button
                  v-for="dislike in dislikeOptions"
                  :key="dislike"
                  :class="['tag dislike', { 'active': selectedDislikes.includes(dislike) }]"
                  @click="togglePreference('dislike', dislike)"
                >
                  {{ dislike }}
                </button>
              </div>
            </div>
          </template>
        </div>
        <div class="modal-footer">
          <button @click="showPreferences = false" class="btn-secondary">取消</button>
          <button @click="savePreferences" class="btn-primary" :disabled="savingPreferences">
            {{ savingPreferences ? '保存中...' : '保存' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 服饰详情弹窗 -->
    <div v-if="selectedGarment" class="modal-overlay" @click.self="selectedGarment = null">
      <div class="modal garment-modal">
        <div class="modal-header">
          <h3>{{ selectedGarment.name || '服饰详情' }}</h3>
          <button class="modal-close" @click="selectedGarment = null">&times;</button>
        </div>
        <div class="modal-body">
          <div class="garment-image">
            <img 
              v-if="selectedGarment.image_path" 
              :src="selectedGarment.image_path" 
              :alt="selectedGarment.name"
            />
            <div v-else class="no-image-large">暂无图片</div>
          </div>
          <div class="garment-info">
            <div v-if="selectedGarment.category" class="info-item">
              <span class="label">分类:</span>
              <span>{{ selectedGarment.category }}</span>
            </div>
            <div v-if="selectedGarment.brand" class="info-item">
              <span class="label">品牌:</span>
              <span>{{ selectedGarment.brand }}</span>
            </div>
            <div v-if="selectedGarment.color" class="info-item">
              <span class="label">颜色:</span>
              <span>{{ selectedGarment.color }}</span>
            </div>
            <div v-if="selectedGarment.season" class="info-item">
              <span class="label">季节:</span>
              <span>{{ selectedGarment.season }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 错误提示 -->
    <div v-if="agentStore.error" class="error-toast" @click="agentStore.clearError()">
      {{ agentStore.error }}
      <span class="close">✕</span>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from 'vue'
import { useAgentStore } from '@/store/agent'
import ChatMessages from '@/components/ChatMessages.vue'

const agentStore = useAgentStore()

const chatRef = ref(null)
const sidebarCollapsed = ref(window.innerWidth < 768)
const showPreferences = ref(false)
const savingPreferences = ref(false)
const selectedGarment = ref(null)

// 偏好选项
const styleOptions = ['简约', '休闲', '商务', '运动', '优雅', '街头', '复古', '甜美']
const colorOptions = ['黑色系', '白色系', '灰色系', '蓝色系', '棕色系', '绿色系', '红色系', '彩色']
const dislikeOptions = ['过于鲜艳', '紧身', '宽松', '露肤', '繁复图案', '亮片', '蕾丝']

// 已选偏好
const selectedStyles = ref([])
const selectedColors = ref([])
const selectedDislikes = ref([])

// 从 store 同步偏好
watch(() => agentStore.preferences, (prefs) => {
  selectedStyles.value = prefs
    .filter(p => p.preference_type === 'style' && p.weight > 0)
    .map(p => p.preference_value)
  selectedColors.value = prefs
    .filter(p => p.preference_type === 'color' && p.weight > 0)
    .map(p => p.preference_value)
  selectedDislikes.value = prefs
    .filter(p => p.preference_type === 'dislike' || p.weight < 0)
    .map(p => p.preference_value)
}, { immediate: true })

onMounted(async () => {
  // 获取会话列表
  await agentStore.fetchConversations()
  
  // 如果没有会话，自动创建一个
  if (agentStore.conversations.length === 0) {
    await createNewConversation()
  } else {
    // 加载最近的会话
    await selectConversation(agentStore.conversations[0].id)
  }
  
  // 获取偏好设置
  await agentStore.fetchPreferences()
})

// 创建新会话
const createNewConversation = async () => {
  try {
    await agentStore.createConversation()
    // 移动端自动收起侧边栏
    if (window.innerWidth < 768) {
      sidebarCollapsed.value = true
    }
  } catch (err) {
    console.error('创建会话失败:', err)
  }
}

// 选择会话
const selectConversation = async (conversationId) => {
  try {
    await agentStore.loadConversation(conversationId)
    // 移动端自动收起侧边栏
    if (window.innerWidth < 768) {
      sidebarCollapsed.value = true
    }
  } catch (err) {
    console.error('加载会话失败:', err)
  }
}

// 删除会话
const deleteConversation = async (conversationId) => {
  if (!confirm('确定要删除这个对话吗？')) return
  
  try {
    await agentStore.deleteConversation(conversationId)
    // 如果删除的是当前会话，创建新会话
    if (!agentStore.currentConversation && agentStore.conversations.length === 0) {
      await createNewConversation()
    } else if (!agentStore.currentConversation && agentStore.conversations.length > 0) {
      await selectConversation(agentStore.conversations[0].id)
    }
  } catch (err) {
    console.error('删除会话失败:', err)
  }
}

// 发送消息
const handleSendMessage = async (content) => {
  // 如果没有活跃会话，先创建一个
  if (!agentStore.currentConversation) {
    await createNewConversation()
  }
  
  try {
    await agentStore.sendMessage(content)
  } catch (err) {
    console.error('发送消息失败:', err)
  }
}

// 重试发送
const handleRetry = async (messageId) => {
  try {
    await agentStore.retryMessage(messageId)
  } catch (err) {
    console.error('重试失败:', err)
  }
}

// 反馈推荐
const handleFeedback = async (recommendationId, feedback) => {
  try {
    await agentStore.feedbackRecommendation(recommendationId, feedback)
  } catch (err) {
    console.error('反馈失败:', err)
  }
}

// 查看服饰详情
const viewGarment = (garment) => {
  selectedGarment.value = garment
}

// 切换偏好选择
const togglePreference = (type, value) => {
  let target
  if (type === 'style') target = selectedStyles
  else if (type === 'color') target = selectedColors
  else target = selectedDislikes
  
  const index = target.value.indexOf(value)
  if (index > -1) {
    target.value.splice(index, 1)
  } else {
    target.value.push(value)
  }
}

// 保存偏好
const savePreferences = async () => {
  savingPreferences.value = true
  try {
    await agentStore.updatePreferences({
      styles: selectedStyles.value,
      colors: selectedColors.value,
      dislikes: selectedDislikes.value
    })
    showPreferences.value = false
  } catch (err) {
    console.error('保存偏好失败:', err)
  } finally {
    savingPreferences.value = false
  }
}

// 格式化日期
const formatDate = (dateStr) => {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  const now = new Date()
  const diffDays = Math.floor((now - date) / (1000 * 60 * 60 * 24))
  
  if (diffDays === 0) return '今天'
  if (diffDays === 1) return '昨天'
  if (diffDays < 7) return `${diffDays}天前`
  
  return date.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })
}
</script>

<style scoped>
.agent-chat-page {
  display: flex;
  height: 100vh;
  height: calc(100vh - 60px); /* 减去底部导航栏高度 */
  background: var(--bg-color);
  position: relative;
}

/* 侧边栏 */
.sidebar {
  width: 280px;
  background: white;
  border-right: 1px solid var(--border-color);
  display: flex;
  flex-direction: column;
  transition: transform 0.3s ease;
}

.sidebar-header {
  padding: 16px;
  border-bottom: 1px solid var(--border-color);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.sidebar-header h2 {
  margin: 0;
  font-size: 16px;
}

.new-chat-btn {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--primary-color);
  color: white;
  border: none;
  font-size: 20px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background 0.2s;
}

.new-chat-btn:hover {
  background: var(--primary-dark);
}

.conversations-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.conversation-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s;
  margin-bottom: 4px;
}

.conversation-item:hover {
  background: var(--bg-color);
}

.conversation-item.active {
  background: var(--primary-light);
}

.conv-info {
  flex: 1;
  min-width: 0;
}

.conv-title {
  display: block;
  font-size: 14px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.conv-time {
  display: block;
  font-size: 11px;
  color: var(--text-light);
  margin-top: 2px;
}

.delete-btn {
  opacity: 0;
  background: none;
  border: none;
  font-size: 14px;
  cursor: pointer;
  padding: 4px;
  transition: opacity 0.2s;
}

.conversation-item:hover .delete-btn {
  opacity: 0.6;
}

.delete-btn:hover {
  opacity: 1 !important;
}

.sidebar-footer {
  padding: 16px;
  border-top: 1px solid var(--border-color);
}

.preferences-btn {
  width: 100%;
  padding: 10px;
  background: var(--bg-color);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
}

.preferences-btn:hover {
  border-color: var(--primary-color);
  color: var(--primary-color);
}

/* 侧边栏切换按钮 */
.sidebar-toggle {
  display: none;
  position: absolute;
  top: 10px;
  left: 10px;
  z-index: 100;
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: white;
  border: 1px solid var(--border-color);
  font-size: 20px;
  cursor: pointer;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

/* 主聊天区域 */
.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

/* 弹窗样式 */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
  padding: 20px;
}

.modal {
  background: white;
  border-radius: 16px;
  width: 100%;
  max-width: 500px;
  max-height: 80vh;
  display: flex;
  flex-direction: column;
}

.modal-header {
  padding: 16px 20px;
  border-bottom: 1px solid var(--border-color);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.modal-header h3 {
  margin: 0;
  font-size: 18px;
}

.modal-close {
  background: none;
  border: none;
  font-size: 24px;
  cursor: pointer;
  color: var(--text-light);
  padding: 0;
  line-height: 1;
}

.modal-body {
  padding: 20px;
  overflow-y: auto;
  flex: 1;
}

.modal-footer {
  padding: 16px 20px;
  border-top: 1px solid var(--border-color);
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

/* 偏好设置弹窗 */
.preferences-desc {
  color: var(--text-light);
  margin-bottom: 20px;
  font-size: 14px;
}

.preference-section {
  margin-bottom: 24px;
}

.preference-section h4 {
  margin: 0 0 12px;
  font-size: 14px;
}

.preference-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.preference-tags .tag {
  padding: 8px 16px;
  border: 1px solid var(--border-color);
  border-radius: 20px;
  background: white;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.2s;
}

.preference-tags .tag:hover {
  border-color: var(--primary-color);
}

.preference-tags .tag.active {
  background: var(--primary-color);
  border-color: var(--primary-color);
  color: white;
}

.preference-tags .tag.dislike.active {
  background: #ef5350;
  border-color: #ef5350;
}

/* 服饰详情弹窗 */
.garment-image {
  margin-bottom: 16px;
  border-radius: 12px;
  overflow: hidden;
}

.garment-image img {
  width: 100%;
  max-height: 300px;
  object-fit: contain;
  background: var(--bg-color);
}

.no-image-large {
  width: 100%;
  height: 200px;
  background: var(--bg-color);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-light);
}

.garment-info {
  display: grid;
  gap: 12px;
}

.info-item {
  display: flex;
  gap: 12px;
}

.info-item .label {
  color: var(--text-light);
  min-width: 50px;
}

/* 错误提示 */
.error-toast {
  position: fixed;
  bottom: 80px;
  left: 50%;
  transform: translateX(-50%);
  background: #ef5350;
  color: white;
  padding: 12px 20px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  gap: 12px;
  cursor: pointer;
  z-index: 1001;
  animation: slideUp 0.3s ease;
}

@keyframes slideUp {
  from {
    opacity: 0;
    transform: translateX(-50%) translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateX(-50%) translateY(0);
  }
}

.error-toast .close {
  opacity: 0.7;
}

/* 加载和空状态 */
.loading-state,
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
  color: var(--text-light);
  gap: 16px;
}

.loading-spinner {
  width: 32px;
  height: 32px;
  border: 3px solid var(--border-color);
  border-top-color: var(--primary-color);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

/* 响应式 */
@media (max-width: 768px) {
  .sidebar {
    position: absolute;
    top: 0;
    left: 0;
    bottom: 0;
    z-index: 50;
    box-shadow: 2px 0 8px rgba(0, 0, 0, 0.1);
  }
  
  .sidebar.collapsed {
    transform: translateX(-100%);
  }
  
  .sidebar-toggle {
    display: flex;
    align-items: center;
    justify-content: center;
  }
  
  .chat-main {
    padding-top: 50px;
  }
}

/* 按钮样式 */
.btn-primary {
  padding: 10px 20px;
  background: var(--primary-color);
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
  transition: background 0.2s;
}

.btn-primary:hover:not(:disabled) {
  background: var(--primary-dark);
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-secondary {
  padding: 10px 20px;
  background: white;
  color: var(--text-color);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-secondary:hover {
  border-color: var(--primary-color);
  color: var(--primary-color);
}
</style>
