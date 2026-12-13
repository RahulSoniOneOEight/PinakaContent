<script setup>
// Strategic choice: plain-English choice, why (one fact), the move, and the source tab + framework.
defineProps({ title: String, why: String, move: String, source: String, to: [String, Number], park: Boolean })
</script>
<template>
  <div class="cc" :class="{ park }">
    <h3>{{ title }}</h3>
    <p class="why">{{ why }}</p>
    <div class="mv"><p><b>Move:</b> {{ move }}</p></div>
    <p class="tg">Source: <b>{{ source }}</b><template v-if="to"> · <Link :to="String(to)">slide {{ to }}</Link></template></p>
  </div>
</template>
<style scoped>
.cc { background: var(--card); border: 1px solid var(--line); border-left: 6px solid var(--bad); border-radius: 10px; padding: 14px 16px; display: flex; flex-direction: column; gap: 8px; }
.cc.park { border-left-color: var(--muted); background: #F2EFE9; }
h3 { font-size: 20px; }
.why { font-size: 16px; }
.mv { background: var(--bad-50); border-radius: 8px; padding: 6px 10px; }
.park .mv { background: #E6E2DA; }
.mv p { font-size: 16px; color: var(--ink); }
.tg { margin-top: auto; font-size: 14px; color: var(--muted); }
.tg b { color: var(--muted); }
</style>
