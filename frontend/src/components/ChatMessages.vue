<template>
  <div class="chat-container">
    <!-- 消息列表 -->
    <div class="messages-wrapper" ref="messagesWrapper">
      <div class="messages-list">
        <!-- 欢迎消息 -->
        <div v-if="messages.length === 0 && !loading" class="welcome-message">
          <div class="welcome-icon">👗</div>
          <h3>你好！我是你的穿搭助手</h3>
          <p>我可以帮你：</p>
          <ul>
            <li>根据场合推荐穿搭</li>
            <li>分析衣橱搭配建议</li>
            <li>记住你的穿衣偏好</li>
          </ul>
          <div class="quick-actions">
            <button 
              v-for="action in quickActions" 
              :key="action.text"
              @click="$emit('send', action.text)"
              class="quick-action-btn"
            >
              {{ action.label }}
            </button>
          </div>
        </div>

        <!-- 加载历史消息 -->
        <div v-if="loading" class="loading-messages">
          <div class="loading-spinner"></div>
          <span>加载中...</span>
        </div>

        <!-- 消息列表 -->
        <template v-else>
          <div 
            v-for="message in messages" 
            :key="message.id"
            :class="['message', message.role, { 
              'pending': message._pending,
              'failed': message._failed,
              'thinking': message._thinking
            }]"
          >
            <!-- 头像 -->
            <div class="message-avatar">
              <span v-if="message.role === 'user'">👤</span>
              <span v-else>🤖</span>
            </div>

            <!-- 消息内容 -->
            <div class="message-content">
              <!-- 思考中状态 -->
              <div v-if="message._thinking" class="thinking-indicator">
                <span class="dot"></span>
                <span class="dot"></span>
                <span class="dot"></span>
                <span class="thinking-text">正在思考...</span>
              </div>

              <!-- 普通消息 -->
              <template v-else>
                <div class="message-text" v-html="formatMessage(message.content)"></div>
                
                <!-- 推荐卡片 -->
                <div v-if="message.recommendations && message.recommendations.length > 0" class="recommendations">
                  <div 
                    v-for="rec in message.recommendations" 
                    :key="rec.id"
                    class="recommendation-card"
                  >
                    <div class="rec-header">
                      <span class="rec-occasion">{{ rec.occasion }}</span>
                      <span class="rec-style">{{ rec.style }}</span>
                    </div>
                    <div class="rec-items">
                      <div 
                        v-for="item in rec.garments" 
                        :key="item.id"
                        class="rec-item"
                        @click="$emit('view-garment', item)"
                      >
                        <img 
                          v-if="item.image_path" 
                          :src="item.image_path" 
                          :alt="item.name"
                        />
                        <div v-else class="no-image">{{ item.name?.charAt(0) || '?' }}</div>
                        <span class="item-name">{{ item.name || item.category }}</span>
                      </div>
                    </div>
                    <p v-if="rec.reason" class="rec-reason">{{ rec.reason }}</p>
                    
                    <!-- 反馈按钮 -->
                    <div class="rec-feedback" v-if="!rec.feedback">
                      <button 
                        @click="$emit('feedback', rec.id, 'like')"
                        class="feedback-btn like"
                        title="喜欢这个推荐"
                      >
                        👍
                      </button>
                      <button 
                        @click="$emit('feedback', rec.id, 'dislike')"
                        class="feedback-btn dislike"
                        title="不喜欢这个推荐"
                      >
                        👎
                      </button>
                    </div>
                    <div v-else class="rec-feedback-done">
                      <span v-if="rec.feedback === 'like'">👍 已收藏</span>
                      <span v-else>👎 已记录</span>
                    </div>
                  </div>
                </div>

                <!-- 消息时间 -->
                <div class="message-time">
                  {{ formatTime(message.created_at) }}
                  <span v-if="message._failed" class="failed-label">
                    发送失败
                    <button @click="$emit('retry', message.id)" class="retry-btn">重试</button>
                  </span>
                </div>
              </template>
            </div>
          </div>
        </template>
      </div>
    </div>

    <!-- 输入区域 -->
    <div class="input-area">
      <div class="input-wrapper">
        <textarea
          v-model="inputText"
          @keydown.enter.prevent="handleSend"
          :disabled="sending"
          placeholder="输入消息，描述你想要的穿搭场景..."
          rows="1"
          ref="inputRef"
        ></textarea>
        <button 
          @click="handleSend"
          :disabled="!inputText.trim() || sending"
          class="send-btn"
        >
          <span v-if="sending" class="loading-spinner small"></span>
          <span v-else>发送</span>
        </button>
      </div>
      <div class="input-tips">
        <span>按 Enter 发送，Shift + Enter 换行</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, nextTick, onMounted } from 'vue'

