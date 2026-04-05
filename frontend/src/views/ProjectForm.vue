<template>
  <div>
    <div style="display:flex;align-items:center;margin-bottom:16px;">
      <el-button @click="$router.back()" text>
        <el-icon><ArrowLeft /></el-icon>
      </el-button>
      <h2 style="margin:0;">{{ isEdit ? '프로젝트 수정' : '프로젝트 생성' }}</h2>
    </div>

    <el-card v-loading="loading" style="max-width:700px;">
      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="120px"
        @submit.prevent="handleSubmit"
      >
        <el-form-item label="프로젝트 코드" prop="code">
          <el-input
            v-model="form.code"
            :disabled="isEdit"
            placeholder="예: PRJ-001"
            maxlength="20"
          />
        </el-form-item>
        <el-form-item label="프로젝트명" prop="name">
          <el-input v-model="form.name" placeholder="프로젝트명을 입력하세요" maxlength="100" />
        </el-form-item>
        <el-form-item label="설명" prop="description">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="4"
            placeholder="프로젝트 설명을 입력하세요"
          />
        </el-form-item>
        <el-form-item v-if="isEdit" label="활성 상태">
          <el-switch
            v-model="form.is_active"
            active-text="활성"
            inactive-text="비활성"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSubmit" :loading="submitting">
            {{ isEdit ? '수정' : '생성' }}
          </el-button>
          <el-button @click="$router.back()">취소</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { projectApi } from '../api'

const route = useRoute()
const router = useRouter()

const isEdit = computed(() => !!route.params.id)
const loading = ref(false)
const submitting = ref(false)
const formRef = ref(null)

const form = ref({
  code: '',
  name: '',
  description: '',
  is_active: true,
})

const rules = {
  code: [{ required: true, message: '프로젝트 코드를 입력하세요', trigger: 'blur' }],
  name: [{ required: true, message: '프로젝트명을 입력하세요', trigger: 'blur' }],
}

onMounted(async () => {
  if (isEdit.value) {
    loading.value = true
    try {
      const res = await projectApi.get(route.params.id)
      const data = res.data || res
      form.value = {
        code: data.code || '',
        name: data.name || '',
        description: data.description || '',
        is_active: data.is_active !== undefined ? data.is_active : true,
      }
    } catch {
      // handled by interceptor
    } finally {
      loading.value = false
    }
  }
})

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    if (isEdit.value) {
      await projectApi.update(route.params.id, form.value)
      ElMessage.success('프로젝트가 수정되었습니다.')
    } else {
      await projectApi.create(form.value)
      ElMessage.success('프로젝트가 생성되었습니다.')
    }
    router.push('/projects')
  } catch {
    // handled by interceptor
  } finally {
    submitting.value = false
  }
}
</script>
