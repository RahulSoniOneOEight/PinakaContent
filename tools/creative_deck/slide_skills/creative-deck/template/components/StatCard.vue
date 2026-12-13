<script setup>
// Glance card: big number, short title, one-line evidence, link to the annex table.
defineProps({ big: String, title: String, text: String, to: [String, Number], label: String, tone: { type: String, default: 'bad' } })
</script>
<template>
  <div class="stat" :class="tone">
    <p class="big">{{ big }}</p>
    <h3>{{ title }}</h3>
    <p class="txt">{{ text }}</p>
    <Link v-if="to" class="lk" :to="String(to)">{{ label }} ↗ slide {{ to }}</Link>
  </div>
</template>
<style scoped>
.stat { flex: 1; background: var(--card); border: 1px solid var(--line); border-top: 6px solid var(--bad); border-radius: 10px; padding: 16px; display: flex; flex-direction: column; gap: 8px; }
.stat.good { border-top-color: var(--good); }
.big { font-family: var(--display); font-size: 44px; font-weight: 700; color: var(--bad-ink); line-height: 1; }
.good .big { color: var(--good-ink); }
h3 { font-size: 20px; line-height: 1.2; }
.txt { font-size: 16px; line-height: 1.35; }
.lk { margin-top: auto; font-size: 16px; }
</style>
