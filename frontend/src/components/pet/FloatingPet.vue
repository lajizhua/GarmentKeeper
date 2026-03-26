<template>
  <div class="floating-pet-container" :style="positionStyle" v-if="!petStore.personaLoading">
    <!-- Quick Actions -->
    <PetQuickActions :visible="showActions" @action="handleAction" @settings="openSettings" />

    <!-- Mood Bubble -->
    <PetMoodBubble :message="moodMessage" :visible="showMoodBubble" @hide="showMoodBubble = false" />

    <!-- Chat Panel -->
    <transition name="chat-slide">
      <PetChatPanel
        v-if="petStore.isExpanded && petStore.hasPet"
        :messages="petStore.messages"
        :sending="petStore.sending"
        :pet-name="petStore.petName"
        :pet-emoji="petStore.petEmoji"
        :pet-mood="petStore.petMood"
        @send="petStore.sendMessage($event)"
        @close="petStore.toggleChat()"
        @settings="openSettings"
      />
    </transition>

    <!-- Pet Avatar or Create Button -->
    <div
      v-if="petStore.hasPet"
      class="pet-wrapper"
      @click="handleClick"
      @contextmenu.prevent="showActions = !showActions"
      @mouseenter="onMouseEnter"
      @mouseleave="onMouseLeave"
      @mousedown="onDragStart"
    >
      <PetAvatar
        :mood="petStore.petMood"
        :state="petStore.petState"
        :species="petStore.petAvatar"
        :size="isMobile ? 56 : 64"
      />
    </div>
    <div v-else class="create-pet-btn" @click="openSettings">
      <span class="create-icon">+</span>
      <span class="create-label">养只宠物</span>
    </div>

    <!-- Reaction Toast -->
    <transition name="toast">
      <div v-if="reactionText" class="reaction-toast">{{ reactionText }}</div>
    </transition>

    <!-- Settings Modal -->
    <PetSettingsModal v-model="petStore.showSettings" @created="onPetCreated" @updated="onPetUpdated" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { usePetStore } from '@/store/pet'
import PetAvatar from './PetAvatar.vue'
import PetMoodBubble from './PetMoodBubble.vue'
import PetQuickActions from './PetQuickActions.vue'
import PetChatPanel from './PetChatPanel.vue'
import PetSettingsModal from './PetSettingsModal.vue'

const petStore = usePetStore()
const isMobile = ref(window.innerWidth <= 768)
const showActions = ref(false)
const showMoodBubble = ref(false)
const moodMessage = ref('')
const reactionText = ref('')

// Position (draggable on desktop)
const pos = ref({ x: null, y: null })
const isDragging = ref(false)
const dragStart = ref({ x: 0, y: 0 })
const hasDragged = ref(false)

const positionStyle = computed(() => {
  if (isMobile.value) {
    return { position: 'fixed', bottom: '80px', right: '16px', zIndex: 9998 }
  }
  if (pos.value.x !== null && pos.value.y !== null) {
    return {
      position: 'fixed',
      left: pos.value.x + 'px',
      top: pos.value.y + 'px',
      zIndex: 9998,
    }
  }
  return { position: 'fixed', bottom: '24px', right: '24px', zIndex: 9998 }
})

function handleClick() {
  if (hasDragged.value) { hasDragged.value = false; return }
  showActions.value = false
  petStore.toggleChat()
}

function onMouseEnter() {
  if (!petStore.isExpanded && petStore.hasPet && petStore.petMood !== 'neutral') {
    const moods = {
      happy: '心情不错哦~', sad: '有点难过...', excited: '好兴奋！',
      sleepy: '好困...zzZ', angry: '哼！', alert: '主人好！',
    }
    moodMessage.value = moods[petStore.petMood] || ''
    if (moodMessage.value) showMoodBubble.value = true
  }
}

function onMouseLeave() {
  showActions.value = false
}

