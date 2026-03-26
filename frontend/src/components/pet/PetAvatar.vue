<template>
  <div
    class="pet-avatar"
    :class="[state, `mood-${mood}`]"
    :style="{ width: size + 'px', height: size + 'px' }"
    @click="$emit('click')"
  >
    <span class="pet-emoji" :style="{ fontSize: (size * 0.55) + 'px' }">{{ emoji }}</span>
  </div>
</template>

<script setup>
const SPECIES_EMOJI = { cat: '🐱', owl: '🦉', fox: '🦊', bunny: '🐰', bear: '🐻' }

const props = defineProps({
  mood: { type: String, default: 'neutral' },
  state: { type: String, default: 'idle' },
  species: { type: String, default: 'cat' },
  size: { type: Number, default: 64 },
})
defineEmits(['click'])

const emoji = SPECIES_EMOJI[props.species] || '🐱'
</script>

<style scoped>
.pet-avatar {
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.18);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
  user-select: none;
}
.pet-avatar:hover {
  transform: scale(1.08);
  box-shadow: 0 6px 28px rgba(0, 0, 0, 0.22);
}
.pet-emoji { line-height: 1; }

/* ── Mood Gradients ── */
.mood-neutral  { background: linear-gradient(135deg, #667eea, #764ba2); }
.mood-happy    { background: linear-gradient(135deg, #f6d365, #fda085); }
.mood-sad      { background: linear-gradient(135deg, #a1c4fd, #c2e9fb); }
.mood-excited  { background: linear-gradient(135deg, #f093fb, #f5576c); }
.mood-sleepy   { background: linear-gradient(135deg, #c3cfe2, #f5f7fa); }
.mood-angry    { background: linear-gradient(135deg, #ff6b6b, #ee5a24); }
.mood-alert    { background: linear-gradient(135deg, #00b09b, #96c93d); }

/* ── State Animations ── */
.idle     { animation: petFloat 4s ease-in-out infinite; }
.happy    { animation: petBounce 0.8s ease infinite; }
.sad      { animation: petDroop 3s ease-in-out infinite; }
.excited  { animation: petWiggle 0.5s ease infinite; }
.thinking { animation: petPulse 1.5s ease infinite; }
.talking  { animation: petTalk 0.6s ease infinite; }
.sleepy   { animation: petSway 5s ease-in-out infinite; }

@keyframes petFloat {
  0%, 100% { transform: translateY(0) rotate(0deg); }
  50% { transform: translateY(-8px) rotate(2deg); }
}
@keyframes petBounce {
  0%, 100% { transform: translateY(0) scale(1); }
  50% { transform: translateY(-12px) scale(1.06); }
}
@keyframes petDroop {
  0%, 100% { transform: translateY(0) rotate(0deg); }
  50% { transform: translateY(4px) rotate(-3deg); }
}
@keyframes petWiggle {
  0%, 100% { transform: rotate(0deg); }
  25% { transform: rotate(8deg); }
  75% { transform: rotate(-8deg); }
}
@keyframes petPulse {
  0%, 100% { transform: scale(1); opacity: 1; }
  50% { transform: scale(1.08); opacity: 0.85; }
}
@keyframes petTalk {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.04) translateY(-2px); }
}
@keyframes petSway {
  0%, 100% { transform: translateX(0) rotate(0); }
  25% { transform: translateX(-3px) rotate(-2deg); }
  75% { transform: translateX(3px) rotate(2deg); }
}

@media (prefers-reduced-motion: reduce) {
  .pet-avatar { animation: none !important; }
}
</style>
