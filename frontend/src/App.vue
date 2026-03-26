<template>
  <div id="app">
    <!-- 顶部导航栏 -->
    <nav v-if="userStore.isLoggedIn" class="navbar">
      <div class="nav-brand">
        <router-link to="/">衣橱管理</router-link>
      </div>
      <div class="nav-links desktop-nav">
        <router-link to="/">我的衣橱</router-link>
        <router-link to="/recommend">穿搭推荐</router-link>
        <router-link to="/agent">AI助手</router-link>
        <router-link v-if="userStore.isAdmin" to="/admin">用户管理</router-link>
        <router-link to="/profile">个人中心</router-link>
        <button @click="logout" class="btn-logout">退出</button>
      </div>
      <!-- 移动端菜单按钮 -->
      <button class="mobile-menu-btn" @click="showMobileMenu = !showMobileMenu">
        <span></span>
        <span></span>
        <span></span>
      </button>
    </nav>

    <!-- 移动端侧边菜单 -->
    <div v-if="showMobileMenu" class="mobile-menu-overlay" @click="showMobileMenu = false"></div>
    <div :class="['mobile-menu', { open: showMobileMenu }]">
      <div class="mobile-menu-header">
        <span>菜单</span>
        <button @click="showMobileMenu = false">&times;</button>
      </div>
      <div class="mobile-menu-links">
        <router-link to="/" @click="showMobileMenu = false">
          <span class="menu-icon">🏠</span>
          我的衣橱
        </router-link>
        <router-link to="/recommend" @click="showMobileMenu = false">
          <span class="menu-icon">👔</span>
          穿搭推荐
        </router-link>
        <router-link to="/agent" @click="showMobileMenu = false">
          <span class="menu-icon">🤖</span>
          AI助手
        </router-link>
        <router-link v-if="userStore.isAdmin" to="/admin" @click="showMobileMenu = false">
          <span class="menu-icon">👥</span>
          用户管理
        </router-link>
        <router-link to="/profile" @click="showMobileMenu = false">
          <span class="menu-icon">👤</span>
          个人中心
        </router-link>
        <button @click="logout" class="mobile-logout">
          <span class="menu-icon">🚪</span>
          退出登录
        </button>
      </div>
    </div>

    <main>
      <router-view />
    </main>

    <!-- 移动端底部导航 -->
    <nav v-if="userStore.isLoggedIn" class="bottom-nav">
      <router-link to="/" class="bottom-nav-item">
        <span class="nav-icon">🏠</span>
        <span class="nav-label">衣橱</span>
      </router-link>
      <router-link to="/recommend" class="bottom-nav-item">
        <span class="nav-icon">👔</span>
        <span class="nav-label">推荐</span>
      </router-link>
      <router-link to="/agent" class="bottom-nav-item">
        <span class="nav-icon">🤖</span>
        <span class="nav-label">AI助手</span>
      </router-link>
      <router-link to="/profile" class="bottom-nav-item">
        <span class="nav-icon">👤</span>
        <span class="nav-label">我的</span>
      </router-link>
    </nav>

    <!-- 全局悬浮宠物 -->
    <FloatingPet v-if="userStore.isLoggedIn" />
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/store/user'
import { usePetStore } from '@/store/pet'
import FloatingPet from '@/components/pet/FloatingPet.vue'

const router = useRouter()
const userStore = useUserStore()
const petStore = usePetStore()
const showMobileMenu = ref(false)

// Initialize pet when user is logged in
watch(() => userStore.isLoggedIn, (loggedIn) => {
  if (loggedIn) {
    petStore.initPet()
  } else {
    petStore.stopHeartbeat()
  }
}, { immediate: true })

const logout = () => {
  showMobileMenu.value = false
  petStore.stopHeartbeat()
  userStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.navbar {
  background: white;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  padding: 0 20px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 60px;
  position: sticky;
  top: 0;
  z-index: 100;
}

.nav-brand a {
  font-size: 20px;
  font-weight: 600;
  color: var(--primary-color);
}

.nav-links {
  display: flex;
  align-items: center;
  gap: 24px;
}

.nav-links a {
  color: var(--text-color);
  font-weight: 500;
}

.nav-links a:hover,
.nav-links a.router-link-active {
  color: var(--primary-color);
}

.btn-logout {
  background: none;
  color: var(--text-light);
  padding: 6px 12px;
}

.btn-logout:hover {
  color: var(--danger-color);
}

/* 移动端菜单按钮 */
.mobile-menu-btn {
  display: none;
  flex-direction: column;
  justify-content: space-between;
  width: 24px;
  height: 18px;
  background: none;
  padding: 0;
}

.mobile-menu-btn span {
  display: block;
  width: 100%;
  height: 2px;
  background: var(--text-color);
  border-radius: 2px;
}

/* 移动端侧边菜单 */
.mobile-menu-overlay {
  display: none;
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  z-index: 200;
}

.mobile-menu {
  display: none;
  position: fixed;
  top: 0;
  right: -280px;
  width: 280px;
  height: 100%;
  background: white;
  z-index: 201;
  transition: right 0.3s ease;
  box-shadow: -2px 0 10px rgba(0, 0, 0, 0.1);
}

.mobile-menu.open {
  right: 0;
}

.mobile-menu-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border-color);
  font-weight: 600;
}

.mobile-menu-header button {
  background: none;
  font-size: 24px;
  padding: 0;
  color: var(--text-light);
}

.mobile-menu-links {
  display: flex;
  flex-direction: column;
  padding: 12px 0;
}

.mobile-menu-links a,
.mobile-logout {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 20px;
  color: var(--text-color);
  font-size: 16px;
  text-decoration: none;
  transition: background 0.2s;
}

.mobile-menu-links a:hover,
.mobile-logout:hover {
  background: var(--bg-color);
}

.mobile-menu-links a.router-link-active {
  color: var(--primary-color);
  background: rgba(74, 144, 164, 0.1);
}

.mobile-logout {
  background: none;
  width: 100%;
  text-align: left;
  border: none;
  color: var(--danger-color);
  margin-top: 12px;
  border-top: 1px solid var(--border-color);
  padding-top: 26px;
}

.menu-icon {
  font-size: 20px;
}

/* 底部导航 */
.bottom-nav {
  display: none;
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  background: white;
  box-shadow: 0 -2px 8px rgba(0, 0, 0, 0.1);
  z-index: 100;
  padding-bottom: env(safe-area-inset-bottom);
}

.bottom-nav-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 8px 0;
  color: var(--text-light);
  text-decoration: none;
  font-size: 12px;
}

.bottom-nav-item.router-link-active {
  color: var(--primary-color);
}

.nav-icon {
  font-size: 20px;
  margin-bottom: 2px;
}

.nav-label {
  font-size: 11px;
}

/* 主内容区域 */
main {
  min-height: calc(100vh - 60px);
}

@media (max-width: 768px) {
  .navbar {
    padding: 0 16px;
  }

  .desktop-nav {
    display: none;
  }

  .mobile-menu-btn {
    display: flex;
  }

  .mobile-menu-overlay {
    display: block;
  }

  .mobile-menu {
    display: block;
  }

  .bottom-nav {
    display: flex;
  }

  main {
    min-height: calc(100vh - 60px - 60px);
    padding-bottom: 70px;
  }
}
</style>
