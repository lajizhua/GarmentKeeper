<template>
  <transition name="bubble">
    <div v-if="visible && message" class="mood-bubble">
      <span class="bubble-text">{{ message }}</span>
      <span class="bubble-arrow"></span>
    </div>
  </transition>
</template>

<script setup>
import { watch } from 'vue'

const props = defineProps({
  message: { type: String, default: '' },
  visible: { type: Boolean, default: false },
})
const emit = defineEmits(['hide'])

watch(() => props.visible, (v) => {
  if (v) {
    setTimeout(() => emit('hide'), 5000)
  }
})
</script>

<style scoped>
.mood-bubble {
  position: absolute;
  bottom: calc(100% + 8px);
  left: 50%;
  transform: translateX(-50%);
  background: #fff;
  color: var(--text-color, #333);
  padding: 8px 14px;
  border-radius: 12px;
  font-size: 13px;
  max-width: 180px;
  box-shadow: 0 3px 12px rgba(0,0,0,0.12);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  z-index: 2;
  pointer-events: none;
}
.bubble-arrow {
  position: absolute;
  bottom: -6px;
  left: 50%;
  transform: translateX(-50%);
  width: 0;
  height: 0;
  border-left: 6px solid transparent;
  border-right: 6px solid transparent;
  border-top: 6px solid #fff;
}
.bubble-enter-active { animation: bubbleIn 0.25s ease; }
.bubble-leave-active { animation: bubbleOut 0.2s ease forwards; }
@keyframes bubbleIn {
  from { opacity: 0; transform: translateX(-50%) translateY(6px); }
  to   { opacity: 1; transform: translateX(-50%) translateY(0); }
}
@keyframes bubbleOut {
  from { opacity: 1; transform: translateX(-50%) translateY(0); }
  to   { opacity: 0; transform: translateX(-50%) translateY(6px); }
}
</style>
