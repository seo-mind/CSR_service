<template>
  <div>
    <h2 style="margin-top:0;">대시보드</h2>

    <!-- 프로젝트 현황 카드 -->
    <el-row :gutter="16" style="margin-bottom:24px;">
      <el-col :span="8" v-for="p in summaryData" :key="p.project_id">
        <el-card
          shadow="hover"
          style="cursor:pointer;"
          :class="{ 'selected-project-card': selectedProjectId && selectedProjectId === p.project_id }"
          @click="onCardClick(p)"
        >
          <template #header>
            <div style="display:flex;align-items:center;justify-content:space-between;">
              <strong>{{ p.project_name }}</strong>
              <el-tag v-if="selectedProjectId === p.project_id" type="primary" size="small" effect="dark">선택됨</el-tag>
            </div>
          </template>
          <el-row :gutter="8">
            <el-col :span="6"><el-statistic title="접수" :value="p.sr_count.접수 || 0" :value-style="{color:'#409EFF',fontWeight:'bold'}" /></el-col>
            <el-col :span="6"><el-statistic title="처리중" :value="p.sr_count.처리중 || 0" :value-style="{color:'#E6A23C',fontWeight:'bold'}" /></el-col>
            <el-col :span="6"><el-statistic title="완료" :value="p.sr_count.완료 || 0" :value-style="{color:'#67C23A',fontWeight:'bold'}" /></el-col>
            <el-col :span="6"><el-statistic title="보류" :value="p.sr_count.보류 || 0" :value-style="{color:'#909399',fontWeight:'bold'}" /></el-col>
          </el-row>
          <div style="margin-top:12px;color:#909399;font-size:13px;">문서 {{ p.doc_count }}건</div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" style="cursor:pointer;display:flex;align-items:center;justify-content:center;min-height:160px;border:2px dashed #dcdfe6;" @click="$router.push('/projects/new')">
          <el-icon :size="40" color="#909399"><Plus /></el-icon>
          <div style="color:#909399;margin-top:8px;">프로젝트 추가</div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 최근 등록 SR -->
    <el-card style="margin-bottom:16px;">
      <template #header>
        <strong>최근 등록 SR</strong>
        <el-tag v-if="selectedProjectId" size="small" style="margin-left:8px;">{{ projectStore.currentProject?.name }}</el-tag>
      </template>
      <el-table :data="recentCreated" stripe size="small" @row-click="(row) => $router.push(`/srs/${row.id}`)">
        <el-table-column prop="project_name" label="프로젝트" width="160" />
        <el-table-column prop="title" label="제목" />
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
        <el-table-column label="등록일" width="160">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 최근 처리 완료 SR -->
    <el-card>
      <template #header>
        <strong>최근 처리 완료 SR</strong>
        <el-tag v-if="selectedProjectId" size="small" style="margin-left:8px;">{{ projectStore.currentProject?.name }}</el-tag>
      </template>
      <el-table :data="recentResolved" stripe size="small" @row-click="(row) => $router.push(`/srs/${row.id}`)">
        <el-table-column prop="project_name" label="프로젝트" width="160" />
        <el-table-column prop="title" label="제목" />
        <el-table-column prop="resolution_type" label="처리유형" width="120" />
        <el-table-column label="처리일" width="160">
          <template #default="{ row }">{{ formatDate(row.resolved_at) }}</template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Plus } from '@element-plus/icons-vue'
import { useProjectStore } from '../stores/project'
import { dashboardApi } from '../api'
import { formatDate } from '../utils/format'

const router = useRouter()
const projectStore = useProjectStore()

const summaryData = ref([])
const allRecentCreated = ref([])
const allRecentResolved = ref([])

const selectedProjectId = computed(() => projectStore.currentProject?.id || null)

// #20: 선택된 프로젝트 기준으로 최근 SR 필터링
const recentCreated = computed(() => {
  if (!selectedProjectId.value) return allRecentCreated.value
  return allRecentCreated.value.filter(sr => sr.project_id === selectedProjectId.value)
})
const recentResolved = computed(() => {
  if (!selectedProjectId.value) return allRecentResolved.value
  return allRecentResolved.value.filter(sr => sr.project_id === selectedProjectId.value)
})

async function fetchDashboard() {
  try {
    const params = {}
    if (selectedProjectId.value) params.project_id = selectedProjectId.value
    const [summary, recent] = await Promise.all([
      dashboardApi.summary(),
      dashboardApi.recentSrs(params),
    ])
    summaryData.value = summary.data || []
    allRecentCreated.value = recent.data?.recent_created || []
    allRecentResolved.value = recent.data?.recent_resolved || []
  } catch {}
}

onMounted(() => {
  fetchDashboard()
})

// #20: 프로젝트 변경 시 대시보드 데이터 갱신
watch(selectedProjectId, () => {
  fetchDashboard()
})

function onCardClick(p) {
  // 카드 클릭 시 프로젝트 선택 + SR 목록 이동
  projectStore.setProject({ id: p.project_id, name: p.project_name })
  router.push(`/projects/${p.project_id}/srs`)
}

function statusType(s) {
  return { '접수': '', '처리중': 'warning', '완료': 'success', '보류': 'info' }[s] || ''
}
function priorityType(p) {
  return { '긴급': 'danger', '높음': 'warning', '보통': '', '낮음': 'info' }[p] || ''
}
</script>

<style scoped>
.selected-project-card {
  border: 2px solid #409EFF !important;
  box-shadow: 0 2px 12px rgba(64, 158, 255, 0.2) !important;
}
</style>