const props = defineProps({
  messages: {
    type: Array,
    default: () => []
  },
  loading: {
    type: Boolean,
    default: false
  },
  sending: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['send', 'retry', 'feedback', 'view-garment'])

const inputText = ref('')
const inputRef = ref(null)
const messagesWrapper = ref(null)

// 快捷操作
const quickActions = [
  { label: '今天穿什么？', text: '今天穿什么比较好？' },
  { label: '参加婚礼', text: '下周要参加朋友的婚礼，请推荐一套正式但不抢风头的穿搭' },
  { label: '商务会议', text: '明天有重要的商务会议，需要专业但舒适的穿搭' },
  { label: '休闲约会', text: '周末约会，想要休闲但又有点特别的穿搭' }
]

// 发送消息
const handleSend = (e) => {
  // Shift + Enter 换行
  if (e.shiftKey) {
    return
  }
  
  const text = inputText.value.trim()
  if (!text || props.sending) return
  
  emit('send', text)
  inputText.value = ''
  
  // 重置输入框高度
  nextTick(() => {
    if (inputRef.value) {
      inputRef.value.style.height = 'auto'
    }
  })
}

// 自动调整输入框高度
const adjustTextareaHeight = () => {
  if (inputRef.value) {
    inputRef.value.style.height = 'auto'
    inputRef.value.style.height = Math.min(inputRef.value.scrollHeight, 120) + 'px'
  }
}

// 格式化消息内容（支持简单的 Markdown）
const formatMessage = (content) => {
  if (!content) return ''
  
  return content
    // 换行
    .replace(/\n/g, '<br>')
    // 粗体
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    // 列表项
    .replace(/^[-•]\s+(.+)/gm, '<li>$1</li>')
}

// 格式化时间
const formatTime = (dateStr) => {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  const now = new Date()
  const isToday = date.toDateString() === now.toDateString()
  
  if (isToday) {
    return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
  }
  return date.toLocaleDateString('zh-CN', { 
    month: 'short', 
    day: 'numeric',
    hour: '2-digit', 
    minute: '2-digit' 
  })
}

// 滚动到底部
const scrollToBottom = () => {
  nextTick(() => {
    if (messagesWrapper.value) {
      messagesWrapper.value.scrollTop = messagesWrapper.value.scrollHeight
    }
  })
}

// 监听消息变化，自动滚动
watch(() => props.messages.length, () => {
  scrollToBottom()
})

// 监听输入变化，调整高度
watch(inputText, () => {
  adjustTextareaHeight()
})

onMounted(() => {
  scrollToBottom()
})

// 暴露方法供父组件调用
defineExpose({
  scrollToBottom,
  focus: () => inputRef.value?.focus()
})
</script>

<style scoped>
.chat-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: var(--bg-color);
}

.messages-wrapper {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  scroll-behavior: smooth;
}

.messages-list {
  max-width: 800px;
  margin: 0 auto;
}

/* 欢迎消息 */
.welcome-message {
  text-align: center;
  padding: 40px 20px;
}

.welcome-icon {
  font-size: 64px;
  margin-bottom: 16px;
}

.welcome-message h3 {
  margin: 0 0 12px;
  font-size: 24px;
}

.welcome-message p {
  color: var(--text-light);
  margin-bottom: 8px;
}

.welcome-message ul {
  list-style: none;
  padding: 0;
  margin: 0 0 24px;
  color: var(--text-light);
}

.welcome-message li {
  padding: 4px 0;
}

.welcome-message li::before {
  content: '✓ ';
  color: var(--primary-color);
}

.quick-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: center;
}

.quick-action-btn {
  padding: 10px 16px;
  background: white;
  border: 1px solid var(--border-color);
  border-radius: 20px;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
}

.quick-action-btn:hover {
  border-color: var(--primary-color);
  color: var(--primary-color);
}

/* 加载状态 */
.loading-messages {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 40px;
  color: var(--text-light);
  gap: 12px;
}

/* 消息样式 */
.message {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.message.user {
  flex-direction: row-reverse;
}

.message-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--card-bg);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  flex-shrink: 0;
}

.message.user .message-avatar {
  background: var(--primary-color);
}

.message-content {
  max-width: 70%;
  min-width: 60px;
}

.message.user .message-content {
  text-align: right;
}

.message-text {
  padding: 12px 16px;
  border-radius: 16px;
  background: var(--card-bg);
  display: inline-block;
  text-align: left;
  line-height: 1.5;
  word-break: break-word;
}

.message.user .message-text {
  background: var(--primary-color);
  color: white;
  border-bottom-right-radius: 4px;
}

.message.assistant .message-text {
  border-bottom-left-radius: 4px;
}

.message.pending .message-text {
  opacity: 0.7;
}

.message.failed .message-text {
  background: #ffebee;
  border: 1px solid #ef5350;
}

/* 思考中动画 */
.thinking-indicator {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 12px 16px;
  background: var(--card-bg);
  border-radius: 16px;
  border-bottom-left-radius: 4px;
}

