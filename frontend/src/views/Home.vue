<template>
  <div class="container home-page">
    <div class="page-header">
      <div class="header-left">
        <h1>我的衣橱</h1>
        <span class="garment-count">共 {{ garmentStore.total }} 件</span>
      </div>
      <div class="header-actions">
        <button @click="toggleViewMode" class="btn-secondary">
          {{ viewMode === 'grid' ? '列表视图' : '网格视图' }}
        </button>
        <button @click="showUploadModal = true" class="btn-primary">
          上传服饰
        </button>
      </div>
    </div>

    <div class="filters card">
      <div class="filter-row">
        <input
          v-model="filters.keyword"
          type="text"
          placeholder="搜索名称、品牌、备注..."
          @input="debouncedFetch"
        />
        <select v-model="filters.season" @change="fetchGarments">
          <option value="">全部季节</option>
          <option value="春">春</option>
          <option value="夏">夏</option>
          <option value="秋">秋</option>
          <option value="冬">冬</option>
          <option value="四季">四季</option>
        </select>
        <select v-model="filters.category" @change="fetchGarments">
          <option value="">全部分类</option>
          <optgroup label="上装">
            <option value="T恤">T恤</option>
            <option value="衬衫">衬衫</option>
            <option value="polo衫">Polo衫</option>
            <option value="卫衣">卫衣</option>
            <option value="毛衣">毛衣</option>
            <option value="针织衫">针织衫</option>
            <option value="背心">背心</option>
            <option value="吊带">吊带</option>
          </optgroup>
          <optgroup label="外套">
            <option value="西装">西装</option>
            <option value="夹克">夹克</option>
            <option value="牛仔外套">牛仔外套</option>
            <option value="风衣">风衣</option>
            <option value="大衣">大衣</option>
            <option value="羽绒服">羽绒服</option>
            <option value="棉服">棉服</option>
            <option value="皮衣">皮衣</option>
            <option value="开衫">开衫</option>
            <option value="马甲">马甲</option>
            <option value="冲锋衣">冲锋衣</option>
          </optgroup>
          <optgroup label="下装">
            <option value="牛仔裤">牛仔裤</option>
            <option value="休闲裤">休闲裤</option>
            <option value="西裤">西裤</option>
            <option value="运动裤">运动裤</option>
            <option value="短裤">短裤</option>
            <option value="半身裙">半身裙</option>
            <option value="连衣裙">连衣裙</option>
            <option value="打底裤">打底裤</option>
          </optgroup>
          <optgroup label="鞋靴">
            <option value="运动鞋">运动鞋</option>
            <option value="休闲鞋">休闲鞋</option>
            <option value="皮鞋">皮鞋</option>
            <option value="帆布鞋">帆布鞋</option>
            <option value="凉鞋">凉鞋</option>
            <option value="拖鞋">拖鞋</option>
            <option value="靴子">靴子</option>
            <option value="高跟鞋">高跟鞋</option>
          </optgroup>
          <optgroup label="配饰">
            <option value="帽子">帽子</option>
            <option value="围巾">围巾</option>
            <option value="领带">领带</option>
            <option value="腰带">腰带</option>
            <option value="手套">手套</option>
            <option value="袜子">袜子</option>
            <option value="眼镜">眼镜</option>
            <option value="手表">手表</option>
            <option value="项链">项链</option>
            <option value="耳饰">耳饰</option>
            <option value="戒指">戒指</option>
            <option value="手链">手链</option>
          </optgroup>
          <optgroup label="包袋">
            <option value="双肩包">双肩包</option>
            <option value="单肩包">单肩包</option>
            <option value="手提包">手提包</option>
            <option value="斜挎包">斜挎包</option>
            <option value="钱包">钱包</option>
            <option value="公文包">公文包</option>
          </optgroup>
          <optgroup label="内衣/家居">
            <option value="内衣">内衣</option>
            <option value="内裤">内裤</option>
            <option value="睡衣">睡衣</option>
            <option value="家居服">家居服</option>
            <option value="浴袍">浴袍</option>
          </optgroup>
          <optgroup label="运动">
            <option value="运动上衣">运动上衣</option>
            <option value="运动内衣">运动内衣</option>
            <option value="瑜伽服">瑜伽服</option>
            <option value="泳装">泳装</option>
          </optgroup>
          <optgroup label="套装">
            <option value="西装套装">西装套装</option>
            <option value="运动套装">运动套装</option>
            <option value="休闲套装">休闲套装</option>
          </optgroup>
          <option value="其他">其他</option>
        </select>
      </div>
    </div>

    <div v-if="garmentStore.loading" class="loading"></div>

    <div v-else-if="garmentStore.garments.length === 0" class="empty-state card">
      <p>还没有添加任何服饰</p>
      <button @click="showUploadModal = true" class="btn-primary">上传第一件服饰</button>
    </div>

    <div v-else :class="['garment-list', viewMode]">
      <div
        v-for="garment in garmentStore.garments"
        :key="garment.id"
        class="garment-card card"
        @click="viewGarment(garment)"
      >
        <div class="garment-image">
          <img :src="garment.image_path" :alt="garment.name || '服饰图片'" loading="lazy" />
        </div>
        <div class="garment-info">
          <h3>{{ garment.name || '未命名' }}</h3>
          <div class="garment-meta">
            <span v-if="garment.brand">{{ garment.brand }}</span>
            <span v-if="garment.season">{{ garment.season }}</span>
            <span v-if="garment.category">{{ garment.category }}</span>
          </div>
        </div>
      </div>
    </div>

    <div v-if="garmentStore.total > 20" class="pagination">
      <button
        :disabled="garmentStore.currentPage <= 1"
        @click="goToPage(garmentStore.currentPage - 1)"
      >
        上一页
      </button>
      <span>{{ garmentStore.currentPage }} / {{ Math.ceil(garmentStore.total / 20) }}</span>
      <button
        :disabled="garmentStore.currentPage >= Math.ceil(garmentStore.total / 20)"
        @click="goToPage(garmentStore.currentPage + 1)"
      >
        下一页
      </button>
    </div>

    <!-- Upload Modal -->
    <div v-if="showUploadModal" class="modal-overlay" @click.self="closeUploadModal">
      <div class="modal upload-modal">
        <div class="modal-header">
          <h3>上传服饰</h3>
          <button class="modal-close" @click="closeUploadModal">&times;</button>
        </div>
        <div class="modal-body">
          <form @submit.prevent="handleUpload">
            <div class="form-group">
              <label>选择图片 *</label>
              <!-- 图片来源选择 -->
              <div class="image-source-tabs">
                <button
                  type="button"
                  :class="['tab-btn', { active: imageSource === 'gallery' }]"
                  @click="imageSource = 'gallery'"
                >
                  从相册选择
                </button>
                <button
                  type="button"
                  :class="['tab-btn', { active: imageSource === 'camera' }]"
                  @click="imageSource = 'camera'"
                >
                  拍照上传
                </button>
              </div>

              <!-- 相册选择 -->
              <input
                v-if="imageSource === 'gallery'"
                ref="fileInput"
                type="file"
                accept="image/*"
                @change="handleFileSelect"
                :disabled="analyzing"
              />

              <!-- 拍照上传 -->
              <div v-if="imageSource === 'camera'" class="camera-section">
                <input
                  ref="cameraInput"
                  type="file"
                  accept="image/*"
                  capture="environment"
                  @change="handleFileSelect"
                  :disabled="analyzing"
                  class="camera-input"
                />
                <button
                  type="button"
                  class="btn-camera"
                  @click="openCamera"
                  :disabled="analyzing"
                >
                  打开相机拍照
                </button>
              </div>

              <div v-if="previewUrl" class="image-preview">
                <img :src="previewUrl" alt="预览" />
                <button type="button" class="remove-preview" @click="removePreview">&times;</button>
              </div>
            </div>

            <!-- AI 分析按钮 -->
            <div v-if="garmentStore.aiEnabled && selectedFile && !analyzedFilename" class="ai-analyze-section">
              <button
                type="button"
                class="btn-ai"
                :disabled="analyzing"
                @click="handleAiAnalyze"
              >
                <span v-if="analyzing" class="analyzing-spinner"></span>
                {{ analyzing ? 'AI 分析中...' : 'AI 智能识别' }}
              </button>
              <span class="ai-hint">点击使用 AI 自动识别服饰信息</span>
            </div>

            <!-- AI 分析结果提示 -->
            <div v-if="aiAnalyzed" class="ai-result-hint">
              <span class="ai-tag">AI 已识别</span>
              <span v-if="aiAnalysis.color">颜色: {{ aiAnalysis.color }}</span>
              <span v-if="aiAnalysis.style">风格: {{ aiAnalysis.style }}</span>
              <span v-if="aiAnalysis.features">特点: {{ aiAnalysis.features }}</span>
            </div>

            <div class="form-group">
              <label>服饰名称</label>
              <input v-model="uploadForm.name" type="text" placeholder="如：黑色羽绒服" />
            </div>

            <div class="form-row">
              <div class="form-group">
                <label>品牌</label>
                <input v-model="uploadForm.brand" type="text" placeholder="品牌名称" />
              </div>
              <div class="form-group">
                <label>尺码</label>
                <input v-model="uploadForm.size" type="text" placeholder="如：M、L、XL" />
              </div>
            </div>

            <div class="form-row">
              <div class="form-group">
                <label>季节</label>
                <select v-model="uploadForm.season">
                  <option value="">请选择</option>
                  <option value="春">春</option>
                  <option value="夏">夏</option>
                  <option value="秋">秋</option>
                  <option value="冬">冬</option>
                  <option value="四季">四季</option>
                </select>
              </div>
              <div class="form-group">
                <label>分类</label>
                <select v-model="uploadForm.category">
                  <option value="">请选择</option>
                  <optgroup label="上装">
                    <option value="T恤">T恤</option>
                    <option value="衬衫">衬衫</option>
                    <option value="polo衫">Polo衫</option>
                    <option value="卫衣">卫衣</option>
                    <option value="毛衣">毛衣</option>
                    <option value="针织衫">针织衫</option>
                    <option value="背心">背心</option>
                    <option value="吊带">吊带</option>
                  </optgroup>
                  <optgroup label="外套">
                    <option value="西装">西装</option>
                    <option value="夹克">夹克</option>
                    <option value="牛仔外套">牛仔外套</option>
                    <option value="风衣">风衣</option>
                    <option value="大衣">大衣</option>
                    <option value="羽绒服">羽绒服</option>
                    <option value="棉服">棉服</option>
                    <option value="皮衣">皮衣</option>
                    <option value="开衫">开衫</option>
                    <option value="马甲">马甲</option>
                    <option value="冲锋衣">冲锋衣</option>
                  </optgroup>
                  <optgroup label="下装">
                    <option value="牛仔裤">牛仔裤</option>
                    <option value="休闲裤">休闲裤</option>
                    <option value="西裤">西裤</option>
                    <option value="运动裤">运动裤</option>
                    <option value="短裤">短裤</option>
                    <option value="半身裙">半身裙</option>
                    <option value="连衣裙">连衣裙</option>
                    <option value="打底裤">打底裤</option>
                  </optgroup>
                  <optgroup label="鞋靴">
                    <option value="运动鞋">运动鞋</option>
                    <option value="休闲鞋">休闲鞋</option>
                    <option value="皮鞋">皮鞋</option>
                    <option value="帆布鞋">帆布鞋</option>
                    <option value="凉鞋">凉鞋</option>
                    <option value="拖鞋">拖鞋</option>
                    <option value="靴子">靴子</option>
                    <option value="高跟鞋">高跟鞋</option>
                  </optgroup>
                  <optgroup label="配饰">
                    <option value="帽子">帽子</option>
                    <option value="围巾">围巾</option>
                    <option value="领带">领带</option>
                    <option value="腰带">腰带</option>
                    <option value="手套">手套</option>
                    <option value="袜子">袜子</option>
                    <option value="眼镜">眼镜</option>
                    <option value="手表">手表</option>
                    <option value="项链">项链</option>
                    <option value="耳饰">耳饰</option>
                    <option value="戒指">戒指</option>
                    <option value="手链">手链</option>
                  </optgroup>
                  <optgroup label="包袋">
                    <option value="双肩包">双肩包</option>
                    <option value="单肩包">单肩包</option>
                    <option value="手提包">手提包</option>
                    <option value="斜挎包">斜挎包</option>
                    <option value="钱包">钱包</option>
                    <option value="公文包">公文包</option>
                  </optgroup>
                  <optgroup label="内衣/家居">
                    <option value="内衣">内衣</option>
                    <option value="内裤">内裤</option>
                    <option value="睡衣">睡衣</option>
                    <option value="家居服">家居服</option>
                    <option value="浴袍">浴袍</option>
                  </optgroup>
                  <optgroup label="运动">
                    <option value="运动上衣">运动上衣</option>
                    <option value="运动内衣">运动内衣</option>
                    <option value="瑜伽服">瑜伽服</option>
                    <option value="泳装">泳装</option>
                  </optgroup>
                  <optgroup label="套装">
                    <option value="西装套装">西装套装</option>
                    <option value="运动套装">运动套装</option>
                    <option value="休闲套装">休闲套装</option>
                  </optgroup>
                  <option value="其他">其他</option>
                </select>
              </div>
            </div>

            <div class="form-group">
              <label>购买日期</label>
              <input v-model="uploadForm.purchase_date" type="date" />
            </div>

            <div class="form-group">
              <label>备注</label>
              <textarea v-model="uploadForm.notes" rows="3" placeholder="其他备注信息..."></textarea>
            </div>

            <div v-if="uploadError" class="message error">{{ uploadError }}</div>
          </form>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn-secondary" @click="closeUploadModal">取消</button>
          <button
            type="submit"
            class="btn-primary"
            :disabled="uploading || (!selectedFile && !analyzedFilename)"
            @click="handleUpload"
          >
            {{ uploading ? '上传中...' : '确认上传' }}
          </button>
        </div>
      </div>
    </div>

    <!-- Detail Modal -->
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

          <div v-if="!isEditing" class="detail-info">
            <div v-if="selectedGarment.brand" class="detail-item">
              <span class="label">品牌</span>
              <span>{{ selectedGarment.brand }}</span>
            </div>
            <div v-if="selectedGarment.size" class="detail-item">
              <span class="label">尺码</span>
              <span>{{ selectedGarment.size }}</span>
            </div>
            <div v-if="selectedGarment.season" class="detail-item">
              <span class="label">季节</span>
              <span>{{ selectedGarment.season }}</span>
            </div>
            <div v-if="selectedGarment.category" class="detail-item">
              <span class="label">分类</span>
              <span>{{ selectedGarment.category }}</span>
            </div>
            <div v-if="selectedGarment.purchase_date" class="detail-item">
              <span class="label">购买日期</span>
              <span>{{ selectedGarment.purchase_date }}</span>
            </div>
            <div v-if="selectedGarment.notes" class="detail-item notes">
              <span class="label">备注</span>
              <span>{{ selectedGarment.notes }}</span>
            </div>
          </div>

          <form v-else @submit.prevent="saveEdit">
            <div class="form-group">
              <label>服饰名称</label>
              <input v-model="editForm.name" type="text" />
            </div>
            <div class="form-row">
              <div class="form-group">
                <label>品牌</label>
                <input v-model="editForm.brand" type="text" />
              </div>
              <div class="form-group">
                <label>尺码</label>
                <input v-model="editForm.size" type="text" />
              </div>
            </div>
            <div class="form-row">
              <div class="form-group">
                <label>季节</label>
                <select v-model="editForm.season">
                  <option value="">请选择</option>
                  <option value="春">春</option>
                  <option value="夏">夏</option>
                  <option value="秋">秋</option>
                  <option value="冬">冬</option>
                  <option value="四季">四季</option>
                </select>
              </div>
              <div class="form-group">
                <label>分类</label>
                <select v-model="editForm.category">
                  <option value="">请选择</option>
                  <optgroup label="上装">
                    <option value="T恤">T恤</option>
                    <option value="衬衫">衬衫</option>
                    <option value="polo衫">Polo衫</option>
                    <option value="卫衣">卫衣</option>
                    <option value="毛衣">毛衣</option>
                    <option value="针织衫">针织衫</option>
                    <option value="背心">背心</option>
                    <option value="吊带">吊带</option>
                  </optgroup>
                  <optgroup label="外套">
                    <option value="西装">西装</option>
                    <option value="夹克">夹克</option>
                    <option value="牛仔外套">牛仔外套</option>
                    <option value="风衣">风衣</option>
                    <option value="大衣">大衣</option>
                    <option value="羽绒服">羽绒服</option>
                    <option value="棉服">棉服</option>
                    <option value="皮衣">皮衣</option>
                    <option value="开衫">开衫</option>
                    <option value="马甲">马甲</option>
                    <option value="冲锋衣">冲锋衣</option>
                  </optgroup>
                  <optgroup label="下装">
                    <option value="牛仔裤">牛仔裤</option>
                    <option value="休闲裤">休闲裤</option>
                    <option value="西裤">西裤</option>
                    <option value="运动裤">运动裤</option>
                    <option value="短裤">短裤</option>
                    <option value="半身裙">半身裙</option>
                    <option value="连衣裙">连衣裙</option>
                    <option value="打底裤">打底裤</option>
                  </optgroup>
                  <optgroup label="鞋靴">
                    <option value="运动鞋">运动鞋</option>
                    <option value="休闲鞋">休闲鞋</option>
                    <option value="皮鞋">皮鞋</option>
                    <option value="帆布鞋">帆布鞋</option>
                    <option value="凉鞋">凉鞋</option>
                    <option value="拖鞋">拖鞋</option>
                    <option value="靴子">靴子</option>
                    <option value="高跟鞋">高跟鞋</option>
                  </optgroup>
                  <optgroup label="配饰">
                    <option value="帽子">帽子</option>
                    <option value="围巾">围巾</option>
                    <option value="领带">领带</option>
                    <option value="腰带">腰带</option>
                    <option value="手套">手套</option>
                    <option value="袜子">袜子</option>
                    <option value="眼镜">眼镜</option>
                    <option value="手表">手表</option>
                    <option value="项链">项链</option>
                    <option value="耳饰">耳饰</option>
                    <option value="戒指">戒指</option>
                    <option value="手链">手链</option>
                  </optgroup>
                  <optgroup label="包袋">
                    <option value="双肩包">双肩包</option>
                    <option value="单肩包">单肩包</option>
                    <option value="手提包">手提包</option>
                    <option value="斜挎包">斜挎包</option>
                    <option value="钱包">钱包</option>
                    <option value="公文包">公文包</option>
                  </optgroup>
                  <optgroup label="内衣/家居">
                    <option value="内衣">内衣</option>
                    <option value="内裤">内裤</option>
                    <option value="睡衣">睡衣</option>
                    <option value="家居服">家居服</option>
                    <option value="浴袍">浴袍</option>
                  </optgroup>
                  <optgroup label="运动">
                    <option value="运动上衣">运动上衣</option>
                    <option value="运动内衣">运动内衣</option>
                    <option value="瑜伽服">瑜伽服</option>
                    <option value="泳装">泳装</option>
                  </optgroup>
                  <optgroup label="套装">
                    <option value="西装套装">西装套装</option>
                    <option value="运动套装">运动套装</option>
                    <option value="休闲套装">休闲套装</option>
                  </optgroup>
                  <option value="其他">其他</option>
                </select>
              </div>
            </div>
            <div class="form-group">
              <label>购买日期</label>
              <input v-model="editForm.purchase_date" type="date" />
            </div>
            <div class="form-group">
              <label>备注</label>
              <textarea v-model="editForm.notes" rows="3"></textarea>
            </div>
          </form>
        </div>
        <div class="modal-footer">
          <button v-if="!isEditing" class="btn-danger" @click="confirmDelete">删除</button>
          <button v-if="!isEditing" class="btn-primary" @click="startEdit">编辑</button>
          <template v-else>
            <button class="btn-secondary" @click="isEditing = false">取消</button>
            <button class="btn-primary" @click="saveEdit">保存</button>
          </template>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useGarmentStore } from '@/store/garment'

