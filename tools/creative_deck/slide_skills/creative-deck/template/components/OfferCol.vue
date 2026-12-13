<script setup>
// Offer column. tone a (in the pack) | b (on request). items: [{ icon, w, e }] — icon is a tabler name, e.g. 'database'.
defineProps({ tone: String, icon: String, title: String, sub: String, items: { type: Array, default: () => [] } })
</script>
<template>
  <div class="oc" :class="'tone-' + tone">
    <div class="otop"><div class="ob"><div :class="'i-tabler-' + icon" /></div><div><h3>{{ title }}</h3><p>{{ sub }}</p></div></div>
    <div class="it" v-for="i in items" :key="i.w"><div class="ii"><div :class="'i-tabler-' + i.icon" /></div><div><p class="w">{{ i.w }}</p><p class="e">{{ i.e }}</p></div></div>
  </div>
</template>
<style scoped>
.oc { flex: 1; background: var(--card); border: 1px solid var(--line); border-top: 6px solid var(--good); border-radius: 10px; padding: 14px 18px; display: flex; flex-direction: column; gap: 8px; }
.oc.tone-b { border-top-color: var(--bad); }
.otop { display: flex; gap: 12px; align-items: center; padding-bottom: 4px; }
.ob { width: 40px; height: 40px; border-radius: 10px; background: var(--good); color: #fff; display: flex; align-items: center; justify-content: center; font-size: 22px; }
.tone-b .ob { background: var(--bad); }
h3 { font-size: 20px; } .otop p { font-size: 14px; color: var(--muted); }
.it { display: flex; gap: 10px; align-items: center; padding-top: 6px; border-top: 1px solid var(--line); }
.ii { width: 30px; height: 30px; flex: none; border-radius: 8px; background: var(--good-50); color: var(--good-ink); display: flex; align-items: center; justify-content: center; font-size: 18px; }
.tone-b .ii { background: var(--bad-50); color: var(--bad-ink); }
.w { font-size: 16px; font-weight: 600; color: var(--ink); } .e { font-size: 14px; color: var(--muted); }
</style>
