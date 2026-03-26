<template>
  <div class="pet-chat-panel" :class="{ mobile: isMobile }">
    <!-- Header -->
    <div class="chat-header">
      <div class="header-left">
        <span class="pet-name">{{ petEmoji }} {{ petName }}</span>
        <span class="mood-tag">{{ moodLabel }}</span>
      </div>
      <div class="header-actions">
        <button class="icon-btn" @click="$emit('settings')" title="设置">⚙️</button>
        <button class="icon-btn" @click="$emit('close')" title="关闭">✕</button>
      </div>
    </div>

    <!-- Messages -->
    <div class="chat-body" ref="chatBody">
      <div v-if="!messages.length" class="welcome">
        <div class="welcome-emoji">{{ petEmoji }}</div>
        <p class="welcome-text">和{{ petName }}聊聊吧~</p>
        <div class="quick-btns">
          <button @click="quickSend('今天穿什么好？')">👔 穿什么</button>
          <button @click="quickSend('帮我搭配休闲装')">☕ 休闲搭配</button>
          <button @click="quickSend('你好呀')">👋 打招呼</button>
        </div>
      </div>

      <div v-for="msg in messages" :key="msg.id" :class="['msg', msg.role]">
        <div class="msg-avatar">{{ msg.role === 'user' ? '👤' : petEmoji }}</div>
        <div class="msg-bubble">
          <div v-if="msg._thinking" class="thinking-dots">
            <span></span><span></span><span></span>
          </div>
          <div v-else class="msg-text">{{ msg.content }}</div>
          <div v-if="msg.extra_data?.items?.length" class="rec-items">
            <div v-for="item in msg.extra_data.items" :key="item.garment_id" class="rec-chip">
              👔 {{ item.reason || '推荐' }}
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Input -->
    <div class="chat-footer">
      <textarea
        v-model="input"
        @keydown.enter.exact.prevent="handleSend"
        :disabled="sending"
        placeholder="说点什么..."
        rows="1"
        ref="inputEl"
      ></textarea>
      <button class="send-btn" @click="handleSend" :disabled="!input.trim() || sending">
        {{ sending ? '···' : '发送' }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, nextTick, computed, onMounted } from 'vue'

const MOOD_LABELS = {
  happy: '😊 开心', sad: '😢 难过', excited: '🤩 兴奋',
  neutral: '😐 平静', angry: '😤 不爽', sleepy: '😴 困了', alert: '👀 专注',
}

const props = defineProps({
  messages: { type: Array, default: () => [] },
  sending: { type: Boolean, default: false },
  petName: { type: String, default: '宠物' },
  petEmoji: { type: String, default: '🐱' },
  petMood: { type: String, default: 'neutral' },
})
const emit = defineEmits(['send', 'close', 'settings'])

const input = ref('')
const chatBody = ref(null)
const inputEl = ref(null)
const isMobile = ref(window.innerWidth <= 768)

const moodLabel = computed(() => MOOD_LABELS[props.petMood] || '😐 平静')

function handleSend() {
  const text = input.value.trim()
  if (!text || props.sending) return
  emit('send', text)
  input.value = ''
}

function quickSend(text) {
  emit('send', text)
}

function scrollToBottom() {
  nextTick(() => {
    if (chatBody.value) {
      chatBody.value.scrollTop = chatBody.value.scrollHeight
    }
  })
}

watch(() => props.messages.length, scrollToBottom)

onMounted(() => {
  scrollToBottom()
  window.addEventListener('resize', () => { isMobile.value = window.innerWidth <= 768 })
})
</script>

