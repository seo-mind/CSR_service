import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useProjectStore = defineStore('project', () => {
  const currentProject = ref(JSON.parse(localStorage.getItem('currentProject') || 'null'))

  function setProject(project) {
    currentProject.value = project
    localStorage.setItem('currentProject', JSON.stringify(project))
  }

  function clearProject() {
    currentProject.value = null
    localStorage.removeItem('currentProject')
  }

  return { currentProject, setProject, clearProject }
})
