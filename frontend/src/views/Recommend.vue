<template>
  <div class="container recommend-page">
    <!-- 天气卡片 -->
    <div class="weather-section">
      <div class="weather-card card">
        <div v-if="recommendStore.weatherLoading" class="weather-loading">
          <div class="loading-spinner"></div>
          <span>获取天气中...</span>
        </div>

        <div v-else-if="recommendStore.weather" class="weather-content">
          <div class="weather-main">
            <div class="weather-icon">
              <span class="icon-text">{{ getWeatherEmoji(recommendStore.weather.weather) }}</span>
            </div>
            <div class="weather-temp">
              <span class="temp-value">{{ recommendStore.weather.temperature }}°</span>
              <span class="temp-label">体感 {{ recommendStore.weather.feels_like }}°</span>
            </div>
          </div>
          <div class="weather-details">
            <div class="weather-item">
              <span class="label">天气</span>
              <span class="value">{{ recommendStore.weather.weather }}</span>
            </div>
            <div class="weather-item">
              <span class="label">湿度</span>
              <span class="value">{{ recommendStore.weather.humidity }}%</span>
            </div>
            <div class="weather-item">
              <span class="label">风力</span>
              <span class="value">{{ recommendStore.weather.wind_dir }} {{ recommendStore.weather.wind_scale }}级</span>
            </div>
          </div>
          <div v-if="recommendStore.weather.clothing_suggestion" class="weather-tip">
            {{ recommendStore.weather.clothing_suggestion.tips }}
          </div>
        </div>

        <div v-else class="weather-empty">
          <p v-if="recommendStore.locationError" class="error-text">{{ recommendStore.locationError }}</p>
          <p v-else>点击下方按钮获取天气</p>
          <div class="weather-actions">
            <button @click="getLocationWeather" class="btn-primary" :disabled="recommendStore.weatherLoading">
              自动定位
            </button>
            <button @click="showCityInput = true" class="btn-secondary">
              手动输入城市
            </button>
          </div>
        </div>

        <button
          v-if="recommendStore.weather"
          @click="refreshWeather"
          class="refresh-btn"
          :disabled="recommendStore.weatherLoading"
        >
          刷新
        </button>
      </div>

      <!-- 城市输入弹窗 -->
      <div v-if="showCityInput" class="city-input-overlay" @click.self="showCityInput = false">
        <div class="city-input-modal">
          <input
            v-model="cityName"
            type="text"
            placeholder="请输入城市名称"
            @keyup.enter="getCityWeather"
          />
          <div class="city-input-actions">
            <button @click="showCityInput = false" class="btn-secondary">取消</button>
            <button @click="getCityWeather" class="btn-primary" :disabled="!cityName.trim()">确定</button>
          </div>
        </div>
      </div>
    </div>

    <!-- 推荐操作区 -->
    <div class="recommend-actions card">
      <button
        @click="getImageRecommendation"
        class="btn-recommend btn-image-recommend"
        :disabled="!recommendStore.weather || recommendStore.recommendLoading"
      >
        <span v-if="recommendStore.recommendLoading && recommendStore.recommendMode === 'image'" class="loading-spinner small"></span>
        <span v-else>AI 视觉搭配</span>
      </button>
      <button
        @click="getRecommendation(true)"
        class="btn-recommend btn-ai-recommend"
        :disabled="!recommendStore.weather || recommendStore.recommendLoading"
      >
        <span v-if="recommendStore.recommendLoading && recommendStore.recommendMode === 'text'" class="loading-spinner small"></span>
        <span v-else>AI 智能推荐</span>
      </button>
      <button
        @click="getRecommendation(false)"
        class="btn-recommend btn-quick-recommend"
        :disabled="!recommendStore.weather || recommendStore.recommendLoading"
      >
        快速推荐
      </button>
    </div>

    <div class="recommend-mode-tips card" v-if="!recommendStore.recommendation && !recommendStore.recommendLoading">
      <div class="mode-tip">
        <strong>AI 视觉搭配</strong>：发送衣橱图片给AI，根据实际颜色、款式进行专业搭配分析
      </div>
      <div class="mode-tip">
        <strong>AI 智能推荐</strong>：根据服饰标签和属性进行快速智能推荐
      </div>
      <div class="mode-tip">
        <strong>快速推荐</strong>：基于规则匹配，无需AI，即时返回结果
      </div>
    </div>

    <!-- 推荐结果 -->
    <div v-if="recommendStore.recommendation" class="recommendation-section">
      <div class="recommendation-header">
        <h2>今日穿搭推荐</h2>
        <span v-if="recommendStore.recommendation.fallback" class="fallback-tag">快速模式</span>
        <span v-else-if="recommendStore.recommendation.mode === 'image_based'" class="image-mode-tag">视觉搭配</span>
      </div>

      <!-- 图片数量提示 -->
      <div v-if="recommendStore.recommendation.analyzed_count" class="analyzed-info">
        已分析 {{ recommendStore.recommendation.analyzed_count }} 件服饰的图片
      </div>

      <!-- AI 推荐结果 -->
      <template v-if="recommendStore.recommendation.recommendations">
        <p class="weather-summary">{{ recommendStore.recommendation.weather_summary }}</p>

        <div
          v-for="(rec, index) in recommendStore.recommendation.recommendations"
          :key="index"
          class="outfit-card card"
        >
          <div class="outfit-header">
            <h3>{{ rec.style }}</h3>
            <div class="outfit-meta">
              <span v-if="rec.rating" class="rating-tag">{{ '★'.repeat(rec.rating) }}</span>
              <span class="occasion-tag">{{ rec.occasion }}</span>
            </div>
          </div>

          <div class="outfit-items">
            <div
              v-for="item in rec.items"
              :key="item.garment_id"
              class="outfit-item"
              @click="viewGarment(item.garment_id)"
            >
              <img
                v-if="item.image_path || getGarmentImage(item.garment_id)"
                :src="item.image_path || getGarmentImage(item.garment_id)"
                :alt="item.garment_name"
              />
              <div class="item-info">
                <span class="item-name">{{ item.garment_name }}</span>
                <span class="item-role">{{ item.role }}</span>
              </div>
            </div>
          </div>

          <!-- 颜色分析 (图片模式特有) -->
          <div v-if="rec.color_analysis" class="outfit-analysis color-analysis">
            <strong>颜色搭配：</strong>{{ rec.color_analysis }}
          </div>

          <!-- 风格分析 (图片模式特有) -->
          <div v-if="rec.style_analysis" class="outfit-analysis style-analysis">
            <strong>风格分析：</strong>{{ rec.style_analysis }}
          </div>

          <p class="outfit-tips">{{ rec.tips }}</p>
        </div>

        <p v-if="recommendStore.recommendation.general_tips" class="general-tips">
          {{ recommendStore.recommendation.general_tips }}
        </p>

        <!-- 颜色建议 (图片模式特有) -->
        <div v-if="recommendStore.recommendation.color_tips" class="color-tips card">
          <strong>衣橱颜色建议：</strong>
          <p>{{ recommendStore.recommendation.color_tips }}</p>
        </div>
      </template>

      <!-- 快速推荐结果 -->
      <template v-else-if="recommendStore.recommendation.quick_picks">
        <p class="weather-summary">{{ recommendStore.recommendation.weather_summary }}</p>

        <div class="quick-picks">
          <div
            v-for="(items, category) in recommendStore.recommendation.quick_picks"
            :key="category"
            class="pick-category"
          >
            <template v-if="items && items.length > 0">
              <h4>{{ getCategoryLabel(category) }}</h4>
              <div class="pick-items">
                <div
                  v-for="item in items"
                  :key="item.id"
                  class="pick-item"
                  @click="viewGarmentDetail(item)"
                >
                  <img :src="item.image_path" :alt="item.name" />
                  <span class="item-name">{{ item.name || item.category }}</span>
                </div>
              </div>
            </template>
          </div>
        </div>
      </template>
    </div>

    <!-- 空状态 -->
    <div v-else-if="!recommendStore.recommendLoading" class="empty-recommendation card">
      <p>获取天气后，点击上方按钮获取穿搭推荐</p>
    </div>

    <!-- 服饰详情弹窗 -->
    <div v-if="selectedGarment" class="modal-overlay" @click.self="selectedGarment = null">
      <div class="modal detail-modal">
        <div class="modal-header">
          <h3>{{ selectedGarment.name || '服饰详情' }}</h3>
          <button class="modal-close" @click="selectedGarment = null">&times;</button>
        </div>
        <div class="modal-body">
          <div class="detail-image">
            <img :src="selectedGarment.image_path" :alt="selectedGarment.name" />
          </div>
          <div class="detail-info">
            <div v-if="selectedGarment.brand" class="detail-item">
              <span class="label">品牌</span>
              <span>{{ selectedGarment.brand }}</span>
            </div>
            <div v-if="selectedGarment.category" class="detail-item">
              <span class="label">分类</span>
              <span>{{ selectedGarment.category }}</span>
            </div>
            <div v-if="selectedGarment.season" class="detail-item">
              <span class="label">季节</span>
              <span>{{ selectedGarment.season }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRecommendStore } from '@/store/recommend'
