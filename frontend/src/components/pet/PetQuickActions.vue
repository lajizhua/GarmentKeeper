<template>
  <transition name="actions">
    <div v-if="visible" class="quick-actions">
      <button class="qa-btn" style="--i:0" @click="$emit('action','pet')" title="摸摸">🤚</button>
      <button class="qa-btn" style="--i:1" @click="$emit('action','feed')" title="喂食">🍖</button>
      <button class="qa-btn" style="--i:2" @click="$emit('action','play')" title="玩耍">🎮</button>
      <button class="qa-btn" style="--i:3" @click="$emit('settings')" title="设置">⚙️</button>
    </div>
  </transition>
</template>

<script setup>
defineProps({ visible: { type: Boolean, default: false } })
defineEmits(['action', 'settings'])
</script>

<style scoped>
.quick-actions {
  position: absolute;
  bottom: 100%;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  gap: 8px;
  padding-bottom: 10px;
  z-index: 3;
}
.qa-btn {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  background: #fff;
  border: 1px solid var(--border-color, #ddd);
  font-size: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
  padding: 0;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
  animation: qaPopIn 0.25s ease backwards;
  animation-delay: calc(var(--i) * 0.05s);
}
.qa-btn:hover {
  transform: scale(1.15);
  box-shadow: 0 3px 12px rgba(0,0,0,0.16);
}
@keyframes qaPopIn {
  from { opacity: 0; transform: scale(0.3) translateY(10px); }
  to   { opacity: 1; transform: scale(1) translateY(0); }
}
.actions-enter-active { transition: opacity 0.2s ease; }
.actions-leave-active { transition: opacity 0.15s ease; }
.actions-enter-from, .actions-leave-to { opacity: 0; }
</style>
