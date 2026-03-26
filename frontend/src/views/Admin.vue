<template>
  <div class="container admin-page">
    <div class="page-header">
      <h1>用户管理</h1>
      <button @click="showCreateModal = true" class="btn-primary">创建用户</button>
    </div>

    <div class="card">
      <div class="search-bar">
        <input
          v-model="keyword"
          type="text"
          placeholder="搜索用户名或昵称..."
          @input="debouncedSearch"
        />
      </div>

      <div v-if="loading" class="loading"></div>

      <table v-else class="user-table">
        <thead>
          <tr>
            <th>用户名</th>
            <th>昵称</th>
            <th>服饰数</th>
            <th>状态</th>
            <th>创建时间</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="user in users" :key="user.id">
            <td>
              {{ user.username }}
              <span v-if="user.is_admin" class="badge admin">管理员</span>
            </td>
            <td>{{ user.nickname || '-' }}</td>
            <td>{{ user.garment_count || 0 }}</td>
            <td>
              <span :class="['badge', user.is_active ? 'active' : 'inactive']">
                {{ user.is_active ? '正常' : '禁用' }}
              </span>
            </td>
            <td>{{ formatDate(user.created_at) }}</td>
            <td class="actions">
              <button @click="editUser(user)" class="btn-small">编辑</button>
              <button @click="resetPassword(user)" class="btn-small">重置密码</button>
              <button
                v-if="user.id !== currentUserId"
                @click="toggleStatus(user)"
                class="btn-small"
              >
                {{ user.is_active ? '禁用' : '启用' }}
              </button>
              <button
                v-if="user.id !== currentUserId"
                @click="deleteUser(user)"
                class="btn-small danger"
              >
                删除
              </button>
            </td>
          </tr>
        </tbody>
      </table>

      <div v-if="totalPages > 1" class="pagination">
        <button :disabled="currentPage <= 1" @click="goToPage(currentPage - 1)">上一页</button>
        <span>{{ currentPage }} / {{ totalPages }}</span>
        <button :disabled="currentPage >= totalPages" @click="goToPage(currentPage + 1)">下一页</button>
      </div>
    </div>

    <!-- Create User Modal -->
    <div v-if="showCreateModal" class="modal-overlay" @click.self="closeCreateModal">
      <div class="modal">
        <div class="modal-header">
          <h3>创建用户</h3>
          <button class="modal-close" @click="closeCreateModal">&times;</button>
        </div>
        <div class="modal-body">
          <div v-if="modalError" class="message error">{{ modalError }}</div>
          <form @submit.prevent="createUser">
            <div class="form-group">
              <label>用户名 *</label>
              <input v-model="createForm.username" type="text" required />
            </div>
            <div class="form-group">
              <label>密码 *</label>
              <input v-model="createForm.password" type="password" minlength="6" required />
            </div>
            <div class="form-group">
              <label>昵称</label>
              <input v-model="createForm.nickname" type="text" />
            </div>
            <div class="form-group checkbox">
              <label>
                <input v-model="createForm.is_admin" type="checkbox" />
                设为管理员
              </label>
            </div>
          </form>
        </div>
        <div class="modal-footer">
          <button class="btn-secondary" @click="closeCreateModal">取消</button>
          <button class="btn-primary" @click="createUser" :disabled="modalLoading">
            {{ modalLoading ? '创建中...' : '创建' }}
          </button>
        </div>
      </div>
    </div>

    <!-- Edit User Modal -->
    <div v-if="showEditModal" class="modal-overlay" @click.self="closeEditModal">
      <div class="modal">
        <div class="modal-header">
          <h3>编辑用户</h3>
          <button class="modal-close" @click="closeEditModal">&times;</button>
        </div>
        <div class="modal-body">
          <div v-if="modalError" class="message error">{{ modalError }}</div>
          <form @submit.prevent="updateUser">
            <div class="form-group">
              <label>用户名</label>
              <input :value="editForm.username" type="text" disabled />
            </div>
            <div class="form-group">
              <label>昵称</label>
              <input v-model="editForm.nickname" type="text" />
            </div>
            <div class="form-group checkbox">
              <label>
                <input v-model="editForm.is_admin" type="checkbox" />
                设为管理员
              </label>
            </div>
          </form>
        </div>
        <div class="modal-footer">
          <button class="btn-secondary" @click="closeEditModal">取消</button>
          <button class="btn-primary" @click="updateUser" :disabled="modalLoading">
            {{ modalLoading ? '保存中...' : '保存' }}
          </button>
        </div>
      </div>
    </div>

    <!-- Reset Password Modal -->
    <div v-if="showResetModal" class="modal-overlay" @click.self="closeResetModal">
      <div class="modal">
        <div class="modal-header">
          <h3>重置密码</h3>
          <button class="modal-close" @click="closeResetModal">&times;</button>
        </div>
        <div class="modal-body">
          <div v-if="modalError" class="message error">{{ modalError }}</div>
          <p>为用户 <strong>{{ resetForm.username }}</strong> 设置新密码：</p>
          <div class="form-group">
            <label>新密码</label>
            <input v-model="resetForm.password" type="password" minlength="6" required />
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn-secondary" @click="closeResetModal">取消</button>
          <button class="btn-primary" @click="confirmResetPassword" :disabled="modalLoading">
            {{ modalLoading ? '重置中...' : '确认重置' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import api from '@/api'
import { useUserStore } from '@/store/user'

const userStore = useUserStore()
const currentUserId = computed(() => userStore.user?.id)

const users = ref([])
const loading = ref(false)
const keyword = ref('')
const currentPage = ref(1)
const totalPages = ref(1)

const showCreateModal = ref(false)
const showEditModal = ref(false)
const showResetModal = ref(false)
const modalLoading = ref(false)
const modalError = ref('')

const createForm = reactive({
  username: '',
  password: '',
  nickname: '',
  is_admin: false
})

const editForm = reactive({
  id: null,
  username: '',
  nickname: '',
  is_admin: false
})

const resetForm = reactive({
  id: null,
  username: '',
  password: ''
})

let debounceTimer = null

onMounted(() => {
  fetchUsers()
})

const fetchUsers = async (page = 1) => {
  loading.value = true
  try {
    const response = await api.get('/admin/users', {
      params: { page, keyword: keyword.value || undefined }
    })
    users.value = response.data.users
    currentPage.value = response.data.current_page
    totalPages.value = response.data.pages
  } finally {
    loading.value = false
  }
}

const debouncedSearch = () => {
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(() => fetchUsers(), 300)
}

const goToPage = (page) => {
  fetchUsers(page)
}

const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleDateString('zh-CN')
}

const closeCreateModal = () => {
  showCreateModal.value = false
  modalError.value = ''
  Object.assign(createForm, { username: '', password: '', nickname: '', is_admin: false })
}

const createUser = async () => {
  modalLoading.value = true
  modalError.value = ''
  try {
    await api.post('/admin/users', createForm)
    closeCreateModal()
    fetchUsers()
  } catch (err) {
    modalError.value = err.response?.data?.error || '创建失败'
  } finally {
    modalLoading.value = false
  }
}

const editUser = (user) => {
  Object.assign(editForm, {
    id: user.id,
    username: user.username,
    nickname: user.nickname || '',
    is_admin: user.is_admin
  })
  showEditModal.value = true
}

const closeEditModal = () => {
  showEditModal.value = false
  modalError.value = ''
}

const updateUser = async () => {
  modalLoading.value = true
  modalError.value = ''
  try {
    await api.put(`/admin/users/${editForm.id}`, {
      nickname: editForm.nickname,
      is_admin: editForm.is_admin
    })
    closeEditModal()
    fetchUsers(currentPage.value)
  } catch (err) {
    modalError.value = err.response?.data?.error || '更新失败'
  } finally {
    modalLoading.value = false
  }
}

const resetPassword = (user) => {
  Object.assign(resetForm, { id: user.id, username: user.username, password: '' })
  showResetModal.value = true
}

const closeResetModal = () => {
  showResetModal.value = false
  modalError.value = ''
}

const confirmResetPassword = async () => {
  if (!resetForm.password || resetForm.password.length < 6) {
    modalError.value = '密码长度不能少于6位'
    return
  }

  modalLoading.value = true
  modalError.value = ''
  try {
    await api.put(`/admin/users/${resetForm.id}/password`, { password: resetForm.password })
    closeResetModal()
    alert('密码重置成功')
  } catch (err) {
    modalError.value = err.response?.data?.error || '重置失败'
  } finally {
    modalLoading.value = false
  }
}

const toggleStatus = async (user) => {
  const action = user.is_active ? '禁用' : '启用'
  if (!confirm(`确定要${action}用户 ${user.username} 吗？`)) return

  try {
    await api.put(`/admin/users/${user.id}`, { is_active: !user.is_active })
    fetchUsers(currentPage.value)
  } catch (err) {
    alert(err.response?.data?.error || '操作失败')
  }
}

const deleteUser = async (user) => {
  if (!confirm(`确定要删除用户 ${user.username} 吗？此操作将同时删除该用户的所有服饰数据，且不可恢复。`)) return

  try {
    await api.delete(`/admin/users/${user.id}`)
    fetchUsers(currentPage.value)
  } catch (err) {
    alert(err.response?.data?.error || '删除失败')
  }
}
</script>

<style scoped>
.admin-page .page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.search-bar {
  margin-bottom: 20px;
}

.search-bar input {
  max-width: 300px;
}

.user-table {
  width: 100%;
  border-collapse: collapse;
}

.user-table th,
.user-table td {
  padding: 12px;
  text-align: left;
  border-bottom: 1px solid var(--border-color);
}

.user-table th {
  font-weight: 600;
  color: var(--text-light);
  font-size: 13px;
}

.badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
}

.badge.admin {
  background: #e8f4fd;
  color: #1976d2;
  margin-left: 8px;
}

.badge.active {
  background: #e8f5e9;
  color: #2e7d32;
}

.badge.inactive {
  background: #ffebee;
  color: #c62828;
}

.actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.btn-small {
  padding: 4px 10px;
  font-size: 12px;
  background: var(--bg-color);
  border: 1px solid var(--border-color);
}

.btn-small:hover {
  background: var(--border-color);
}

.btn-small.danger {
  color: var(--danger-color);
}

.btn-small.danger:hover {
  background: #ffebee;
}

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 16px;
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid var(--border-color);
}

.checkbox label {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}

.checkbox input[type="checkbox"] {
  width: auto;
}

@media (max-width: 768px) {
  .user-table {
    display: block;
    overflow-x: auto;
  }

  .actions {
    flex-direction: column;
  }
}
</style>
