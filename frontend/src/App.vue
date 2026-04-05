<template>
  <router-view />
</template>

<style>
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}

/*
 * Fix: Element Plus ElMessage CSS transition bug
 * Vue Transition applies enter-from + leave-from + leave-active simultaneously,
 * so the enter animation never progresses (opacity stays 0).
 *
 * Solution: Force message visibility during its lifetime.
 * Only hide during leave-to (fade out before removal).
 */
.el-message {
  opacity: 1 !important;
  transform: translateX(-50%) !important;
}
.el-message-fade-leave-active {
  transition: opacity 0.3s ease !important;
}
.el-message-fade-leave-to {
  opacity: 0 !important;
}

/* Fix: el-form validation error messages may be hidden */
.el-form-item__error {
  display: block !important;
  opacity: 1 !important;
  visibility: visible !important;
}
</style>