// Dragging (desktop only)
function onDragStart(e) {
  if (isMobile.value || e.button !== 0) return
  hasDragged.value = false
  const rect = e.currentTarget.closest('.floating-pet-container').getBoundingClientRect()
  dragStart.value = { x: e.clientX - rect.left, y: e.clientY - rect.top }
  window.addEventListener('mousemove', onDragMove)
  window.addEventListener('mouseup', onDragEnd)
}
function onDragMove(e) {
  hasDragged.value = true
  isDragging.value = true
  pos.value = {
    x: Math.max(0, Math.min(window.innerWidth - 80, e.clientX - dragStart.value.x)),
    y: Math.max(0, Math.min(window.innerHeight - 80, e.clientY - dragStart.value.y)),
  }
}
function onDragEnd() {
  isDragging.value = false
  window.removeEventListener('mousemove', onDragMove)
  window.removeEventListener('mouseup', onDragEnd)
  if (pos.value.x !== null) {
    localStorage.setItem('gk_pet_position', JSON.stringify(pos.value))
  }
}

async function handleAction(action) {
  showActions.value = false
  const reaction = await petStore.interact(action)
  if (reaction) {
    reactionText.value = reaction
    setTimeout(() => { reactionText.value = '' }, 3000)
  }
}

function openSettings() {
  showActions.value = false
  petStore.showSettings = true
}

function onPetCreated() {
  petStore.initPet()
}
function onPetUpdated() {
  petStore.syncStatus()
}

function onResize() {
  isMobile.value = window.innerWidth <= 768
}

onMounted(() => {
  window.addEventListener('resize', onResize)
  // Restore position
  try {
    const saved = JSON.parse(localStorage.getItem('gk_pet_position'))
    if (saved && saved.x !== null) pos.value = saved
  } catch { /* ignore */ }
})

onUnmounted(() => {
  window.removeEventListener('resize', onResize)
  petStore.stopHeartbeat()
})
</script>

<style scoped>
.floating-pet-container {
  position: fixed;
  z-index: 9998;
}
.pet-wrapper {
  cursor: grab;
  position: relative;
}
.pet-wrapper:active { cursor: grabbing; }

/* Create pet button */
.create-pet-btn {
  width: 64px;
  height: 64px;
  border-radius: 50%;
  background: linear-gradient(135deg, #667eea, #764ba2);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 4px 20px rgba(0,0,0,0.18);
  transition: transform 0.2s ease;
  color: #fff;
}
.create-pet-btn:hover { transform: scale(1.08); }
.create-icon { font-size: 24px; font-weight: 300; line-height: 1; }
.create-label { font-size: 10px; margin-top: 2px; }

/* Reaction toast */
.reaction-toast {
  position: absolute;
  bottom: calc(100% + 8px);
  left: 50%;
  transform: translateX(-50%);
  background: #fff;
  padding: 8px 16px;
  border-radius: 12px;
  font-size: 14px;
  box-shadow: 0 3px 14px rgba(0,0,0,0.12);
  white-space: nowrap;
  z-index: 5;
}

/* Transitions */
.chat-slide-enter-active, .chat-slide-leave-active {
  transition: all 0.3s ease;
}
.chat-slide-enter-from, .chat-slide-leave-to {
  opacity: 0;
  transform: translateY(20px) scale(0.95);
}

.toast-enter-active { animation: toastIn 0.25s ease; }
.toast-leave-active { animation: toastOut 0.2s ease forwards; }
@keyframes toastIn {
  from { opacity: 0; transform: translateX(-50%) translateY(6px); }
  to   { opacity: 1; transform: translateX(-50%) translateY(0); }
}
@keyframes toastOut {
  from { opacity: 1; }
  to   { opacity: 0; }
}

@media (max-width: 768px) {
  .create-pet-btn { width: 56px; height: 56px; }
  .create-icon { font-size: 22px; }
  .create-label { font-size: 9px; }
}
</style>
