<script setup>
// 12-week roadmap. phases: [{ label, from, to, tone }]; rows: [{ label, from, to, tone, text }]
// tone: p (prove) | s (scale) | c (compound). Weeks are 1-based and inclusive.
defineProps({ phases: Array, rows: Array, weeks: { type: Number, default: 12 } })
</script>
<template>
  <div class="g">
    <div class="r ph"><p class="lb"></p><div v-for="p in phases" :key="p.label" class="phase" :class="p.tone" :style="{ gridColumn: (p.from + 1) + '/' + (p.to + 2) }"><p>{{ p.label }}</p></div></div>
    <div class="r wk"><p class="lb">Workstream</p><p v-for="w in weeks" :key="w">W{{ w }}</p></div>
    <div class="r" v-for="r in rows" :key="r.label"><p class="lb">{{ r.label }}</p><div class="bar" :class="r.tone" :style="{ gridColumn: (r.from + 1) + '/' + (r.to + 2) }"><p>{{ r.text }}</p></div></div>
  </div>
</template>
<style scoped>
.g { display: flex; flex-direction: column; }
.r { display: grid; grid-template-columns: 330px repeat(12, 1fr); align-items: center; min-height: 34px; border-bottom: 1px solid var(--line); }
.r.ph { border-bottom: none; min-height: 30px; }
.r.wk { border-bottom: 2px solid var(--ink); }
.r.wk p { font-size: 14px; font-weight: 600; color: var(--muted); text-align: center; }
.r.wk .lb { text-align: left; }
.lb { font-size: 16px; color: var(--ink); padding-right: 12px; }
.phase { border-radius: 6px; padding: 3px 10px; margin: 0 2px; } .phase p { font-size: 14px; font-weight: 600; color: #fff; }
.bar { border-radius: 6px; height: 24px; margin: 0 2px; display: flex; align-items: center; padding: 0 8px; } .bar p { font-size: 14px; color: #fff; font-weight: 600; white-space: nowrap; }
.p { background: var(--bad-ink); } .s { background: var(--test); } .c { background: var(--good-ink); }
</style>
