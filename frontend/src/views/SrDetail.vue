<template>
  <div v-loading="loading">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
      <div style="display:flex;align-items:center;">
        <el-button @click="$router.back()" text>
          <el-icon><ArrowLeft /></el-icon>
        </el-button>
        <h2 style="margin:0;">{{ sr.title }}</h2>
      </div>
      <div>
        <el-button type="primary" @click="$router.push(`/srs/${route.params.id}/edit`)">수정</el-button>
        <el-button type="danger" @click="handleDelete">삭제</el-button>
      </div>
    </div>

    <!-- SR 정보 섹션 -->
    <el-card style="margin-bottom:16px;">
      <template #header><strong>SR 정보</strong></template>
      <el-descriptions :column="3" border>
        <el-descriptions-item label="상태">
          <el-select
            v-model="sr.status"
            size="small"
            style="width:120px;"
            @change="handleStatusChange"
          >
            <el-option label="접수" value="접수" />
            <el-option label="처리중" value="처리중" />
            <el-option label="완료" value="완료" />
            <el-option label="보류" value="보류" />
          </el-select>
        </el-descriptions-item>
        <el-descriptions-item label="우선순위">
          <el-tag :type="priorityType(sr.priority)" size="small">{{ sr.priority }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="카테고리">
          <el-tag type="info" size="small">{{ sr.category }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="등록자">{{ sr.created_by?.name || '-' }}</el-descriptions-item>
        <el-descriptions-item label="담당자">{{ sr.assigned_to?.name || '-' }}</el-descriptions-item>
        <el-descriptions-item label="등록일">{{ formatDate(sr.created_at) }}</el-descriptions-item>
      </el-descriptions>
      <div style="margin-top:16px;padding:12px;background:#f5f7fa;border-radius:4px;white-space:pre-wrap;">{{ sr.description }}</div>
    </el-card>

    <!-- 처리 이력 타임라인 -->
    <el-card style="margin-bottom:16px;">
      <template #header>
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <strong>처리 이력</strong>
          <el-button type="primary" size="small" @click="openResolutionDialog()">
            <el-icon><Plus /></el-icon>
            처리 내역 추가
          </el-button>
        </div>
      </template>

      <div v-if="resolutions.length === 0" style="text-align:center;color:#909399;padding:24px;">
        처리 이력이 없습니다.
      </div>

      <el-timeline v-else>
        <el-timeline-item
          v-for="item in resolutions"
          :key="item.id"
          :timestamp="item.created_at"
          placement="top"
          :type="resolutionTimelineType(item.resolution_type)"
        >
          <el-card shadow="hover">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;">
              <div>
                <el-tag size="small" style="margin-bottom:8px;">{{ item.resolution_type }}</el-tag>
                <span style="margin-left:8px;color:#909399;font-size:12px;">{{ item.author_name }}</span>
              </div>
              <div>
                <el-button type="primary" link size="small" @click="openResolutionDialog(item)">수정</el-button>
                <el-button type="danger" link size="small" @click="handleDeleteResolution(item.id)">삭제</el-button>
              </div>
            </div>
            <div style="white-space:pre-wrap;margin-top:8px;">{{ item.content }}</div>
          </el-card>
        </el-timeline-item>
      </el-timeline>
    </el-card>

    <!-- 유사 SR -->
    <el-card style="margin-bottom:16px;" v-if="similarSrs.length > 0">
      <template #header><strong>유사 SR</strong></template>
      <el-row :gutter="12">
        <el-col :span="8" v-for="s in similarSrs" :key="s.sr_id">
          <el-card
            shadow="hover"
            style="cursor:pointer;margin-bottom:12px;"
            @click="$router.push('/srs/' + s.sr_id)"
          >
            <div style="font-size:14px;font-weight:600;margin-bottom:8px;" class="text-ellipsis">{{ s.title }}</div>
            <div style="display:flex;gap:6px;">
              <el-tag :type="statusType(s.status)" size="small">{{ s.status }}</el-tag>
              <el-tag type="info" size="small">유사도 {{ (s.similarity * 100).toFixed(0) }}%</el-tag>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </el-card>

    <!-- 관련 문서 -->
    <el-card v-if="relatedDocs.length > 0">
      <template #header><strong>관련 문서</strong></template>
      <el-table :data="relatedDocs" stripe size="small">
        <el-table-column prop="doc_name" label="파일명" min-width="200" show-overflow-tooltip />
        <el-table-column prop="content_preview" label="관련 내용" min-width="300" show-overflow-tooltip />
        <el-table-column prop="similarity" label="관련도" width="100" align="center">
          <template #default="{ row }">
            {{ row.similarity ? (row.similarity * 100).toFixed(0) + '%' : '-' }}
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 처리 내역 추가/수정 다이얼로그 -->
    <el-dialog
      v-model="resolutionDialogVisible"
      :title="editingResolution ? '처리 내역 수정' : '처리 내역 추가'"
      width="500px"
    >
      <el-form :model="resolutionForm" label-width="80px">
        <el-form-item label="처리 유형">
          <el-radio-group v-model="resolutionForm.resolution_type">
            <el-radio value="해결">해결</el-radio>
            <el-radio value="우회처리">우회처리</el-radio>
            <el-radio value="에스컬레이션">에스컬레이션</el-radio>
            <el-radio value="정보제공">정보제공</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="내용">
          <el-input
            v-model="resolutionForm.content"
            type="textarea"
            :rows="6"
            placeholder="처리 내용을 입력하세요"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="resolutionDialogVisible = false">취소</el-button>
        <el-button type="primary" @click="handleSaveResolution" :loading="resolutionSaving">
          {{ editingResolution ? '수정' : '추가' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, Plus } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { srApi, resolutionApi, searchApi } from '../api'
import { formatDate } from '../utils/format'

const route = useRoute()
const router = useRouter()
const srId = route.params.id

const loading = ref(false)
const sr = ref({})
const resolutions = ref([])
const similarSrs = ref([])
const relatedDocs = ref([])

// Resolution dialog
const resolutionDialogVisible = ref(false)
const editingResolution = ref(null)
const resolutionSaving = ref(false)
const resolutionForm = ref({
  resolution_type: '해결',
  content: '',
})

onMounted(async () => {
  await fetchSrDetail()
})

async function fetchSrDetail() {
  loading.value = true
  try {
    const res = await srApi.get(srId)
    const data = res.data || res
    sr.value = data
    resolutions.value = data.resolutions || []
    similarSrs.value = data.similar_srs || []
    relatedDocs.value = data.related_docs || []

    // Fetch resolutions separately if not included
    if (resolutions.value.length === 0) {
      try {
        const rRes = await resolutionApi.list(srId)
        resolutions.value = rRes.data || rRes || []
      } catch { /* ignore */ }
    }

    // Fetch similar SRs if not included
    if (similarSrs.value.length === 0 && data.title) {
      try {
        const sRes = await searchApi.similarSrs({
          project_id: data.project_id,
          title: data.title,
          description: data.description,
          exclude_sr_id: srId,
        })
        similarSrs.value = (sRes.data || sRes || []).slice(0, 6)
      } catch { /* ignore */ }
    }
  } catch {
    // handled by interceptor
  } finally {
    loading.value = false
  }
}

async function handleStatusChange(newStatus) {
  try {
    await srApi.updateStatus(srId, { status: newStatus })
    ElMessage.success(`상태가 '${newStatus}'(으)로 변경되었습니다.`)
  } catch {
    await fetchSrDetail()
  }
}

async function handleDelete() {
  try {
    await ElMessageBox.confirm('이 SR을 삭제하시겠습니까?', '삭제 확인', {
      confirmButtonText: '삭제',
      cancelButtonText: '취소',
      type: 'warning',
    })
    await srApi.delete(srId)
    ElMessage.success('SR이 삭제되었습니다.')
    router.back()
  } catch {
    // cancel or error
  }
}

function openResolutionDialog(item = null) {
  editingResolution.value = item
  resolutionForm.value = item
    ? { resolution_type: item.resolution_type, content: item.content }
    : { resolution_type: '해결', content: '' }
  resolutionDialogVisible.value = true
}

async function handleSaveResolution() {
  if (!resolutionForm.value.content?.trim()) {
    ElMessage.warning('처리 내용을 입력하세요.')
    return
  }
  resolutionSaving.value = true
  try {
    if (editingResolution.value) {
      await resolutionApi.update(editingResolution.value.id, resolutionForm.value)
      ElMessage.success('처리 내역이 수정되었습니다.')
    } else {
      await resolutionApi.create(srId, resolutionForm.value)
      ElMessage.success('처리 내역이 추가되었습니다.')
    }
    resolutionDialogVisible.value = false
    // Refresh resolutions
    const rRes = await resolutionApi.list(srId)
    resolutions.value = rRes.data || rRes || []
  } catch {
    // handled by interceptor
  } finally {
    resolutionSaving.value = false
  }
}

async function handleDeleteResolution(resolutionId) {
  try {
    await ElMessageBox.confirm('이 처리 내역을 삭제하시겠습니까?', '삭제 확인', {
      confirmButtonText: '삭제',
      cancelButtonText: '취소',
      type: 'warning',
    })
    await resolutionApi.delete(resolutionId)
    ElMessage.success('처리 내역이 삭제되었습니다.')
    resolutions.value = resolutions.value.filter((r) => r.id !== resolutionId)
  } catch {
    // cancel or error
  }
}

function statusType(s) {
  return { '접수': '', '처리중': 'warning', '완료': 'success', '보류': 'info' }[s] || ''
}
function priorityType(p) {
  return { '긴급': 'danger', '높음': 'warning', '보통': '', '낮음': 'info' }[p] || ''
}
function resolutionTimelineType(type) {
  return { '해결': 'success', '우회처리': 'warning', '에스컬레이션': 'danger', '정보제공': 'primary' }[type] || 'info'
}
</script>

<style scoped>
.text-ellipsis {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
