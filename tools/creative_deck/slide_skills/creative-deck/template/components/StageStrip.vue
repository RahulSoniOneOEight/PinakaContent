<script setup>
// Six stage scores in a row. scores: { Stop: 0.5, Get: 0.86, ... } (0–1 or null). Shaded when under `low`.
defineProps({ scores: Object, low: { type: Number, default: 0.6 } })
const pct = v => (v === null || v === undefined) ? '–' : Math.round(v * 100) + '%'
</script>
<template>
  <div class="ss"><div v-for="(v, k) in scores" :key="k" class="c" :class="{ lo: v !== null && v < low }"><p>{{ k }}</p><p class="v">{{ pct(v) }}</p></div></div>
</template>
<style scoped>
.ss { display: grid; grid-template-columns: repeat(6, 1fr); gap: 4px; }
.c { background: var(--card); border: 1px solid var(--line); border-radius: 6px; padding: 4px 0; text-align: center; }
.c p { font-size: 14px; color: var(--muted); } .c .v { font-size: 16px; font-weight: 600; color: var(--ink); }
.c.lo { background: var(--bad-50); border-color: #F1C4AA; } .c.lo .v { color: #8E3507; }
</style>