const garmentStore = useGarmentStore()

const viewMode = ref('grid')
const showUploadModal = ref(false)
const selectedGarment = ref(null)
const isEditing = ref(false)
const uploading = ref(false)
const uploadError = ref('')
const selectedFile = ref(null)
const previewUrl = ref('')
const imageSource = ref('gallery')
const cameraInput = ref(null)

// AI 分析相关
const analyzing = ref(false)
const aiAnalyzed = ref(false)
const aiAnalysis = ref({})
const analyzedFilename = ref('')

const filters = reactive({
  keyword: '',
  season: '',
  category: ''
})

const uploadForm = reactive({
  name: '',
  brand: '',
  size: '',
  season: '',
  category: '',
  purchase_date: '',
  notes: ''
})

const editForm = reactive({
  name: '',
  brand: '',
  size: '',
  season: '',
  category: '',
  purchase_date: '',
  notes: ''
})

let debounceTimer = null

onMounted(() => {
  fetchGarments()
  garmentStore.fetchCategories()
  garmentStore.fetchAiStatus()
})

const fetchGarments = (page = 1) => {
  garmentStore.fetchGarments({
    page,
    keyword: filters.keyword || undefined,
    season: filters.season || undefined,
    category: filters.category || undefined
  })
}

const debouncedFetch = () => {
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(() => fetchGarments(), 300)
}

