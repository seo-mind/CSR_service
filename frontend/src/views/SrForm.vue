<template>
  <div>
    <div style="display:flex;align-items:center;margin-bottom:16px;">
      <el-button @click="$router.back()" text>
        <el-icon><ArrowLeft /></el-icon>
      </el-button>
      <h2 style="margin:0;">{{ isEdit ? 'SR 수정' : 'SR 등록' }}</h2>
    </div>

    <el-row :gutter="16">
      <!-- 좌측: SR 입력 폼 (60%) -->
      <el-col :span="14">
        <el-card v-loading="loading">
          <el-form
            ref="formRef"
            :model="form"
            :rules="rules"
            label-width="100px"
            @submit.prevent="handleSubmit"
          >
            <el-form-item label="제목" prop="title">
              <el-input
                v-model="form.title"
                placeholder="SR 제목을 입력하세요"
                maxlength="200"
                @input="onContentChange"
              />
            </el-form-item>
            <el-form-item label="카테고리" prop="category">
              <el-select v-model="form.category" placeholder="카테고리 선택" style="width:100%;">
                <el-option label="장애" value="장애" />
                <el-option label="개선요청" value="개선요청" />
                <el-option label="문의" value="문의" />
                <el-option label="데이터처리" value="데이터처리" />
                <el-option label="권한요청" value="권한요청" />
              </el-select>
            </el-form-item>
            <el-form-item label="우선순위" prop="priority">
              <el-radio-group v-model="form.priority">
                <el-radio-button value="긴급">긴급</el-radio-button>
                <el-radio-button value="높음">높음</el-radio-button>
                <el-radio-button value="보통">보통</el-radio-button>
                <el-radio-button value="낮음">낮음</el-radio-button>
              </el-radio-group>
            </el-form-item>
            <el-form-item label="내용" prop="description">
              <el-input
                v-model="form.description"
                type="textarea"
                :rows="10"
                placeholder="SR 내용을 상세히 입력하세요 (최소 10자)"
                @input="onContentChange"
              />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="handleSubmit" :loading="submitting">
                {{ isEdit ? '수정' : '등록' }}
              </el-button>
              <el-button @click="$router.back()">취소</el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-col>

      <!-- 우측: AI 추천 사이드 패널 (40%) -->
      <el-col :span="10">
        <el-card>
          <template #header>
            <div style="display:flex;align-items:center;gap:8px;">
              <el-icon color="#409EFF"><MagicStick /></el-icon>
              <strong>AI 추천</strong>
            </div>
          </template>

          <div v-if="!recommendData && !recommendLoading" style="text-align:center;color:#909399;padding:40px 0;">
            SR 제목과 내용을 입력하면<br>AI가 관련 정보를 추천합니다.
          </div>

          <div v-loading="recommendLoading">
            <!-- 유사 SR -->
            <div v-if="recommendData?.similar_srs?.length">
              <h4 style="margin:0 0 8px;">유사 SR</h4>
              <el-card
                v-for="sr in recommendData.similar_srs"
                :key="sr.sr_id || sr.id"
                shadow="hover"
                style="margin-bottom:8px;cursor:pointer;"
                @click="$router.push(`/srs/${sr.sr_id || sr.id}`)"
              >
                <div style="font-size:13px;font-weight:600;">{{ sr.title }}</div>
                <div style="display:flex;gap:6px;margin-top:6px;">
                  <el-tag :type="statusType(sr.status)" size="small">{{ sr.status }}</el-tag>
                  <el-tag type="info" size="small">유사도 {{ (sr.similarity * 100).toFixed(0) }}%</el-tag>
                </div>
              </el-card>
            </div>

            <!-- 관련 문서 -->
            <div v-if="recommendData?.related_docs?.length" style="margin-top:16px;">
              <h4 style="margin:0 0 8px;">관련 문서</h4>
              <div
                v-for="doc in recommendData.related_docs"
                :key="doc.id"
                style="padding:8px;border-bottom:1px solid #ebeef5;font-size:13px;"
              >
                <div style="font-weight:500;">{{ doc.filename || doc.title }}</div>
                <div style="color:#909399;margin-top:4px;" v-if="doc.snippet">
                  {{ doc.snippet }}
                </div>
              </div>
            </div>

            <!-- AI 추천 내용 -->
            <div v-if="recommendData?.recommendation" style="margin-top:16px;">
              <h4 style="margin:0 0 8px;">AI 추천</h4>
              <el-alert
                type="info"
                :closable="false"
                show-icon
              >
                <div style="white-space:pre-wrap;">{{ recommendData.recommendation }}</div>
              </el-alert>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, MagicStick } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { srApi, searchApi } from '../api'

const route = useRoute()
const router = useRouter()

const isEdit = computed(() => !!route.params.id)
const projectId = computed(() => route.params.projectId || editSrProjectId.value)
const editSrProjectId = ref(null)

const loading = ref(false)
const submitting = ref(false)
const formRef = ref(null)

const form = ref({
  title: '',
  category: '',
  priority: '보통',
  description: '',
})

const rules = {
  title: [
    { required: true, message: 'SR 제목을 입력하세요', trigger: ['blur', 'change'] },
  ],
  category: [
    { required: true, message: '카테고리를 선택하세요', trigger: ['blur', 'change'] },
  ],
  priority: [
    { required: true, message: '우선순위를 선택하세요', trigger: ['blur', 'change'] },
  ],
  description: [
    { required: true, message: 'SR 내용을 입력하세요', trigger: ['blur', 'change'] },
    { min: 10, message: '내용은 최소 10자 이상 입력하세요', trigger: ['blur', 'change'] },
  ],
}

// AI 추천
const recommendData = ref(null)
const recommendLoading = ref(false)
let debounceTimer = null

function onContentChange() {
  if (debounceTimer) clearTimeout(debounceTimer)
  debounceTimer = setTimeout(() => {
    fetchRecommendation()
  }, 1500)
}

async function fetchRecommendation() {
  const title = form.value.title?.trim()
  const content = form.value.description?.trim()
  if (!title && !content) return

  recommendLoading.value = true
  try {
    const res = await searchApi.recommend({
      project_id: projectId.value,
      title,
      content,
    })
    recommendData.value = res.data || res
  } catch {
    // silent fail for recommendation
  } finally {
    recommendLoading.value = false
  }
}

onMounted(async () => {
  if (isEdit.value) {
    loading.value = true
    try {
      const res = await srApi.get(route.params.id)
      const data = res.data || res
      editSrProjectId.value = data.project_id
      form.value = {
        title: data.title || '',
        category: data.category || '',
        priority: data.priority || '보통',
        description: data.description || '',
      }
    } catch {
      // handled by interceptor
    } finally {
      loading.value = false
    }
  }
})

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    if (isEdit.value) {
      await srApi.update(route.params.id, form.value)
      ElMessage.success('SR이 수정되었습니다.')
      router.push(`/srs/${route.params.id}`)
    } else {
      const res = await srApi.create(projectId.value, form.value)
      ElMessage.success('SR이 등록되었습니다.')
      const newId = res.data?.id || res.id
      router.push(newId ? `/srs/${newId}` : `/projects/${projectId.value}/srs`)
    }
  } catch {
    // handled by interceptor
  } finally {
    submitting.value = false
  }
}

function statusType(s) {
  return { '접수': '', '처리중': 'warning', '완료': 'success', '보류': 'info' }[s] || ''
}
</script>
