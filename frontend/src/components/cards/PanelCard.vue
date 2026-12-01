<template>
  <section class="panel">
    <header class="panel-head">
      <div class="panel-title">
        <span v-if="icon">{{ icon }}</span>
        <slot name="title">{{ title }}</slot>
      </div>
      <div class="panel-actions"><slot name="actions" /></div>
    </header>
    <div class="panel-body"><slot /></div>
  </section>
</template>

<script setup>
defineProps({
  title: { type: String, default: '' },
  icon: { type: String, default: '' }
})
</script>
