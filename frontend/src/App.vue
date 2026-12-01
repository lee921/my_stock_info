<template>
  <div class="app-shell">
    <TopBar />
    <div class="main">
      <SideNav />
      <main class="content">
        <RouterView />
      </main>
    </div>
  </div>
</template>

<script setup>
import TopBar from './components/layout/TopBar.vue'
import SideNav from './components/layout/SideNav.vue'
</script>
