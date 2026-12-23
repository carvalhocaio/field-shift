<script setup lang="ts">
import AppHeader from "~/components/AppHeader.vue";
</script>

<template>
  <div class="min-h-screen bg-bg text-ink">
    <AppHeader />
    <slot />
  </div>
</template>
