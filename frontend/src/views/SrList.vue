<template>
  <div>
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
      <h2 style="margin:0;">SR 목록</h2>
      <el-button type="primary" @click="$router.push(`/projects/${projectId}/srs/new`)">
        <el-icon><Plus /></el-icon>
        SR 등록
      </el-button>
    </div>

    <!-- 필터 영역 -->
    <el-card style="margin-bottom:16px;">
      <el-form :inline="true" @submit.prevent="fetchSrs">
        <el-form-item label="상태">
          <el-select v-model="filters.status" placeholder="전체" clearable style="width:120px;">
            <el-option label="접수" value="접수" />
            <el-option label="처리중" value="처리중" />
            <el-option label="완료" value="완료" />
            <el-option label="보류" value="보류" />
          </el-select>
        </el-form-item>
        <el-form-item label="우선순위">
          <el-select v-model="filters.priority" placeholder="전체" clearable style="width:120px;">
            <el-option label="긴급" value="긴급" />
            <el-option label="높음" value="높음" />
            <el-option label="보통" value="보통" />
            <el-option label="낮음" value="낮음" />
          </el-select>
        </el-form-item>
        <el-form-item label="카테고리">
          <el-select v-model="filters.category" placeholder="전체" clearable style="width:140px;">
            <el-option label="장애" value="장애" />
            <el-option label="개선요청" value="개선요청" />
            <el-option label="문의" value="문의" />
            <el-option label="데이터처리" value="데이터처리" />
            <el-option label="권한요청" value="권한요청" />
          </el-select>
        </el-form-item>
        <el-form-item label="검색어">
          <el-input
            v-model="filters.keyword"
            placeholder="제목 또는 내용"
            clearable
            style="width:220px;"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="fetchSrs">
            <el-icon><Search /></el-icon>
            검색
          </el-button>
          <el-button @click="resetFilters">초기화</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- SR 테이블 -->
    <el-card>
      <el-table
        :data="srList"
        v-loading="loading"
        stripe
        style="width:100%;"
        @row-click="(row) => $router.push(`/srs/${row.id}`)"
      >
        <el-table-column prop="title" label="제목" min-width="250" show-overflow-tooltip />
        <el-table-column prop="status" label="상태" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="priority" label="우선순위" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="priorityType(row.priority)" size="small">{{ row.priority }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="category" label="카테고리" width="120" align="center" />
        <el-table-column prop="assignee_name" label="담당자" width="120" />
        <el-table-column label="등록일" width="160">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
      </el-table>

      <!-- 페이지네이션 -->
      <div style="display:flex;justify-content:center;margin-top:16px;">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.size"
          :total="pagination.total"
          :page-sizes="[20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @current-change="fetchSrs"
          @size-change="fetchSrs"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { Plus, Search } from '@element-plus/icons-vue'
import { srApi } from '../api'
import { formatDate } from '../utils/format'

const route = useRoute()
const projectId = route.params.projectId

const loading = ref(false)
const srList = ref([])
const filters = reactive({
  status: '',
  priority: '',
  category: '',
  keyword: '',
})
const pagination = reactive({
  page: 1,
  size: 20,
  total: 0,
})

async function fetchSrs() {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.size,
    }
    if (filters.status) params.status = filters.status
    if (filters.priority) params.priority = filters.priority
    if (filters.category) params.category = filters.category
    if (filters.keyword) params.keyword = filters.keyword

    const res = await srApi.list(projectId, params)
    srList.value = res.data?.items || res.items || res.data || res || []
    pagination.total = res.data?.total || res.total || 0
  } catch {
    // handled by interceptor
  } finally {
    loading.value = false
  }
}

function resetFilters() {
  filters.status = ''
  filters.priority = ''
  filters.category = ''
  filters.keyword = ''
  pagination.page = 1
  fetchSrs()
}

function statusType(s) {
  return { '접수': '', '처리중': 'warning', '완료': 'success', '보류': 'info' }[s] || ''
}
function priorityType(p) {
  return { '긴급': 'danger', '높음': 'warning', '보통': '', '낮음': 'info' }[p] || ''
}

onMounted(() => {
  fetchSrs()
})
</script>