<style scoped>
.pet-chat-panel {
  position: absolute;
  bottom: calc(100% + 12px);
  right: 0;
  width: 360px;
  max-height: 450px;
  background: var(--card-bg, #fff);
  border-radius: 16px;
  box-shadow: 0 10px 40px rgba(0,0,0,0.18);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  z-index: 10;
}
.pet-chat-panel.mobile {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  width: 100%;
  max-height: 60vh;
  border-radius: 16px 16px 0 0;
}

/* Header */
.chat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border-bottom: 1px solid var(--border-color, #eee);
  background: var(--card-bg, #fff);
  flex-shrink: 0;
}
.header-left { display: flex; align-items: center; gap: 8px; }
.pet-name { font-weight: 600; font-size: 15px; }
.mood-tag {
  font-size: 12px;
  color: var(--text-light, #666);
  background: var(--bg-color, #f5f5f5);
  padding: 2px 8px;
  border-radius: 10px;
}
.header-actions { display: flex; gap: 4px; }
.icon-btn {
  background: none;
  border: none;
  font-size: 16px;
  cursor: pointer;
  padding: 4px 6px;
  border-radius: 6px;
  color: var(--text-light, #666);
}
.icon-btn:hover { background: var(--bg-color, #f5f5f5); }

/* Body */
.chat-body {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  -webkit-overflow-scrolling: touch;
}

/* Welcome */
.welcome {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 24px 0;
  gap: 12px;
}
.welcome-emoji { font-size: 48px; }
.welcome-text { color: var(--text-light, #666); font-size: 14px; }
.quick-btns { display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; }
.quick-btns button {
  background: var(--bg-color, #f5f5f5);
  border: 1px solid var(--border-color, #ddd);
  border-radius: 20px;
  padding: 6px 14px;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.2s;
}
.quick-btns button:hover {
  background: var(--primary-color, #4a90a4);
  color: #fff;
  border-color: var(--primary-color, #4a90a4);
}

/* Messages */
.msg {
  display: flex;
  gap: 8px;
  margin-bottom: 14px;
  animation: msgFadeIn 0.25s ease;
}
.msg.user { flex-direction: row-reverse; }
.msg-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--bg-color, #f0f0f0);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  flex-shrink: 0;
}
.msg-bubble {
  max-width: 75%;
  padding: 10px 14px;
  border-radius: 14px;
  font-size: 14px;
  line-height: 1.5;
  word-break: break-word;
}
.msg.assistant .msg-bubble {
  background: var(--bg-color, #f5f5f5);
  color: var(--text-color, #333);
  border-bottom-left-radius: 4px;
}
.msg.user .msg-bubble {
  background: var(--primary-color, #4a90a4);
  color: #fff;
  border-bottom-right-radius: 4px;
}

/* Thinking dots */
.thinking-dots { display: flex; gap: 4px; padding: 4px 0; }
.thinking-dots span {
  width: 7px; height: 7px; border-radius: 50%;
  background: var(--text-light, #999);
  animation: dotBounce 1.4s ease-in-out infinite;
}
.thinking-dots span:nth-child(2) { animation-delay: -0.16s; }
.thinking-dots span:nth-child(3) { animation-delay: -0.32s; }

/* Recommendation chips */
.rec-items { margin-top: 8px; display: flex; flex-wrap: wrap; gap: 4px; }
.rec-chip {
  font-size: 12px;
  background: rgba(255,255,255,0.3);
  padding: 3px 8px;
  border-radius: 8px;
}

/* Footer */
.chat-footer {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  padding: 12px 16px;
  border-top: 1px solid var(--border-color, #eee);
  background: var(--card-bg, #fff);
  flex-shrink: 0;
}
.chat-footer textarea {
  flex: 1;
  resize: none;
  border: 1px solid var(--border-color, #ddd);
  border-radius: 20px;
  padding: 8px 14px;
  font-size: 14px;
  max-height: 80px;
  outline: none;
  font-family: inherit;
}
.chat-footer textarea:focus {
  border-color: var(--primary-color, #4a90a4);
}
.send-btn {
  background: var(--primary-color, #4a90a4);
  color: #fff;
  border: none;
  border-radius: 20px;
  padding: 8px 18px;
  font-size: 14px;
  cursor: pointer;
  flex-shrink: 0;
  transition: background 0.2s;
}
.send-btn:disabled { background: #ccc; cursor: not-allowed; }
.send-btn:not(:disabled):hover { background: var(--primary-hover, #357a8a); }

@keyframes msgFadeIn {
  from { opacity: 0; transform: translateY(8px); }
  to   { opacity: 1; transform: translateY(0); }
}
@keyframes dotBounce {
  0%, 80%, 100% { transform: scale(0); }
  40% { transform: scale(1); }
}

@media (max-width: 768px) {
  .pet-chat-panel {
    position: fixed;
    bottom: 0; left: 0; right: 0;
    width: 100%; max-height: 60vh;
    border-radius: 16px 16px 0 0;
  }
}
</style>
