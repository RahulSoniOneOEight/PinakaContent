<script setup>
// One box of the 2x2: tone dd (double down) | fx (fix) | ts (test) | st (stop).
// items: [{ w: 'what', e: 'evidence' }]
defineProps({ tone: String, icon: String, title: String, sub: String, items: { type: Array, default: () => [] },
  lock: String })
const icons = { dd: 'i-tabler-star', fx: 'i-tabler-tool', ts: 'i-tabler-flask', st: 'i-tabler-hand-stop' }
</script>
<template>
  <div class="q" :class="tone">
    <div class="qband"><div class="ic"><div :class="icons[tone]" /></div><div><h3>{{ title }}</h3><p>{{ sub }}</p></div></div>
    <div class="it" v-for="i in items" :key="i.w"><div class="dot" :class="icons[tone]" /><p class="w">{{ i.w }}</p><p class="e">{{ i.e }}</p></div>
    <div v-if="!items.length" class="lock"><div class="dot" :class="icons[tone]" /><p>{{ lock || 'Locked — needs more data or a discussion before anything is added here.' }}</p></div>
  </div>
</template>
<style scoped>
.q { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 12px 16px; display: flex; flex-direction: column; gap: 6px; }
.qband { display: flex; gap: 12px; align-items: center; padding-bottom: 6px; }
.ic { width: 36px; height: 36px; border-radius: 8px; display: flex; align-items: center; justify-content: center; font-size: 22px; color: #fff; }
.dd .ic { background: var(--good); } .fx .ic { background: var(--bad-ink); } .ts .ic { background: var(--test); } .st .ic { background: var(--ink); }
h3 { font-size: 20px; } .qband p { font-size: 14px; color: var(--muted); }
.it { display: grid; grid-template-columns: 22px 1fr auto; gap: 8px; align-items: center; padding-top: 6px; border-top: 1px solid var(--line); }
.dot { font-size: 18px; } .dd .dot { color: var(--good); } .fx .dot { color: var(--bad-ink); } .ts .dot { color: var(--test); } .st .dot { color: var(--ink); }
.w { font-size: 16px; font-weight: 600; color: var(--ink); } .e { font-size: 14px; color: var(--muted); text-align: right; }
.lock { display: flex; gap: 8px; align-items: center; padding-top: 6px; color: var(--muted); font-size: 14px; font-style: italic; }
</style>
