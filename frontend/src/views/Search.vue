<template>
  <div>
    <h2 style="margin-top:0;">AI 통합 검색</h2>

    <!-- 검색 입력 -->
    <el-card style="margin-bottom:16px;">
      <el-form :inline="true" @submit.prevent="handleSearch">
        <el-form-item label="프로젝트" style="margin-bottom:0;">
          <el-select
            v-model="searchForm.project_id"
            placeholder="프로젝트 선택"
            clearable
            style="width:200px;"
          >
            <el-option
              v-for="p in projects"
              :key="p.id"
              :label="p.name"
              :value="p.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="검색어" style="margin-bottom:0;flex:1;">
          <el-input
            v-model="searchForm.query"
            placeholder="검색어를 입력하세요 (자연어 질문 가능)"
            clearable
            style="width:400px;"
            @keyup.enter="handleSearch"
          />
        </el-form-item>
        <el-form-item style="margin-bottom:0;">
          <el-button type="primary" native-type="button" @click="handleSearch" :loading="searching">
            <el-icon><SearchIcon /></el-icon>
            검색
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 진행 단계 표시 -->
    <el-card v-if="searching || searchCompleted" style="margin-bottom:16px;">
      <el-steps :active="currentStep" finish-status="success" align-center>
        <el-step title="질문 분석" description="검색어 의미 분석" />
        <el-step title="유사 SR 검색" description="관련 SR 탐색" />
        <el-step title="문서 검색" description="RAG 기반 문서 탐색" />
        <el-step title="AI 답변 생성" description="종합 답변 생성" />
      </el-steps>
    </el-card>

    <!-- AI 답변 카드 -->
    <el-card v-if="result?.ai_answer" style="margin-bottom:16px;">
      <template #header>
        <div style="display:flex;align-items:center;gap:8px;">
          <el-icon color="#409EFF" :size="20"><MagicStick /></el-icon>
          <strong>AI 답변</strong>
        </div>
      </template>
      <div style="white-space:pre-wrap;line-height:1.8;">{{ result.ai_answer }}</div>
    </el-card>

    <!-- 유사 SR 결과 -->
    <el-card v-if="result?.similar_srs?.length" style="margin-bottom:16px;">
      <template #header><strong>유사 SR ({{ result.similar_srs.length }}건)</strong></template>
      <el-table
        :data="result.similar_srs"
        stripe
        size="small"
        @row-click="(row) => $router.push('/srs/' + (row.sr_id || row.id))"
        style="cursor:pointer;"
      >
        <el-table-column prop="title" label="제목" min-width="250" show-overflow-tooltip />
        <el-table-column prop="project_name" label="프로젝트" width="150" />
        <el-table-column prop="status" label="상태" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="similarity" label="유사도" width="100" align="center">
          <template #default="{ row }">
            {{ row.similarity ? (row.similarity * 100).toFixed(0) + '%' : '-' }}
          </template>
        </el-table-column>
        <el-table-column label="등록일" width="160">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- RAG 문서 결과 -->
    <el-card v-if="result?.documents?.length" style="margin-bottom:16px;">
      <template #header><strong>관련 문서 ({{ result.documents.length }}건)</strong></template>
      <div
        v-for="(doc, idx) in result.documents"
        :key="idx"
        style="padding:12px;border-bottom:1px solid #ebeef5;"
      >
        <div style="font-weight:600;margin-bottom:4px;">{{ doc.doc_name || doc.original_name }}</div>
        <div style="color:#606266;font-size:13px;white-space:pre-wrap;">{{ doc.content_preview || doc.content }}</div>
        <div style="color:#909399;font-size:12px;margin-top:4px;">
          관련도: {{ doc.similarity ? (doc.similarity * 100).toFixed(0) + '%' : '-' }}
          <span v-if="doc.project_name" style="margin-left:12px;">프로젝트: {{ doc.project_name }}</span>
        </div>
      </div>
    </el-card>

    <!-- 다른 프로젝트 검색 -->
    <div
      v-if="searchCompleted && searchForm.project_id"
      style="text-align:center;margin-top:16px;"
    >
      <el-button @click="searchAllProjects">
        다른 프로젝트에서도 검색
      </el-button>
    </div>

    <!-- 결과 없음 -->
    <el-empty
      v-if="searchCompleted && !result?.ai_answer && !result?.similar_srs?.length && !result?.documents?.length"
      description="검색 결과가 없습니다."
    />
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { Search as SearchIcon, MagicStick } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { searchApi, projectApi } from '../api'
import { useProjectStore } from '../stores/project'
import { formatDate } from '../utils/format'

const projectStore = useProjectStore()
const projects = ref([])
const searching = ref(false)
const searchCompleted = ref(false)
const currentStep = ref(0)
const result = ref(null)

const searchForm = reactive({
  query: '',
  project_id: null,
})

onMounted(async () => {
  try {
    const res = await projectApi.list()
    projects.value = res.data || res || []
    searchForm.project_id = projectStore.currentProject?.id || null
  } catch { /* ignore */ }
})

async function handleSearch() {
  const q = (searchForm.query || '').trim()
  if (!q) {
    ElMessage.warning({ message: '검색어를 입력하세요.', duration: 3000 })
    return
  }

  searching.value = true
  searchCompleted.value = false
  result.value = null
  currentStep.value = 0

  try {
    // Simulate step progress
    const stepInterval = setInterval(() => {
      if (currentStep.value < 3) {
        currentStep.value++
      }
    }, 800)

    const res = await searchApi.integrated({
      query: searchForm.query,
      project_id: searchForm.project_id || undefined,
    })

    clearInterval(stepInterval)
    currentStep.value = 4
    result.value = res.data || res
    searchCompleted.value = true
  } catch {
    // handled by interceptor
  } finally {
    searching.value = false
  }
}

function searchAllProjects() {
  searchForm.project_id = null
  handleSearch()
}

function statusType(s) {
  return { '접수': '', '처리중': 'warning', '완료': 'success', '보류': 'info' }[s] || ''
}
</script>
