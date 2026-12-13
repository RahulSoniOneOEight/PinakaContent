<script setup>
// Works / Fix or gap / Lesson boxes under an ad profile.
defineProps({ works: String, fix: String, lesson: String })
</script>
<template>
  <div class="tr"><div class="tb"><p class="h">Works</p><p>{{ works }}</p></div><div class="tb"><p class="h">Fix or gap</p><p>{{ fix }}</p></div><div class="tb l"><p class="h">Lesson</p><p>{{ lesson }}</p></div></div>
</template>
<style scoped>
.tr { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 10px; }
.tb { background: var(--card); border: 1px solid var(--line); border-radius: 8px; padding: 8px 12px; } .tb.l { background: var(--ink); border-color: var(--ink); }
.h { font-size: 14px; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; color: var(--muted); } .l .h { color: var(--bad-lt); }
.tb p { font-size: 15px; } .l p { color: #F7F5F1; }
</style>
