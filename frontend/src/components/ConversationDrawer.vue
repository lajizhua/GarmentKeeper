<template>
  <div class="drawer-overlay" v-if="modelValue" @click.self="close">
    <div class="drawer" :class="{ open: modelValue }">
      <div class="drawer-header">
        <h3>对话历史</h3>
        <button class="close-btn" @click="close">&times;</button>
      </div>

      <div class="drawer-content">
        <button @click="handleNewConversation" class="new-chat-btn">
          <span>+</span> 新建对话
        </button>

        <div v-if="loading" class="loading-state">
          <div class="loading-spinner"></div>
        </div>

        <div v-else-if="conversations.length === 0" class="empty-state">
          <p>暂无对话记录</p>
        </div>

        <div v-else class="conversations-list">
          <div
            v-for="conv in conversations"
            :key="conv.id"
            :class="['conversation-item', { active: currentId === conv.id }]"
            @click="handleSelect(conv.id)"
          >
            <div class="conv-info">
              <span class="conv-title">{{ conv.title || '新对话' }}</span>
              <span class="conv-time">{{ formatDate(conv.updated_at) }}</span>
            </div>
            <button
              @click.stop="handleDelete(conv.id)"
              class="delete-btn"
              title="删除对话"
            >
              🗑️
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  conversations: {
    type: Array,
    default: () => []
  },
  currentId: {
    type: [Number, String],
    default: null
  },
  loading: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue', 'select', 'delete', 'new'])

const close = () => {
  emit('update:modelValue', false)
}

const handleSelect = (id) => {
  emit('select', id)
  close()
}

const handleDelete = (id) => {
  if (confirm('确定要删除这个对话吗？')) {
    emit('delete', id)
  }
}

const handleNewConversation = () => {
  emit('new')
  close()
}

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
.drawer-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  z-index: 1000;
  display: flex;
  justify-content: flex-end;
}

.drawer {
  width: 300px;
  max-width: 85vw;
  height: 100%;
  background: white;
  box-shadow: -2px 0 10px rgba(0, 0, 0, 0.1);
  display: flex;
  flex-direction: column;
  transform: translateX(100%);
  transition: transform 0.3s ease;
}

.drawer.open {
  transform: translateX(0);
}

.drawer-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  border-bottom: 1px solid var(--border-color);
}

.drawer-header h3 {
  margin: 0;
  font-size: 16px;
}

.close-btn {
  background: none;
  border: none;
  font-size: 24px;
  color: var(--text-light);
  cursor: pointer;
  padding: 0;
  line-height: 1;
}

.drawer-content {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
}

.new-chat-btn {
  width: 100%;
  padding: 12px;
  background: var(--primary-color);
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-bottom: 12px;
  transition: background 0.2s;
}

.new-chat-btn:hover {
  background: var(--primary-dark);
}

.new-chat-btn span {
  font-size: 18px;
}

.conversations-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.conversation-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s;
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

.loading-state,
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
  color: var(--text-light);
}

.loading-spinner {
  width: 24px;
  height: 24px;
  border: 2px solid var(--border-color);
  border-top-color: var(--primary-color);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