import { useGarmentStore } from '@/store/garment'

const recommendStore = useRecommendStore()
const garmentStore = useGarmentStore()

const showCityInput = ref(false)
const cityName = ref('')
const selectedGarment = ref(null)

onMounted(async () => {
  await recommendStore.fetchWeatherStatus()
  // 自动获取天气
  if (recommendStore.weatherEnabled) {
    try {
      await recommendStore.fetchWeatherByLocation()
    } catch {
      // 定位失败时不做处理
    }
  }
  // 获取衣橱数据用于显示图片
  await garmentStore.fetchGarments({ per_page: 100 })
})

const getLocationWeather = async () => {
  try {
    await recommendStore.fetchWeatherByLocation()
  } catch (err) {
    console.error('获取天气失败:', err)
  }
}

const getCityWeather = async () => {
  if (!cityName.value.trim()) return
  try {
    await recommendStore.fetchWeatherByCity(cityName.value.trim())
    showCityInput.value = false
  } catch (err) {
    alert(err.response?.data?.error || '获取天气失败')
  }
}

const refreshWeather = async () => {
  if (recommendStore.location) {
    await getLocationWeather()
  } else if (cityName.value) {
    await getCityWeather()
  }
}

const getRecommendation = async (useAi) => {
  try {
    if (useAi) {
      await recommendStore.getOutfitRecommendation({ useAi: true })
    } else {
      await recommendStore.getQuickRecommendation()
    }
  } catch (err) {
    alert(err.response?.data?.error || '获取推荐失败')
  }
}

