<template>
  <div v-loading="loading">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
      <div style="display:flex;align-items:center;">
        <el-button @click="$router.back()" text>
          <el-icon><ArrowLeft /></el-icon>
        </el-button>
        <h2 style="margin:0;">{{ project.name }}</h2>
        <el-tag :type="project.is_active ? 'success' : 'info'" size="small" style="margin-left:12px;">
          {{ project.is_active ? '활성' : '비활성' }}
        </el-tag>
      </div>
      <div>
        <el-button type="primary" @click="$router.push(`/projects/${route.params.id}/edit`)">수정</el-button>
        <el-button type="primary" @click="$router.push(`/projects/${route.params.id}/srs`)">SR 목록</el-button>
        <el-button @click="$router.push(`/projects/${route.params.id}/docs`)">문서 관리</el-button>
      </div>
    </div>

    <!-- 프로젝트 정보 -->
    <el-card style="margin-bottom:16px;">
      <el-descriptions :column="2" border>
        <el-descriptions-item label="프로젝트 코드">{{ project.code }}</el-descriptions-item>
        <el-descriptions-item label="생성일">{{ project.created_at }}</el-descriptions-item>
        <el-descriptions-item label="설명" :span="2">{{ project.description || '-' }}</el-descriptions-item>
      </el-descriptions>
    </el-card>

    <!-- SR 현황 요약 -->
    <el-card style="margin-bottom:16px;">
      <template #header><strong>SR 현황</strong></template>
      <el-row :gutter="16">
        <el-col :span="6">
          <el-statistic title="접수" :value="srSummary.접수 || 0" :value-style="{ color: '#409EFF' }" />
        </el-col>
        <el-col :span="6">
          <el-statistic title="처리중" :value="srSummary.처리중 || 0" :value-style="{ color: '#E6A23C' }" />
        </el-col>
        <el-col :span="6">
          <el-statistic title="완료" :value="srSummary.완료 || 0" :value-style="{ color: '#67C23A' }" />
        </el-col>
        <el-col :span="6">
          <el-statistic title="보류" :value="srSummary.보류 || 0" :value-style="{ color: '#909399' }" />
        </el-col>
      </el-row>
    </el-card>

    <!-- 최근 SR 목록 -->
    <el-card style="margin-bottom:16px;">
      <template #header>
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <strong>최근 SR</strong>
          <el-button type="primary" link @click="$router.push(`/projects/${route.params.id}/srs`)">
            전체 보기
          </el-button>
        </div>
      </template>
      <el-table
        :data="recentSrs"
        stripe
        size="small"
        @row-click="(row) => $router.push(`/srs/${row.id}`)"
      >
        <el-table-column prop="title" label="제목" min-width="200" show-overflow-tooltip />
        <el-table-column prop="status" label="상태" width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="priority" label="우선순위" width="100">
          <template #default="{ row }">
            <el-tag :type="priorityType(row.priority)" size="small">{{ row.priority }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="등록일" width="160" />
      </el-table>
    </el-card>

    <!-- 문서 목록 -->
    <el-card>
      <template #header>
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <strong>문서 목록</strong>
          <el-button type="primary" link @click="$router.push(`/projects/${route.params.id}/docs`)">
            문서 관리
          </el-button>
        </div>
      </template>
      <el-table :data="documents" stripe size="small" empty-text="등록된 문서가 없습니다.">
        <el-table-column prop="filename" label="파일명" min-width="200" show-overflow-tooltip />
        <el-table-column prop="status" label="상태" width="120" align="center">
          <template #default="{ row }">
            <el-tag :type="docStatusType(row.status)" size="small">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="등록일" width="160" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ArrowLeft } from '@element-plus/icons-vue'
import { projectApi, srApi, docApi } from '../api'

const route = useRoute()
const loading = ref(false)
const project = ref({})
const srSummary = ref({})
const recentSrs = ref([])
const documents = ref([])

onMounted(async () => {
  loading.value = true
  try {
    const res = await projectApi.get(route.params.id)
    const data = res.data || res
    project.value = data
    srSummary.value = data.sr_count || data.sr_summary || {}
    recentSrs.value = data.recent_srs || []

    // Fetch SRs and docs in parallel if not included in project response
    const [srRes, docRes] = await Promise.all([
      recentSrs.value.length === 0
        ? srApi.list(route.params.id, { limit: 10 })
        : Promise.resolve(null),
      docApi.list(route.params.id),
    ])
    if (srRes) {
      recentSrs.value = (srRes.data || srRes.items || srRes || []).slice(0, 10)
    }
    documents.value = docRes.data || docRes || []
  } catch {
    // handled by interceptor
  } finally {
    loading.value = false
  }
})

function statusType(s) {
  return { '접수': '', '처리중': 'warning', '완료': 'success', '보류': 'info' }[s] || ''
}
function priorityType(p) {
  return { '긴급': 'danger', '높음': 'warning', '보통': '', '낮음': 'info' }[p] || ''
}
function docStatusType(s) {
  return { '완료': 'success', '처리중': '', '실패': 'danger' }[s] || 'info'
}
</script>
