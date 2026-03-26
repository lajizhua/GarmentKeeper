<template>
  <div class="container profile-page">
    <div class="card">
      <h2>个人中心</h2>

      <div v-if="message" :class="['message', messageType]">{{ message }}</div>

      <div class="profile-section">
        <h3>基本信息</h3>
        <form @submit.prevent="updateProfile">
          <div class="form-group">
            <label>用户名</label>
            <input :value="userStore.user?.username" type="text" disabled />
          </div>
          <div class="form-group">
            <label>昵称</label>
            <input v-model="nickname" type="text" placeholder="请输入昵称" />
          </div>
          <button type="submit" class="btn-primary" :disabled="saving">
            {{ saving ? '保存中...' : '保存' }}
          </button>
        </form>
      </div>

      <div class="profile-section">
        <h3>修改密码</h3>
        <form @submit.prevent="changePassword">
          <div class="form-group">
            <label>当前密码</label>
            <input
              v-model="oldPassword"
              type="password"
              placeholder="请输入当前密码"
              required
            />
          </div>
          <div class="form-group">
            <label>新密码</label>
            <input
              v-model="newPassword"
              type="password"
              placeholder="请输入新密码（至少6位）"
              required
              minlength="6"
            />
          </div>
          <div class="form-group">
            <label>确认新密码</label>
            <input
              v-model="confirmPassword"
              type="password"
              placeholder="请再次输入新密码"
              required
            />
          </div>
          <button type="submit" class="btn-primary" :disabled="changingPassword">
            {{ changingPassword ? '修改中...' : '修改密码' }}
          </button>
        </form>
      </div>

      <div class="profile-section stats">
        <h3>衣橱统计</h3>
        <div v-if="stats" class="stats-grid">
          <div class="stat-card">
            <div class="stat-value">{{ stats.total }}</div>
            <div class="stat-label">服饰总数</div>
          </div>
          <div class="stat-card">
            <div class="stat-value">{{ Object.keys(stats.by_category).length }}</div>
            <div class="stat-label">分类数</div>
          </div>
        </div>

        <div v-if="stats" class="stats-detail">
          <div v-if="Object.keys(stats.by_category).length" class="stat-section">
            <h4>按分类</h4>
            <div class="stat-bars">
              <div v-for="(count, cat) in stats.by_category" :key="cat" class="stat-bar">
                <span class="stat-name">{{ cat }}</span>
                <div class="bar-container">
                  <div
                    class="bar"
                    :style="{ width: (count / stats.total * 100) + '%' }"
                  ></div>
                </div>
                <span class="stat-count">{{ count }}</span>
              </div>
            </div>
          </div>

          <div v-if="Object.keys(stats.by_season).length" class="stat-section">
            <h4>按季节</h4>
            <div class="stat-bars">
              <div v-for="(count, season) in stats.by_season" :key="season" class="stat-bar">
                <span class="stat-name">{{ season }}</span>
                <div class="bar-container">
                  <div
                    class="bar"
                    :style="{ width: (count / stats.total * 100) + '%' }"
                  ></div>
                </div>
                <span class="stat-count">{{ count }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useUserStore } from '@/store/user'
import { useGarmentStore } from '@/store/garment'

const userStore = useUserStore()
const garmentStore = useGarmentStore()

const nickname = ref(userStore.user?.nickname || '')
const oldPassword = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const saving = ref(false)
const changingPassword = ref(false)
const message = ref('')
const messageType = ref('success')
const stats = ref(null)

onMounted(async () => {
  stats.value = await garmentStore.fetchStats()
})

const showMessage = (msg, type = 'success') => {
  message.value = msg
  messageType.value = type
  setTimeout(() => { message.value = '' }, 3000)
}

const updateProfile = async () => {
  saving.value = true
  try {
    await userStore.updateProfile({ nickname: nickname.value })
    showMessage('个人信息更新成功')
  } catch (err) {
    showMessage(err.response?.data?.error || '更新失败', 'error')
  } finally {
    saving.value = false
  }
}

const changePassword = async () => {
  if (newPassword.value !== confirmPassword.value) {
    showMessage('两次输入的新密码不一致', 'error')
    return
  }

  changingPassword.value = true
  try {
    await userStore.changePassword(oldPassword.value, newPassword.value)
    showMessage('密码修改成功')
    oldPassword.value = ''
    newPassword.value = ''
    confirmPassword.value = ''
  } catch (err) {
    showMessage(err.response?.data?.error || '密码修改失败', 'error')
  } finally {
    changingPassword.value = false
  }
}
</script>

<style scoped>
.profile-page .card {
  max-width: 600px;
  margin: 0 auto;
}

.profile-page h2 {
  margin-bottom: 24px;
  text-align: center;
}

.profile-section {
  padding: 20px 0;
  border-bottom: 1px solid var(--border-color);
}

.profile-section:last-child {
  border-bottom: none;
}

.profile-section h3 {
  margin-bottom: 16px;
  font-size: 16px;
  color: var(--text-light);
}

.profile-section button {
  margin-top: 8px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
  margin-bottom: 24px;
}

.stat-card {
  background: var(--bg-color);
  padding: 20px;
  border-radius: 8px;
  text-align: center;
}

.stat-value {
  font-size: 32px;
  font-weight: 600;
  color: var(--primary-color);
}

.stat-label {
  font-size: 14px;
  color: var(--text-light);
  margin-top: 4px;
}

.stats-detail {
  display: grid;
  gap: 20px;
}

.stat-section h4 {
  margin-bottom: 12px;
  font-size: 14px;
  color: var(--text-light);
}

.stat-bars {
  display: grid;
  gap: 8px;
}

.stat-bar {
  display: flex;
  align-items: center;
  gap: 12px;
}

.stat-name {
  width: 60px;
  font-size: 13px;
  flex-shrink: 0;
}

.bar-container {
  flex: 1;
  height: 8px;
  background: var(--bg-color);
  border-radius: 4px;
  overflow: hidden;
}

.bar {
  height: 100%;
  background: var(--primary-color);
  border-radius: 4px;
  min-width: 4px;
}

.stat-count {
  width: 30px;
  text-align: right;
  font-size: 13px;
  color: var(--text-light);
}
</style>