const goToPage = (page) => {
  fetchGarments(page)
}

const toggleViewMode = () => {
  viewMode.value = viewMode.value === 'grid' ? 'list' : 'grid'
}

const handleFileSelect = (e) => {
  const file = e.target.files[0]
  if (file) {
    selectedFile.value = file
    previewUrl.value = URL.createObjectURL(file)
    // 重置 AI 分析状态
    aiAnalyzed.value = false
    aiAnalysis.value = {}
    analyzedFilename.value = ''
  }
}

const openCamera = () => {
  if (cameraInput.value) {
    cameraInput.value.click()
  }
}

const removePreview = () => {
  selectedFile.value = null
  previewUrl.value = ''
  aiAnalyzed.value = false
  aiAnalysis.value = {}
  analyzedFilename.value = ''
}

const closeUploadModal = () => {
  showUploadModal.value = false
  selectedFile.value = null
  previewUrl.value = ''
  uploadError.value = ''
  aiAnalyzed.value = false
  aiAnalysis.value = {}
  analyzedFilename.value = ''
  imageSource.value = 'gallery'
  Object.keys(uploadForm).forEach(key => uploadForm[key] = '')
}

// AI 分析
const handleAiAnalyze = async () => {
  if (!selectedFile.value) return

  analyzing.value = true
  uploadError.value = ''

  try {
    const formData = new FormData()
    formData.append('image', selectedFile.value)

    const result = await garmentStore.analyzeImage(formData)

    if (result.analysis) {
      aiAnalysis.value = result.analysis
      aiAnalyzed.value = true
      analyzedFilename.value = result.image_filename
      previewUrl.value = result.image_path

      // 自动填充表单
      if (result.analysis.name) uploadForm.name = result.analysis.name
      if (result.analysis.category) uploadForm.category = result.analysis.category
      if (result.analysis.season) uploadForm.season = result.analysis.season
      if (result.analysis.brand) uploadForm.brand = result.analysis.brand

      // 将额外信息添加到备注
      const extraInfo = []
      if (result.analysis.color) extraInfo.push(`颜色: ${result.analysis.color}`)
      if (result.analysis.style) extraInfo.push(`风格: ${result.analysis.style}`)
      if (result.analysis.material) extraInfo.push(`材质: ${result.analysis.material}`)
      if (result.analysis.features) extraInfo.push(`特点: ${result.analysis.features}`)
      if (extraInfo.length > 0) {
        uploadForm.notes = extraInfo.join('\n')
      }
    }
  } catch (err) {
    uploadError.value = err.response?.data?.error || 'AI 分析失败，请手动填写信息'
  } finally {
    analyzing.value = false
  }
}

