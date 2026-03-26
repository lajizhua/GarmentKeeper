<template>
  <div class="quick-actions-wrapper">
    <!-- 功能栏 -->
    <div class="quick-actions">
      <!-- 天气信息 -->
      <div class="weather-badge" @click="$emit('weather-click')">
        <span class="weather-icon">{{ getWeatherEmoji(weather?.weather) }}</span>
        <div class="weather-info" v-if="weather">
          <span class="temp">{{ weather.temperature }}°</span>
          <span class="desc">{{ weather.weather }}</span>
        </div>
        <div class="weather-info" v-else>
          <span class="desc">{{ weatherLoading ? '获取中...' : '点击获取天气' }}</span>
        </div>
      </div>

      <!-- 快捷功能按钮 -->
      <button
        class="action-btn"
        @click="$emit('quick-recommend')"
        :disabled="loading"
        title="基于规则快速推荐"
      >
        <span class="btn-icon">⚡</span>
        <span class="btn-text">快速推荐</span>
      </button>

      <button
        class="action-btn image-btn"
        @click="$emit('image-recommend')"
        :disabled="loading"
        title="AI分析衣橱图片搭配"
      >
        <span class="btn-icon">📷</span>
        <span class="btn-text">视觉搭配</span>
      </button>

      <button
        class="action-btn"
        @click="$emit('preferences-click')"
        title="设置穿搭偏好"
      >
        <span class="btn-icon">⚙️</span>
        <span class="btn-text">偏好</span>
      </button>

      <button
        class="action-btn"
        @click="$emit('history-click')"
        title="查看历史对话"
      >
        <span class="btn-icon">📋</span>
        <span class="btn-text">历史</span>
      </button>
    </div>

    <!-- 场景快选 -->
    <div class="scene-bar">
      <button
        v-for="scene in scenes"
        :key="scene.key"
        class="scene-chip"
        @click="$emit('scene-select', scene)"
      >
        <span class="scene-icon">{{ scene.icon }}</span>
        <span class="scene-label">{{ scene.label }}</span>
      </button>
    </div>
  </div>
</template>

<script setup>
defineProps({
  weather: {
    type: Object,
    default: null
  },
  weatherLoading: {
    type: Boolean,
    default: false
  },
  loading: {
    type: Boolean,
    default: false
  }
})

defineEmits([
  'weather-click',
  'quick-recommend',
  'image-recommend',
  'preferences-click',
  'history-click',
  'scene-select'
])

const scenes = [
  { key: 'commute', icon: '💼', label: '通勤', prompt: '推荐一套适合今天上班通勤的穿搭，要求得体又舒适' },
  { key: 'date', icon: '🥂', label: '约会', prompt: '今天有约会，推荐一套有品味又不刻意的穿搭' },
  { key: 'casual', icon: '☕', label: '休闲', prompt: '今天在家或出门闲逛，推荐轻松休闲的穿搭' },
  { key: 'sport', icon: '🏃', label: '运动', prompt: '今天要运动健身，推荐一套运动穿搭' },
  { key: 'formal', icon: '👔', label: '正式', prompt: '有正式场合（会议/宴会/面试），推荐一套正装穿搭' },
  { key: 'travel', icon: '🧳', label: '出行', prompt: '今天要出行旅游，推荐舒适又好看的穿搭' }
]

const getWeatherEmoji = (weather) => {
  if (!weather) return '🌤️'
  const emojiMap = {
    '晴': '☀️',
    '多云': '⛅',
    '阴': '☁️',
    '小雨': '🌧️',
    '中雨': '🌧️',
    '大雨': '⛈️',
    '暴雨': '⛈️',
    '雷阵雨': '⛈️',
    '小雪': '🌨️',
    '中雪': '🌨️',
    '大雪': '❄️',
    '雾': '🌫️',
    '霾': '🌫️'
  }
  for (const [key, emoji] of Object.entries(emojiMap)) {
    if (weather.includes(key)) return emoji
  }
  return '🌤️'
}
</script>

<style scoped>
.quick-actions-wrapper {
  background: white;
  border-bottom: 1px solid var(--border-color);
}

.quick-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px 8px;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}

.quick-actions::-webkit-scrollbar {
  display: none;
}

/* 场景快选栏 */
.scene-bar {
  display: flex;
  gap: 8px;
  padding: 0 16px 12px;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}

.scene-bar::-webkit-scrollbar {
  display: none;
}

.scene-chip {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 6px 14px;
  background: var(--bg-color);
  border: 1px solid transparent;
  border-radius: 16px;
  font-size: 13px;
  color: var(--text-color);
  cursor: pointer;
  flex-shrink: 0;
  transition: all 0.2s;
}

.scene-chip:hover {
  border-color: var(--primary-color);
  color: var(--primary-color);
  background: white;
}

.scene-chip:active {
  transform: scale(0.96);
}

.scene-icon {
  font-size: 14px;
}

.scene-label {
  white-space: nowrap;
}

/* 天气徽章 */
.weather-badge {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 20px;
  color: white;
  cursor: pointer;
  flex-shrink: 0;
  transition: transform 0.2s, box-shadow 0.2s;
}

.weather-badge:hover {
  transform: scale(1.02);
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.4);
}

.weather-icon {
  font-size: 20px;
}

.weather-info {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}

.weather-info .temp {
  font-size: 16px;
  font-weight: 600;
}

.weather-info .desc {
  font-size: 11px;
  opacity: 0.9;
}

/* 功能按钮 */
.action-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 8px 12px;
  background: var(--bg-color);
  border: 1px solid var(--border-color);
  border-radius: 20px;
  font-size: 13px;
  color: var(--text-color);
  cursor: pointer;
  flex-shrink: 0;
  transition: all 0.2s;
}

.action-btn:hover:not(:disabled) {
  border-color: var(--primary-color);
  color: var(--primary-color);
  background: white;
}

.action-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.action-btn.image-btn {
  background: linear-gradient(135deg, rgba(240, 147, 251, 0.1) 0%, rgba(245, 87, 108, 0.1) 100%);
  border-color: rgba(240, 147, 251, 0.3);
}

.action-btn.image-btn:hover:not(:disabled) {
  border-color: #f093fb;
  color: #f5576c;
}

.btn-icon {
  font-size: 14px;
}

.btn-text {
  white-space: nowrap;
}

@media (max-width: 480px) {
  .quick-actions {
    padding: 10px 12px 6px;
    gap: 6px;
  }

  .scene-bar {
    padding: 0 12px 10px;
    gap: 6px;
  }

  .weather-badge {
    padding: 6px 10px;
  }

  .weather-icon {
    font-size: 18px;
  }

  .weather-info .temp {
    font-size: 14px;
  }

  .action-btn {
    padding: 6px 10px;
    font-size: 12px;
  }

  .btn-text {
    display: none;
  }

  .btn-icon {
    font-size: 16px;
  }

  .scene-chip {
    padding: 5px 10px;
    font-size: 12px;
  }
}
</style>
