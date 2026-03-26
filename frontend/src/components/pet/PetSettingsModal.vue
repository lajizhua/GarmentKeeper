<template>
  <div v-if="modelValue" class="modal-overlay" @click.self="close">
    <div class="modal pet-settings-modal">
      <div class="modal-header">
        <h3>{{ hasPet ? '宠物设置' : '创建你的衣橱宠物' }}</h3>
        <button class="modal-close" @click="close">&times;</button>
      </div>

      <div class="modal-body">
        <!-- Templates (only when creating) -->
        <div v-if="!hasPet && templates.length" class="section">
          <label class="section-label">快速创建</label>
          <div class="template-cards">
            <div v-for="t in templates" :key="t.key" class="template-card" @click="useTemplate(t.key)">
              <span class="t-emoji">{{ speciesEmoji(t.avatar_type) }}</span>
              <div class="t-info">
                <strong>{{ t.name }}</strong>
                <p>{{ t.description }}</p>
              </div>
            </div>
          </div>
          <div class="or-divider"><span>或自定义创建</span></div>
        </div>

        <!-- Avatar Selection -->
        <div class="section">
          <label class="section-label">选择形象</label>
          <div class="avatar-options">
            <button v-for="(emoji, key) in SPECIES" :key="key"
                    :class="['avatar-opt', { active: form.avatar_type === key }]"
                    @click="form.avatar_type = key; form.species = key">
              {{ emoji }}
            </button>
          </div>
        </div>

        <!-- Name -->
        <div class="section">
          <label class="section-label">名字</label>
          <input v-model="form.name" placeholder="给宠物起个名字..." />
        </div>

        <!-- Personality Sliders -->
        <div class="section">
          <label class="section-label">性格设定</label>
          <div class="trait-sliders">
            <div class="trait-row" v-for="t in TRAITS" :key="t.key">
              <span class="trait-label">{{ t.left }}</span>
              <input type="range" min="0" max="100" v-model.number="traitValues[t.key]" />
              <span class="trait-label">{{ t.right }}</span>
            </div>
          </div>
        </div>

        <!-- Speaking Style -->
        <div class="section">
          <label class="section-label">说话风格</label>
          <div class="style-chips">
            <button v-for="s in STYLES" :key="s.value"
                    :class="['chip', { active: form.speaking_style === s.value }]"
                    @click="form.speaking_style = s.value">
              {{ s.label }}
            </button>
          </div>
        </div>

        <!-- Backstory -->
        <div class="section">
          <label class="section-label">背景故事 <span class="optional">(可选)</span></label>
          <textarea v-model="form.backstory" placeholder="描述宠物的背景故事..." rows="3"></textarea>
        </div>

        <!-- Model Config (collapsible) -->
        <div class="section">
          <button class="collapse-toggle" @click="showModelConfig = !showModelConfig">
            🧠 AI 模型配置 {{ showModelConfig ? '▲' : '▼' }}
          </button>
          <div v-if="showModelConfig" class="model-config">
            <div class="form-group">
              <label>模型提供商</label>
              <select v-model="modelConfig.llm_provider">
                <option value="">使用全局默认</option>
                <option value="openai">OpenAI</option>
                <option value="qwen">通义千问</option>
                <option value="deepseek">DeepSeek</option>
                <option value="custom">自定义</option>
              </select>
            </div>
            <div class="form-group">
              <label>模型名称</label>
              <input v-model="modelConfig.llm_model" placeholder="如 gpt-4o-mini" />
            </div>
            <div class="form-group">
              <label>API 地址</label>
              <input v-model="modelConfig.llm_api_base" placeholder="https://api.openai.com/v1" />
            </div>
            <div class="form-group">
              <label>API Key</label>
              <input v-model="modelConfig.llm_api_key" type="password" placeholder="sk-..." />
            </div>
            <div class="form-group">
              <label>创造力 ({{ (modelConfig.llm_temperature / 100).toFixed(1) }})</label>
              <input type="range" min="10" max="100" v-model.number="modelConfig.llm_temperature" />
            </div>
            <button v-if="hasPet" class="btn-test" @click="testConnection" :disabled="testing">
              {{ testing ? '测试中...' : '🔍 测试连接' }}
            </button>
            <p v-if="testResult" :class="['test-result', testResult.success ? 'ok' : 'fail']">
              {{ testResult.success ? `✅ 连接成功 (${testResult.latency_ms}ms)` : `❌ ${testResult.error}` }}
            </p>
          </div>
        </div>
      </div>

      <div class="modal-footer">
        <button class="btn-secondary" @click="close">取消</button>
        <button class="btn-primary" @click="save" :disabled="!form.name.trim() || saving">
          {{ saving ? '保存中...' : (hasPet ? '保存' : '创建') }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { usePetStore } from '@/store/pet'
import petApi from '@/api/pet'

const SPECIES = { cat: '🐱', fox: '🦊', owl: '🦉', bunny: '🐰', bear: '🐻' }
const TRAITS = [
  { key: 'extraversion', left: '内敛', right: '活泼' },
  { key: 'agreeableness', left: '毒舌', right: '温柔' },
  { key: 'openness', left: '保守', right: '新潮' },
  { key: 'conscientiousness', left: '随意', right: '严谨' },
  { key: 'neuroticism', left: '理性', right: '感性' },
]
const STYLES = [
  { value: 'cute', label: '可爱卖萌' },
  { value: 'cool', label: '高冷傲娇' },
  { value: 'witty', label: '幽默吐槽' },
  { value: 'formal', label: '温柔知性' },
  { value: 'playful', label: '热血元气' },
]

const props = defineProps({ modelValue: { type: Boolean, default: false } })
const emit = defineEmits(['update:modelValue', 'created', 'updated'])

const petStore = usePetStore()
const hasPet = computed(() => petStore.hasPet)
const templates = ref([])

const form = reactive({
  name: '', species: 'cat', avatar_type: 'cat',
  speaking_style: 'cute', backstory: '',
})
const traitValues = reactive({
  extraversion: 60, agreeableness: 70,
  openness: 70, conscientiousness: 50, neuroticism: 30,
})
const modelConfig = reactive({
  llm_provider: '', llm_model: '', llm_api_base: '',
  llm_api_key: '', llm_temperature: 80,
})
const showModelConfig = ref(false)
const saving = ref(false)
const testing = ref(false)
const testResult = ref(null)

function speciesEmoji(type) { return SPECIES[type] || '🐱' }

function close() { emit('update:modelValue', false) }

function loadFromPersona(persona) {
  if (!persona) return
  form.name = persona.name || ''
  form.species = persona.species || 'cat'
  form.avatar_type = persona.avatar_type || 'cat'
  form.speaking_style = persona.speaking_style || 'cute'
  form.backstory = persona.backstory || ''
  traitValues.extraversion = Math.round((persona.trait_extraversion ?? 0.6) * 100)
  traitValues.agreeableness = Math.round((persona.trait_agreeableness ?? 0.7) * 100)
  traitValues.openness = Math.round((persona.trait_openness ?? 0.7) * 100)
  traitValues.conscientiousness = Math.round((persona.trait_conscientiousness ?? 0.5) * 100)
  traitValues.neuroticism = Math.round((persona.trait_neuroticism ?? 0.3) * 100)
  modelConfig.llm_provider = persona.llm_provider || ''
  modelConfig.llm_model = persona.llm_model || ''
  modelConfig.llm_api_base = persona.llm_api_base || ''
  modelConfig.llm_temperature = Math.round((persona.llm_temperature ?? 0.8) * 100)
}

watch(() => props.modelValue, async (v) => {
  if (v) {
    if (hasPet.value) loadFromPersona(petStore.persona)
    if (!templates.value.length) {
      templates.value = await petStore.loadTemplates()
    }
  }
})

async function useTemplate(key) {
  saving.value = true
  try {
    await petStore.createFromTemplate(key)
    emit('created')
    close()
  } catch (e) {
    alert('创建失败: ' + (e.response?.data?.message || e.message))
  } finally {
    saving.value = false
  }
}

async function save() {
  if (!form.name.trim()) return
  saving.value = true

  const data = {
    ...form,
    trait_extraversion: traitValues.extraversion / 100,
    trait_agreeableness: traitValues.agreeableness / 100,
    trait_openness: traitValues.openness / 100,
    trait_conscientiousness: traitValues.conscientiousness / 100,
    trait_neuroticism: traitValues.neuroticism / 100,
  }

  try {
    if (hasPet.value) {
      await petStore.updatePersona(data)
      // Update model config separately if changed
      if (modelConfig.llm_provider || modelConfig.llm_model) {
        const mc = { ...modelConfig, llm_temperature: modelConfig.llm_temperature / 100 }
        await petApi.updateModelConfig(petStore.persona.id, mc)
      }
      emit('updated')
    } else {
      await petStore.createPersona(data)
      emit('created')
    }
    close()
  } catch (e) {
    alert('保存失败: ' + (e.response?.data?.message || e.message))
  } finally {
    saving.value = false
  }
}

async function testConnection() {
  if (!petStore.persona) return
  testing.value = true
  testResult.value = null
  try {
    const res = await petApi.testModelConnection(petStore.persona.id)
    testResult.value = res.data?.data || res.data
  } catch (e) {
    testResult.value = { success: false, error: e.message }
  } finally {
    testing.value = false
  }
}
</script>

<style scoped>
.pet-settings-modal { max-width: 520px; width: 92%; max-height: 85vh; }
.modal-body { padding: 20px; overflow-y: auto; max-height: calc(85vh - 120px); }

.section { margin-bottom: 20px; }
.section-label {
  display: block; margin-bottom: 8px;
  font-weight: 600; font-size: 14px; color: var(--text-color, #333);
}
.optional { font-weight: 400; color: var(--text-light, #999); font-size: 12px; }

/* Template cards */
.template-cards { display: flex; flex-direction: column; gap: 10px; }
.template-card {
  display: flex; align-items: center; gap: 14px;
  padding: 14px 16px; border: 1px solid var(--border-color, #ddd);
  border-radius: 12px; cursor: pointer; transition: all 0.2s;
}
.template-card:hover {
  border-color: var(--primary-color, #4a90a4);
  box-shadow: 0 2px 12px rgba(74,144,164,0.15);
}
.t-emoji { font-size: 36px; }
.t-info strong { font-size: 15px; }
.t-info p { font-size: 13px; color: var(--text-light, #666); margin-top: 2px; }

.or-divider {
  text-align: center; margin: 18px 0; position: relative;
  color: var(--text-light, #999); font-size: 13px;
}
.or-divider::before, .or-divider::after {
  content: ''; position: absolute; top: 50%; width: 30%;
  height: 1px; background: var(--border-color, #ddd);
}
.or-divider::before { left: 0; }
.or-divider::after { right: 0; }

/* Avatar options */
.avatar-options { display: flex; gap: 10px; }
.avatar-opt {
  width: 52px; height: 52px; border-radius: 50%;
  border: 2px solid var(--border-color, #ddd);
  background: var(--bg-color, #f5f5f5);
  font-size: 28px; cursor: pointer; transition: all 0.2s;
  display: flex; align-items: center; justify-content: center; padding: 0;
}
.avatar-opt.active {
  border-color: var(--primary-color, #4a90a4);
  box-shadow: 0 0 0 3px rgba(74,144,164,0.2);
  background: #fff;
}
.avatar-opt:hover { border-color: var(--primary-color, #4a90a4); }

/* Trait sliders */
.trait-sliders { display: flex; flex-direction: column; gap: 10px; }
.trait-row {
  display: flex; align-items: center; gap: 10px;
}
.trait-label { font-size: 13px; color: var(--text-light, #666); width: 36px; text-align: center; }
.trait-row input[type="range"] {
  flex: 1; accent-color: var(--primary-color, #4a90a4);
  height: 6px; border: none; padding: 0;
}

/* Style chips */
.style-chips { display: flex; flex-wrap: wrap; gap: 8px; }
.chip {
  padding: 6px 16px; border-radius: 20px;
  border: 1px solid var(--border-color, #ddd);
  background: var(--bg-color, #f5f5f5);
  font-size: 13px; cursor: pointer; transition: all 0.2s;
}
.chip.active {
  background: var(--primary-color, #4a90a4);
  color: #fff; border-color: var(--primary-color, #4a90a4);
}
.chip:hover { border-color: var(--primary-color, #4a90a4); }

/* Model config */
.collapse-toggle {
  background: none; border: none; font-size: 14px; color: var(--text-light, #666);
  cursor: pointer; padding: 8px 0; font-weight: 500;
}
.model-config { margin-top: 12px; display: flex; flex-direction: column; gap: 12px; }
.model-config .form-group label { font-size: 13px; margin-bottom: 4px; display: block; color: var(--text-light); }
.btn-test {
  align-self: flex-start; padding: 6px 16px; border-radius: 6px;
  background: var(--bg-color, #f5f5f5); border: 1px solid var(--border-color);
  cursor: pointer; font-size: 13px;
}
.btn-test:disabled { opacity: 0.6; cursor: not-allowed; }
.test-result { font-size: 13px; margin-top: 4px; }
.test-result.ok { color: var(--success-color, #27ae60); }
.test-result.fail { color: var(--danger-color, #e74c3c); }
</style>