const handleUpload = async () => {
  if (!selectedFile.value && !analyzedFilename.value) return

  uploading.value = true
  uploadError.value = ''

  try {
    const formData = new FormData()

    // 如果已经通过 AI 分析上传过图片，使用已保存的文件名
    if (analyzedFilename.value) {
      formData.append('image_filename', analyzedFilename.value)
    } else {
      formData.append('image', selectedFile.value)
    }

    Object.keys(uploadForm).forEach(key => {
      if (uploadForm[key]) {
        formData.append(key, uploadForm[key])
      }
    })

    await garmentStore.createGarment(formData)
    closeUploadModal()
    fetchGarments()
    garmentStore.fetchCategories()
  } catch (err) {
    uploadError.value = err.response?.data?.error || '上传失败，请重试'
  } finally {
    uploading.value = false
  }
}

const viewGarment = (garment) => {
  selectedGarment.value = garment
  isEditing.value = false
}

const startEdit = () => {
  Object.assign(editForm, {
    name: selectedGarment.value.name || '',
    brand: selectedGarment.value.brand || '',
    size: selectedGarment.value.size || '',
    season: selectedGarment.value.season || '',
    category: selectedGarment.value.category || '',
    purchase_date: selectedGarment.value.purchase_date || '',
    notes: selectedGarment.value.notes || ''
  })
  isEditing.value = true
}

