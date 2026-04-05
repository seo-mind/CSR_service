<template>
  <el-container style="min-height:100vh">
    <!-- Header -->
    <el-header class="app-header">
      <div style="display:flex;align-items:center;gap:12px;">
        <el-button class="hamburger-btn" text @click="sidebarCollapsed = !sidebarCollapsed">
          <el-icon :size="20"><Fold v-if="!sidebarCollapsed" /><Expand v-else /></el-icon>
        </el-button>
        <router-link to="/" class="app-title">SR 관리시스템</router-link>
        <el-select
          v-model="selectedProjectId"
          placeholder="프로젝트 선택"
          clearable
          class="project-select"
          @change="onProjectChange"
        >
          <el-option v-for="p in projects" :key="p.id" :label="p.name" :value="p.id" />
        </el-select>
      </div>
      <div style="display:flex;align-items:center;gap:12px;">
        <el-button @click="$router.push('/search')" :icon="Search" circle />
        <el-dropdown @command="handleUserMenu">
          <span style="cursor:pointer;color:#606266;">
            {{ authStore.user?.name || '사용자' }} <el-icon><ArrowDown /></el-icon>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="password">비밀번호 변경</el-dropdown-item>
              <el-dropdown-item divided command="logout">로그아웃</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </el-header>

    <el-container>
      <!-- Sidebar overlay (mobile) -->
      <div v-if="!sidebarCollapsed && isMobile" class="sidebar-overlay" @click="sidebarCollapsed = true" />

      <!-- Sidebar -->
      <el-aside :width="sidebarWidth" :class="['app-sidebar', { collapsed: sidebarCollapsed }]">
        <el-menu :default-active="activeMenu" router :collapse="sidebarCollapsed && !isMobile" style="border-right:none;">
          <el-menu-item index="/">
            <el-icon><DataAnalysis /></el-icon>
            <span>대시보드</span>
          </el-menu-item>
          <div @click.capture="onDisabledClick($event, !selectedProjectId)">
            <el-menu-item :index="srListPath" :disabled="!selectedProjectId">
              <el-icon><List /></el-icon>
              <span>SR 목록</span>
            </el-menu-item>
          </div>
          <div @click.capture="onDisabledClick($event, !selectedProjectId)">
            <el-menu-item :index="srCreatePath" :disabled="!selectedProjectId">
              <el-icon><EditPen /></el-icon>
              <span>SR 등록</span>
            </el-menu-item>
          </div>
          <el-menu-item index="/search">
            <el-icon><Search /></el-icon>
            <span>AI 검색</span>
          </el-menu-item>
          <div @click.capture="onDisabledClick($event, !selectedProjectId)">
            <el-menu-item :index="docsPath" :disabled="!selectedProjectId">
              <el-icon><FolderOpened /></el-icon>
              <span>문서 관리</span>
            </el-menu-item>
          </div>
          <el-divider style="margin:8px 0;" />
          <el-menu-item index="/projects">
            <el-icon><Setting /></el-icon>
            <span>프로젝트</span>
          </el-menu-item>
        </el-menu>
      </el-aside>

      <!-- Main -->
      <el-main style="background:#f5f7fa;padding:20px;">
        <router-view :key="route.fullPath" />
      </el-main>
    </el-container>
  </el-container>

  <!-- 비밀번호 변경 다이얼로그 -->
  <el-dialog v-model="passwordDialogVisible" title="비밀번호 변경" width="400px">
    <el-form :model="passwordForm" label-width="110px">
      <el-form-item label="현재 비밀번호">
        <el-input v-model="passwordForm.current_password" type="password" show-password />
      </el-form-item>
      <el-form-item label="새 비밀번호">
        <el-input v-model="passwordForm.new_password" type="password" show-password />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="passwordDialogVisible = false">취소</el-button>
      <el-button type="primary" @click="handleChangePassword" :loading="passwordSaving">변경</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Search, ArrowDown, DataAnalysis, List, EditPen,
  FolderOpened, Setting, Fold, Expand,
} from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../stores/auth'
import { useProjectStore } from '../stores/project'
import { projectApi, authApi } from '../api'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const projectStore = useProjectStore()

const projects = ref([])
const selectedProjectId = ref(projectStore.currentProject?.id || null)
const sidebarCollapsed = ref(false)
const isMobile = ref(false)

// 비밀번호 변경
const passwordDialogVisible = ref(false)
const passwordSaving = ref(false)
const passwordForm = ref({ current_password: '', new_password: '' })

