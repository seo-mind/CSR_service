<template>
  <div>
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
      <h2 style="margin:0;">프로젝트 관리</h2>
      <el-button type="primary" @click="router.push('/projects/new')">
        <el-icon><Plus /></el-icon>
        프로젝트 생성
      </el-button>
    </div>

    <!-- 검색 영역 -->
    <el-card style="margin-bottom:16px;">
      <el-form :inline="true" @submit.prevent="fetchProjects">
        <el-form-item label="검색어">
          <el-input
            v-model="searchKeyword"
            placeholder="프로젝트명 또는 코드"
            clearable
            @clear="fetchProjects"
            style="width:280px;"
          />
        </el-form-item>
        <el-form-item label="상태">
          <el-select v-model="searchStatus" placeholder="전체" clearable style="width:120px;">
            <el-option label="활성" value="active" />
            <el-option label="비활성" value="inactive" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="fetchProjects">
            <el-icon><Search /></el-icon>
            검색
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 프로젝트 목록 테이블 -->
    <el-card>
      <el-table
        :data="projects"
        v-loading="loading"
        stripe
        style="width:100%;"
        @row-click="(row) => router.push(`/projects/${row.id}`)"
      >
        <el-table-column prop="code" label="프로젝트 코드" width="160" />
        <el-table-column prop="name" label="프로젝트명" min-width="200" />
        <el-table-column prop="description" label="설명" min-width="250" show-overflow-tooltip />
        <el-table-column prop="is_active" label="상태" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
              {{ row.is_active ? '활성' : '비활성' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="생성일" width="160">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="관리" width="120" align="center">
          <template #default="{ row }">
            <el-button
              type="primary"
              link
              size="small"
              @click.stop="goToEdit(row.id)"
            >
              수정
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Plus, Search } from '@element-plus/icons-vue'
import { projectApi } from '../api'
import { formatDate } from '../utils/format'

const router = useRouter()
const projects = ref([])
const loading = ref(false)
const searchKeyword = ref('')
const searchStatus = ref('')

async function fetchProjects() {
  loading.value = true
  try {
    const params = {}
    if (searchKeyword.value) params.keyword = searchKeyword.value
    if (searchStatus.value) params.status = searchStatus.value
    const res = await projectApi.list(params)
    projects.value = res.data || res || []
  } catch {
    // handled by interceptor
  } finally {
    loading.value = false
  }
}

function goToEdit(id) {
  router.push(`/projects/${id}/edit`)
}

onMounted(() => {
  fetchProjects()
})
</script>
