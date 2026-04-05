<template>
  <div class="login-page">
    <el-card class="login-card" shadow="hover">
      <h2 style="text-align:center;margin-bottom:24px;">SR 운영 관리 시스템</h2>
      <el-form :model="form" :rules="rules" ref="formRef" @submit.prevent="handleLogin">
        <el-form-item prop="username">
          <el-input v-model="form.username" placeholder="아이디" prefix-icon="User" size="large" />
        </el-form-item>
        <el-form-item prop="password">
          <el-input v-model="form.password" placeholder="비밀번호" type="password" show-password prefix-icon="Lock" size="large" @keyup.enter="handleLogin" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" size="large" style="width:100%" :loading="loading" @click="handleLogin">로그인</el-button>
        </el-form-item>
      </el-form>
      <div style="text-align:center;">
        계정이 없으신가요? <router-link to="/register">회원가입</router-link>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { authApi } from '../api'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const authStore = useAuthStore()
const formRef = ref(null)
const loading = ref(false)

const form = reactive({ username: '', password: '' })
const rules = {
  username: [{ required: true, message: '아이디를 입력하세요', trigger: 'blur' }],
  password: [{ required: true, message: '비밀번호를 입력하세요', trigger: 'blur' }],
}

async function handleLogin() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    const res = await authApi.login(form)
    authStore.setAuth(res.data.access_token, res.data.user)
    ElMessage.success('로그인되었습니다')
    router.push('/')
  } catch {
    // 에러는 인터셉터에서 처리
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f0f2f5;
}
.login-card {
  width: 400px;
  padding: 20px;
}
</style>
