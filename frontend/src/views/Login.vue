<template>
  <div class="login-page">
    <div class="login-card card">
      <h1>衣橱管理系统</h1>
      <p class="subtitle">登录以管理您的衣橱</p>

      <div v-if="error" class="message error">{{ error }}</div>

      <form @submit.prevent="handleLogin">
        <div class="form-group">
          <label for="username">用户名</label>
          <input
            id="username"
            v-model="username"
            type="text"
            placeholder="请输入用户名"
            required
            autocomplete="username"
          />
        </div>

        <div class="form-group">
          <label for="password">密码</label>
          <input
            id="password"
            v-model="password"
            type="password"
            placeholder="请输入密码"
            required
            autocomplete="current-password"
          />
        </div>

        <button type="submit" class="btn-primary btn-login" :disabled="loading">
          {{ loading ? '登录中...' : '登录' }}
        </button>
      </form>

      <p class="hint">忘记密码？请联系管理员重置</p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/store/user'

const router = useRouter()
const userStore = useUserStore()

const username = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')

const handleLogin = async () => {
  error.value = ''
  loading.value = true

  try {
    await userStore.login(username.value, password.value)
    router.push('/')
  } catch (err) {
    error.value = err.response?.data?.error || '登录失败，请重试'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.login-card {
  width: 100%;
  max-width: 400px;
  text-align: center;
}

.login-card h1 {
  margin-bottom: 8px;
  color: var(--primary-color);
}

.subtitle {
  color: var(--text-light);
  margin-bottom: 24px;
}

.btn-login {
  width: 100%;
  padding: 12px;
  font-size: 16px;
  margin-top: 8px;
}

.btn-login:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.hint {
  margin-top: 16px;
  font-size: 13px;
  color: var(--text-light);
}
</style>
