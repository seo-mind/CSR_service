<template>
  <div class="login-page">
    <el-card class="login-card" shadow="hover">
      <h2 style="text-align:center;margin-bottom:24px;">회원가입</h2>
      <el-form :model="form" :rules="rules" ref="formRef" @submit.prevent="handleRegister">
        <el-form-item prop="username">
          <el-input v-model="form.username" placeholder="아이디 (4~50자, 영문/숫자)" prefix-icon="User" size="large" />
        </el-form-item>
        <el-form-item prop="name">
          <el-input v-model="form.name" placeholder="이름" prefix-icon="UserFilled" size="large" />
        </el-form-item>
        <el-form-item prop="password">
          <el-input v-model="form.password" placeholder="비밀번호 (8자 이상)" type="password" show-password prefix-icon="Lock" size="large" />
        </el-form-item>
        <el-form-item prop="passwordConfirm">
          <el-input v-model="form.passwordConfirm" placeholder="비밀번호 확인" type="password" show-password prefix-icon="Lock" size="large" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" size="large" style="width:100%" :loading="loading" @click="handleRegister">가입하기</el-button>
        </el-form-item>
      </el-form>
      <div style="text-align:center;">
        이미 계정이 있으신가요? <router-link to="/login">로그인</router-link>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { authApi } from '../api'

const router = useRouter()
const formRef = ref(null)
const loading = ref(false)

const form = reactive({ username: '', name: '', password: '', passwordConfirm: '' })
const rules = {
  username: [{ required: true, message: '아이디를 입력하세요', trigger: 'blur' }],
  name: [{ required: true, message: '이름을 입력하세요', trigger: 'blur' }],
  password: [{ required: true, message: '비밀번호를 입력하세요', trigger: 'blur' }, { min: 8, message: '8자 이상 입력하세요', trigger: 'blur' }],
  passwordConfirm: [
    { required: true, message: '비밀번호 확인을 입력하세요', trigger: 'blur' },
    { validator: (_, v, cb) => v === form.password ? cb() : cb(new Error('비밀번호가 일치하지 않습니다')), trigger: 'blur' },
  ],
}

async function handleRegister() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    await authApi.register({ username: form.username, password: form.password, name: form.name })
    ElMessage.success('회원가입이 완료되었습니다')
    router.push('/login')
  } catch {} finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page { min-height: 100vh; display: flex; align-items: center; justify-content: center; background: #f0f2f5; }
.login-card { width: 400px; padding: 20px; }
</style>