.thinking-indicator .dot {
  width: 8px;
  height: 8px;
  background: var(--primary-color);
  border-radius: 50%;
  animation: bounce 1.4s infinite ease-in-out both;
}

.thinking-indicator .dot:nth-child(1) {
  animation-delay: -0.32s;
}

.thinking-indicator .dot:nth-child(2) {
  animation-delay: -0.16s;
}

@keyframes bounce {
  0%, 80%, 100% {
    transform: scale(0);
  }
  40% {
    transform: scale(1);
  }
}

.thinking-text {
  margin-left: 8px;
  color: var(--text-light);
  font-size: 13px;
}

/* 消息时间 */
.message-time {
  font-size: 11px;
  color: var(--text-light);
  margin-top: 4px;
  padding: 0 4px;
}

.failed-label {
  color: #ef5350;
  margin-left: 8px;
}

.retry-btn {
  color: var(--primary-color);
  background: none;
  border: none;
  padding: 0 4px;
  cursor: pointer;
  font-size: 11px;
  text-decoration: underline;
}

/* 推荐卡片 */
.recommendations {
  margin-top: 12px;
}

.recommendation-card {
  background: white;
  border: 1px solid var(--border-color);
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 12px;
}

.rec-header {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.rec-occasion {
  background: var(--primary-color);
  color: white;
  padding: 4px 10px;
  border-radius: 12px;
  font-size: 12px;
}

.rec-style {
  background: var(--bg-color);
  padding: 4px 10px;
  border-radius: 12px;
  font-size: 12px;
}

.rec-items {
  display: flex;
  gap: 12px;
  overflow-x: auto;
  padding-bottom: 8px;
  -webkit-overflow-scrolling: touch;
}

.rec-item {
  flex-shrink: 0;
  width: 80px;
  text-align: center;
  cursor: pointer;
  transition: transform 0.2s;
}

.rec-item:hover {
  transform: scale(1.05);
}

.rec-item img {
  width: 80px;
  height: 80px;
  object-fit: cover;
  border-radius: 8px;
  background: var(--bg-color);
}

.rec-item .no-image {
  width: 80px;
  height: 80px;
  background: var(--bg-color);
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  color: var(--text-light);
}

.rec-item .item-name {
  display: block;
  font-size: 11px;
  margin-top: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.rec-reason {
  margin: 12px 0 0;
  font-size: 13px;
  color: var(--text-light);
  padding: 10px;
  background: var(--bg-color);
  border-radius: 8px;
}

.rec-feedback {
  display: flex;
  gap: 8px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--border-color);
}

.feedback-btn {
  padding: 6px 16px;
  border: 1px solid var(--border-color);
  border-radius: 16px;
  background: white;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 16px;
}

.feedback-btn.like:hover {
  background: #e8f5e9;
  border-color: #4caf50;
}

.feedback-btn.dislike:hover {
  background: #ffebee;
  border-color: #ef5350;
}

.rec-feedback-done {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--border-color);
  font-size: 13px;
  color: var(--text-light);
}

/* 输入区域 */
.input-area {
  padding: 16px;
  background: white;
  border-top: 1px solid var(--border-color);
}

.input-wrapper {
  max-width: 800px;
  margin: 0 auto;
  display: flex;
  gap: 12px;
  align-items: flex-end;
}

.input-wrapper textarea {
  flex: 1;
  padding: 12px 16px;
  border: 1px solid var(--border-color);
  border-radius: 24px;
  resize: none;
  font-size: 15px;
  line-height: 1.4;
  max-height: 120px;
  transition: border-color 0.2s;
}

.input-wrapper textarea:focus {
  outline: none;
  border-color: var(--primary-color);
}

.send-btn {
  padding: 12px 24px;
  background: var(--primary-color);
  color: white;
  border: none;
  border-radius: 24px;
  font-size: 15px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  gap: 6px;
}

.send-btn:hover:not(:disabled) {
  background: var(--primary-dark);
}

.send-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.input-tips {
  max-width: 800px;
  margin: 8px auto 0;
  font-size: 11px;
  color: var(--text-light);
  text-align: center;
}

/* Loading spinner */
.loading-spinner {
  width: 24px;
  height: 24px;
  border: 2px solid var(--border-color);
  border-top-color: var(--primary-color);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

.loading-spinner.small {
  width: 16px;
  height: 16px;
  border-width: 2px;
  border-color: rgba(255, 255, 255, 0.3);
  border-top-color: white;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

/* 响应式 */
@media (max-width: 768px) {
  .message-content {
    max-width: 85%;
  }
  
  .quick-action-btn {
    font-size: 13px;
    padding: 8px 12px;
  }
  
  .rec-item {
    width: 70px;
  }
  
  .rec-item img,
  .rec-item .no-image {
    width: 70px;
    height: 70px;
  }
}
</style>