const getImageRecommendation = async () => {
  try {
    await recommendStore.getImageOutfitRecommendation()
  } catch (err) {
    alert(err.response?.data?.error || '获取视觉搭配推荐失败')
  }
}

const getWeatherEmoji = (weather) => {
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
    if (weather && weather.includes(key)) return emoji
  }
  return '🌤️'
}

const getCategoryLabel = (category) => {
  const labels = {
    tops: '上装推荐',
    outerwear: '外套推荐',
    bottoms: '下装推荐',
    dresses: '裙装推荐',
    shoes: '鞋子推荐',
    accessories: '配饰推荐'
  }
  return labels[category] || category
}

const getGarmentImage = (garmentId) => {
  const garment = garmentStore.garments.find(g => g.id === garmentId)
  return garment?.image_path
}

const viewGarment = (garmentId) => {
  const garment = garmentStore.garments.find(g => g.id === garmentId)
  if (garment) {
    selectedGarment.value = garment
  }
}

const viewGarmentDetail = (item) => {
  selectedGarment.value = item
}
</script>

<style scoped>
.recommend-page {
  padding-bottom: 40px;
}

.weather-section {
  margin-bottom: 20px;
}

.weather-card {
  position: relative;
  min-height: 120px;
}

.weather-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 30px;
  gap: 12px;
  color: var(--text-light);
}

