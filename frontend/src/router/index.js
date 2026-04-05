import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/Login.vue'),
    meta: { public: true },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('../views/Register.vue'),
    meta: { public: true },
  },
  {
    path: '/',
    component: () => import('../views/Layout.vue'),
    children: [
      { path: '', name: 'Dashboard', component: () => import('../views/Dashboard.vue') },
      { path: 'projects', name: 'Projects', component: () => import('../views/Projects.vue') },
      { path: 'projects/new', name: 'ProjectCreate', component: () => import('../views/ProjectForm.vue') },
      { path: 'projects/:id/edit', name: 'ProjectEdit', component: () => import('../views/ProjectForm.vue') },
      { path: 'projects/:id', name: 'ProjectDetail', component: () => import('../views/ProjectDetail.vue') },
      { path: 'projects/:projectId/srs', name: 'SrList', component: () => import('../views/SrList.vue') },
      { path: 'projects/:projectId/srs/new', name: 'SrCreate', component: () => import('../views/SrForm.vue') },
      { path: 'srs/:id', name: 'SrDetail', component: () => import('../views/SrDetail.vue') },
      { path: 'srs/:id/edit', name: 'SrEdit', component: () => import('../views/SrForm.vue') },
      { path: 'search', name: 'Search', component: () => import('../views/Search.vue') },
      { path: 'projects/:projectId/docs', name: 'Documents', component: () => import('../views/Documents.vue') },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  if (!to.meta.public && !token) {
    next('/login')
  } else if (to.meta.public && token) {
    next('/')
  } else {
    next()
  }
})

export default router
