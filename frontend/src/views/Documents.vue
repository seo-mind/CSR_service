<template>
  <div>
    <div style="display:flex;align-items:center;margin-bottom:16px;">
      <el-button @click="$router.back()" text>
        <el-icon><ArrowLeft /></el-icon>
      </el-button>
      <h2 style="margin:0;">문서 관리</h2>
    </div>

    <!-- 파일 업로드 영역 -->
    <el-card style="margin-bottom:16px;">
      <el-upload
        ref="uploadRef"
        drag
        multiple
        :auto-upload="false"
        :file-list="fileList"
        :on-change="handleFileChange"
        :on-remove="handleFileRemove"
        accept=".pdf,.doc,.docx,.txt,.md,.hwp,.xlsx,.xls,.pptx,.ppt"
      >
        <el-icon :size="48" color="#909399"><UploadFilled /></el-icon>
        <div style="margin-top:8px;">파일을 여기에 끌어다 놓거나 <em>클릭하여 선택</em>하세요</div>
        <template #tip>
          <div style="color:#909399;font-size:12px;margin-top:8px;">
            지원 형식: PDF, DOC, DOCX, TXT, MD, HWP, XLSX, XLS, PPTX, PPT
          </div>
        </template>
      </el-upload>
      <div style="text-align:right;margin-top:12px;" v-if="fileList.length > 0">
        <el-button type="primary" @click="handleUpload" :loading="uploading">
          <el-icon><Upload /></el-icon>
          {{ fileList.length }}개 파일 업로드
        </el-button>
      </div>
    </el-card>

    <!-- 문서 목록 -->
    <el-card>
      <template #header><strong>문서 목록</strong></template>
      <el-table :data="documents" v-loading="loading" stripe style="width:100%;">
        <el-table-column prop="filename" label="파일명" min-width="250" show-overflow-tooltip />
        <el-table-column prop="status" label="처리 상태" width="120" align="center">
          <template #default="{ row }">
            <el-tag :type="docStatusType(row.status)" size="small">
              <el-icon v-if="row.status === '완료'" style="margin-right:4px;color:#67C23A;"><CircleCheck /></el-icon>
              <el-icon v-else-if="row.status === '처리중'" style="margin-right:4px;color:#409EFF;"><Loading /></el-icon>
              <el-icon v-else-if="row.status === '실패'" style="margin-right:4px;color:#F56C6C;"><CircleClose /></el-icon>
              {{ row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="file_size" label="크기" width="100" align="center">
          <template #default="{ row }">
            {{ formatSize(row.file_size) }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="등록일" width="160" />
        <el-table-column label="관리" width="180" align="center">
          <template #default="{ row }">
            <el-button
              v-if="row.status === '실패'"
              type="warning"
              link
              size="small"
              @click="handleReprocess(row.id)"
            >
              재처리
            </el-button>
            <el-button
              type="danger"
              link
              size="small"
              @click="handleDeleteDoc(row.id)"
            >
              삭제
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ArrowLeft, UploadFilled, Upload, CircleCheck, Loading, CircleClose } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { docApi } from '../api'

const route = useRoute()
const projectId = route.params.projectId

const loading = ref(false)
const uploading = ref(false)
const documents = ref([])
const fileList = ref([])
const uploadRef = ref(null)

onMounted(() => {
  fetchDocuments()
})

async function fetchDocuments() {
  loading.value = true
  try {
    const res = await docApi.list(projectId)
    documents.value = res.data || res || []
  } catch {
    // handled by interceptor
  } finally {
    loading.value = false
  }
}

function handleFileChange(file, newFileList) {
  fileList.value = newFileList
}

function handleFileRemove(file, newFileList) {
  fileList.value = newFileList
}

async function handleUpload() {
  if (fileList.value.length === 0) return

  uploading.value = true
  try {
    for (const file of fileList.value) {
      const formData = new FormData()
      formData.append('file', file.raw)
      await docApi.upload(projectId, formData)
    }
    ElMessage.success(`${fileList.value.length}개 파일이 업로드되었습니다.`)
    fileList.value = []
    uploadRef.value?.clearFiles()
    await fetchDocuments()
  } catch {
    // handled by interceptor
  } finally {
    uploading.value = false
  }
}

async function handleDeleteDoc(docId) {
  try {
    await ElMessageBox.confirm('이 문서를 삭제하시겠습니까?', '삭제 확인', {
      confirmButtonText: '삭제',
      cancelButtonText: '취소',
      type: 'warning',
    })
    await docApi.delete(docId)
    ElMessage.success('문서가 삭제되었습니다.')
    documents.value = documents.value.filter((d) => d.id !== docId)
  } catch {
    // cancel or error
  }
}

async function handleReprocess(docId) {
  try {
    await docApi.reprocess(docId)
    ElMessage.success('문서 재처리가 시작되었습니다.')
    await fetchDocuments()
  } catch {
    // handled by interceptor
  }
}

function docStatusType(s) {
  return { '완료': 'success', '처리중': '', '실패': 'danger' }[s] || 'info'
}

function formatSize(bytes) {
  if (!bytes) return '-'
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}
</script>