.loading-spinner {
  width: 32px;
  height: 32px;
  border: 3px solid var(--border-color);
  border-top-color: var(--primary-color);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

.loading-spinner.small {
  width: 16px;
  height: 16px;
  border-width: 2px;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.weather-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.weather-main {
  display: flex;
  align-items: center;
  gap: 20px;
}

.weather-icon {
  font-size: 48px;
  line-height: 1;
}

.weather-temp {
  display: flex;
  flex-direction: column;
}

.temp-value {
  font-size: 42px;
  font-weight: 600;
  line-height: 1;
}

.temp-label {
  font-size: 14px;
  color: var(--text-light);
}

.weather-details {
  display: flex;
  gap: 24px;
  flex-wrap: wrap;
}

.weather-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.weather-item .label {
  font-size: 12px;
  color: var(--text-light);
}

.weather-item .value {
  font-size: 14px;
  font-weight: 500;
}

.weather-tip {
  padding: 12px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 8px;
  color: white;
  font-size: 14px;
}

.weather-empty {
  text-align: center;
  padding: 20px;
}

.error-text {
  color: var(--danger-color);
  margin-bottom: 12px;
}

.weather-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
  margin-top: 16px;
  flex-wrap: wrap;
}

.refresh-btn {
  position: absolute;
  top: 16px;
  right: 16px;
  background: var(--bg-color);
  padding: 6px 12px;
  font-size: 12px;
}

.city-input-overlay {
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
}

.city-input-modal {
  background: white;
  padding: 20px;
  border-radius: 12px;
  width: 90%;
  max-width: 300px;
}

.city-input-modal input {
  margin-bottom: 16px;
}

.city-input-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
}