const saveEdit = async () => {
  try {
    const updated = await garmentStore.updateGarment(selectedGarment.value.id, editForm)
    selectedGarment.value = updated
    isEditing.value = false
    garmentStore.fetchCategories()
  } catch (err) {
    alert(err.response?.data?.error || '保存失败')
  }
}

const confirmDelete = async () => {
  if (!confirm('确定要删除这件服饰吗？此操作不可恢复。')) return

  try {
    await garmentStore.deleteGarment(selectedGarment.value.id)
    selectedGarment.value = null
  } catch (err) {
    alert(err.response?.data?.error || '删除失败')
  }
}
</script>

<style scoped>
.home-page {
  padding-bottom: 40px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 16px;
}

.header-left {
  display: flex;
  align-items: baseline;
  gap: 12px;
}

.header-left h1 {
  margin: 0;
}

.garment-count {
  color: var(--text-light);
  font-size: 14px;
}

.header-actions {
  display: flex;
  gap: 12px;
}

.filters {
  margin-bottom: 20px;
}

.filter-row {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.filter-row input,
.filter-row select {
  flex: 1;
  min-width: 150px;
}

.garment-list {
  display: grid;
  gap: 20px;
}

.garment-list.grid {
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
}

.garment-list.list {
  grid-template-columns: 1fr;
}

.garment-card {
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
  overflow: hidden;
  padding: 0;
}

.garment-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.15);
}