const activeMenu = computed(() => route.path)
const sidebarWidth = computed(() => {
  if (isMobile.value) return sidebarCollapsed.value ? '0px' : '200px'
  return sidebarCollapsed.value ? '64px' : '200px'
})
const srListPath = computed(() => selectedProjectId.value ? `/projects/${selectedProjectId.value}/srs` : '/')
const srCreatePath = computed(() => selectedProjectId.value ? `/projects/${selectedProjectId.value}/srs/new` : '/')
const docsPath = computed(() => selectedProjectId.value ? `/projects/${selectedProjectId.value}/docs` : '/')

function checkMobile() {
  isMobile.value = window.innerWidth < 768
  if (isMobile.value) sidebarCollapsed.value = true
}

onMounted(async () => {
  checkMobile()
  window.addEventListener('resize', checkMobile)
  try {
    const res = await projectApi.list()
    projects.value = res.data || res || []
  } catch {}
})

onUnmounted(() => {
  window.removeEventListener('resize', checkMobile)
})

watch(() => route.path, () => {
  if (isMobile.value) sidebarCollapsed.value = true
})

// #22: 다른 컴포넌트(Dashboard 등)에서 projectStore 변경 시 드롭다운 동기화
watch(() => projectStore.currentProject, (newVal) => {
  selectedProjectId.value = newVal?.id || null
})

function onProjectChange(val) {
  const p = projects.value.find((x) => x.id === val)
  if (p) {
    projectStore.setProject({ id: p.id, name: p.name })
    // #19: 프로젝트 선택 시 현재 위치에 따라 적절한 페이지로 이동
    const path = route.path
    if (path.match(/^\/projects\/\d+\/srs\/new/)) {
      router.push(`/projects/${p.id}/srs/new`)
    } else if (path.match(/^\/projects\/\d+\/srs/)) {
      router.push(`/projects/${p.id}/srs`)
    } else if (path.match(/^\/projects\/\d+\/docs/)) {
      router.push(`/projects/${p.id}/docs`)
    } else if (path === '/' || path === '/search' || path === '/projects') {
      // 대시보드, AI검색, 프로젝트 관리 페이지에서는 이동 안 함 (데이터 갱신만)
    } else {
      // 기타 페이지에서는 해당 프로젝트 SR 목록으로 이동
      router.push(`/projects/${p.id}/srs`)
    }
  } else {
    projectStore.clearProject()
    // 프로젝트 해제 시 프로젝트 관련 페이지라면 대시보드로 이동
    if (route.path !== '/' && route.path !== '/projects' && route.path !== '/search') {
      router.push('/')
    }
  }
}

function onDisabledClick(e, isDisabled) {
  if (isDisabled) {
    e.preventDefault()
    e.stopPropagation()
    ElMessage.warning('프로젝트를 먼저 선택해주세요.')
  }
}

function handleUserMenu(cmd) {
  if (cmd === 'logout') {
    authStore.logout()
    projectStore.clearProject()
    router.push('/login')
  } else if (cmd === 'password') {
    passwordForm.value = { current_password: '', new_password: '' }
    passwordDialogVisible.value = true
  }
}

async function handleChangePassword() {
  if (!passwordForm.value.current_password || !passwordForm.value.new_password) {
    ElMessage.warning('비밀번호를 입력하세요.')
    return
  }
  if (passwordForm.value.new_password.length < 8) {
    ElMessage.warning('새 비밀번호는 8자 이상이어야 합니다.')
    return
  }
  passwordSaving.value = true
  try {
    await authApi.changePassword(passwordForm.value)
    ElMessage.success('비밀번호가 변경되었습니다.')
    passwordDialogVisible.value = false
  } catch {
    // handled by interceptor
  } finally {
    passwordSaving.value = false
  }
}
</script>

<style scoped>
.app-header {
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  z-index: 100;
}
.app-title {
  text-decoration: none;
  font-size: 18px;
  font-weight: bold;
  color: #303133;
  white-space: nowrap;
}
.project-select { width: 200px; }
.app-sidebar {
  background: #fff;
  border-right: 1px solid #e4e7ed;
  transition: width 0.3s;
  overflow: hidden;
}
.sidebar-overlay {
  position: fixed;
  top: 60px;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0,0,0,0.3);
  z-index: 98;
}
@media (max-width: 768px) {
  .app-title { font-size: 15px; }
  .project-select { width: 140px; }
  .app-sidebar {
    position: fixed;
    top: 60px;
    left: 0;
    bottom: 0;
    z-index: 99;
    box-shadow: 2px 0 8px rgba(0,0,0,0.15);
  }
  .app-sidebar.collapsed { width: 0 !important; }
}
</style>