.recommend-actions {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.btn-recommend {
  flex: 1;
  padding: 16px;
  font-size: 16px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.btn-ai-recommend {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.btn-ai-recommend:hover:not(:disabled) {
  opacity: 0.9;
}

.btn-ai-recommend:disabled {
  opacity: 0.5;
}

.btn-quick-recommend {
  background: var(--bg-color);
  color: var(--text-color);
}

.btn-image-recommend {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: white;
}

.btn-image-recommend:hover:not(:disabled) {
  opacity: 0.9;
}

.btn-image-recommend:disabled {
  opacity: 0.5;
}

.recommend-mode-tips {
  font-size: 13px;
  color: var(--text-light);
  margin-bottom: 20px;
}

.mode-tip {
  margin-bottom: 8px;
}

.mode-tip:last-child {
  margin-bottom: 0;
}

.mode-tip strong {
  color: var(--text-color);
}

.recommendation-section {
  margin-top: 20px;
}

.recommendation-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.recommendation-header h2 {
  margin: 0;
}

.fallback-tag {
  font-size: 12px;
  padding: 4px 8px;
  background: var(--warning-color);
  color: white;
  border-radius: 4px;
}

.image-mode-tag {
  font-size: 12px;
  padding: 4px 8px;
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: white;
  border-radius: 4px;
}

.analyzed-info {
  font-size: 13px;
  color: var(--text-light);
  margin-bottom: 16px;
  padding: 8px 12px;
  background: var(--bg-color);
  border-radius: 6px;
  display: inline-block;
}

.weather-summary {
  color: var(--text-light);
  margin-bottom: 20px;
}

.outfit-card {
  margin-bottom: 16px;
}

.outfit-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.outfit-header h3 {
  margin: 0;
  font-size: 16px;
}

.outfit-meta {
  display: flex;
  gap: 8px;
  align-items: center;
}

.rating-tag {
  font-size: 12px;
  color: #f5a623;
}

.occasion-tag {
  font-size: 12px;
  padding: 4px 8px;
  background: var(--primary-color);
  color: white;
  border-radius: 4px;
}

.outfit-items {
  display: flex;
  gap: 12px;
  overflow-x: auto;
  padding-bottom: 8px;
  -webkit-overflow-scrolling: touch;
}

.outfit-item {
  flex-shrink: 0;
  width: 100px;
  cursor: pointer;
  transition: transform 0.2s;
}

.outfit-item:hover {
  transform: scale(1.05);
}

.outfit-item img {
  width: 100px;
  height: 100px;
  object-fit: cover;
  border-radius: 8px;
  background: var(--bg-color);
}

.item-info {
  margin-top: 6px;
  text-align: center;
}

.item-name {
  display: block;
  font-size: 12px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.item-role {
  display: block;
  font-size: 11px;
  color: var(--text-light);
}

.outfit-tips {
  margin-top: 12px;
  font-size: 14px;
  color: var(--text-light);
  padding: 12px;
  background: var(--bg-color);
  border-radius: 6px;
}

.outfit-analysis {
  margin-top: 12px;
  font-size: 13px;
  padding: 10px 12px;
  border-radius: 6px;
  line-height: 1.5;
}

.color-analysis {
  background: linear-gradient(135deg, rgba(240, 147, 251, 0.1) 0%, rgba(245, 87, 108, 0.1) 100%);
  border-left: 3px solid #f093fb;
}

.style-analysis {
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
  border-left: 3px solid #667eea;
}

.color-tips {
  margin-top: 20px;
  font-size: 14px;
  background: linear-gradient(135deg, rgba(240, 147, 251, 0.15) 0%, rgba(245, 87, 108, 0.15) 100%);
  border-left: 4px solid #f093fb;
}

.color-tips p {
  margin: 8px 0 0 0;
}

.general-tips {
  margin-top: 20px;
  padding: 16px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 8px;
  color: white;
  text-align: center;
}

.quick-picks {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.pick-category h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: var(--text-light);
}

.pick-items {
  display: flex;
  gap: 12px;
  overflow-x: auto;
  padding-bottom: 8px;
  -webkit-overflow-scrolling: touch;
}

.pick-item {
  flex-shrink: 0;
  width: 100px;
  cursor: pointer;
  transition: transform 0.2s;
}

.pick-item:hover {
  transform: scale(1.05);
}

.pick-item img {
  width: 100px;
  height: 100px;
  object-fit: cover;
  border-radius: 8px;
  background: var(--bg-color);
}

.pick-item .item-name {
  display: block;
  margin-top: 6px;
  font-size: 12px;
  text-align: center;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.empty-recommendation {
  text-align: center;
  padding: 40px 20px;
  color: var(--text-light);
}

.detail-modal .modal-body {
  max-height: 70vh;
  overflow-y: auto;
}

.detail-image {
  margin-bottom: 16px;
  border-radius: 8px;
  overflow: hidden;
  max-height: 300px;
}

.detail-image img {
  width: 100%;
  height: auto;
  object-fit: contain;
}

.detail-info {
  display: grid;
  gap: 12px;
}

.detail-item {
  display: flex;
  gap: 12px;
}

.detail-item .label {
  color: var(--text-light);
  min-width: 50px;
}

@media (max-width: 768px) {
  .weather-main {
    gap: 16px;
  }

  .weather-icon {
    font-size: 36px;
  }

  .temp-value {
    font-size: 32px;
  }

  .weather-details {
    gap: 16px;
  }

  .recommend-actions {
    flex-direction: column;
  }

  .btn-recommend {
    padding: 14px;
  }
}
</style>