.garment-list.list .garment-card {
  display: flex;
  align-items: center;
}

.garment-image {
  aspect-ratio: 1;
  overflow: hidden;
  background: #f0f0f0;
}

.garment-list.list .garment-image {
  width: 100px;
  height: 100px;
  flex-shrink: 0;
}

.garment-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.garment-info {
  padding: 12px;
}

.garment-info h3 {
  font-size: 14px;
  margin-bottom: 6px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.garment-meta {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  font-size: 12px;
  color: var(--text-light);
}

.garment-meta span {
  background: var(--bg-color);
  padding: 2px 8px;
  border-radius: 4px;
}

.empty-state {
  text-align: center;
  padding: 60px 20px;
}

.empty-state p {
  margin-bottom: 20px;
  color: var(--text-light);
}

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 16px;
  margin-top: 24px;
}

.pagination button {
  padding: 8px 16px;
  background: white;
  border: 1px solid var(--border-color);
}

.pagination button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.image-preview {
  margin-top: 12px;
  max-height: 200px;
  overflow: hidden;
  border-radius: 8px;
  position: relative;
}

.image-preview img {
  width: 100%;
  height: auto;
  object-fit: contain;
}

.remove-preview {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.6);
  color: white;
  font-size: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0;
}

.image-source-tabs {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.tab-btn {
  flex: 1;
  padding: 10px;
  background: var(--bg-color);
  color: var(--text-color);
  font-size: 14px;
  transition: all 0.2s;
}

.tab-btn.active {
  background: var(--primary-color);
  color: white;
}

.camera-section {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.camera-input {
  display: none;
}

.btn-camera {
  background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
  color: white;
  padding: 14px 20px;
  font-size: 16px;
  font-weight: 500;
}

.form-row {
  display: flex;
  gap: 12px;
}

.form-row .form-group {
  flex: 1;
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
  min-width: 70px;
}

.detail-item.notes {
  flex-direction: column;
}

/* AI 分析相关样式 */
.ai-analyze-section {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
  padding: 12px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 8px;
}

.btn-ai {
  display: flex;
  align-items: center;
  gap: 8px;
  background: white;
  color: #667eea;
  font-weight: 600;
  padding: 10px 20px;
  border-radius: 6px;
  white-space: nowrap;
}

.btn-ai:hover:not(:disabled) {
  background: #f0f0f0;
}

.btn-ai:disabled {
  opacity: 0.8;
  cursor: wait;
}

.analyzing-spinner {
  display: inline-block;
  width: 16px;
  height: 16px;
  border: 2px solid #667eea;
  border-top-color: transparent;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.ai-hint {
  color: white;
  font-size: 13px;
  opacity: 0.9;
}

.ai-result-hint {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 16px;
  padding: 12px;
  background: #e8f5e9;
  border-radius: 8px;
  font-size: 13px;
  color: #2e7d32;
}

.ai-tag {
  background: #4caf50;
  color: white;
  padding: 2px 8px;
  border-radius: 4px;
  font-weight: 600;
}

.upload-modal .modal-body {
  max-height: 70vh;
  overflow-y: auto;
}

@media (max-width: 768px) {
  .page-header {
    flex-direction: column;
    align-items: stretch;
  }

  .header-actions {
    justify-content: stretch;
  }

  .header-actions button {
    flex: 1;
  }

  .filter-row {
    flex-direction: column;
  }

  .filter-row input,
  .filter-row select {
    width: 100%;
  }

  .form-row {
    flex-direction: column;
  }
}
</style>
