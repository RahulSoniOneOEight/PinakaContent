<script setup>
// Strategic choice: plain-English choice, why (one fact), the move, and the source tab + framework.
defineProps({ title: String, why: String, move: String, source: String, to: [String, Number], park: Boolean,
  icon: { type: String, default: 'bulb' }, b1: String, b2: String,
  bullets: { type: Array, default: () => [] } })
</script>
<template>
  <div class="cc" :class="{ park }">
    <div class="head"><span class="ic"><i :class="`i-tabler-${icon}`" /></span><h3>{{ title }}</h3></div>
    <p class="why">{{ why }}</p>
    <ul v-if="bullets.length || b1 || b2" class="bullets"><li v-for="b in bullets" :key="b">{{ b }}</li><li v-if="b1">{{ b1 }}</li><li v-if="b2">{{ b2 }}</li></ul>
    <div class="mv"><p><b>Move:</b> {{ move }}</p></div>
    <p class="tg">Source: <b>{{ source }}</b><template v-if="to"> · <Link :to="String(to)">slide {{ to }}</Link></template></p>
  </div>
</template>
<style scoped>
.cc { background: var(--card); border: 1px solid var(--line); border-left: 6px solid var(--bad); border-radius: 10px; padding: 14px 16px; display: flex; flex-direction: column; gap: 8px; }
.cc.park { border-left-color: var(--muted); background: #F2EFE9; }
.head { display: flex; gap: 10px; align-items: center; }
.ic { width: 30px; height: 30px; flex: none; border-radius: 8px; background: var(--bad-50); color: var(--bad-ink); display: flex; align-items: center; justify-content: center; font-size: 17px; }
.park .ic { background: #E6E2DA; color: var(--muted); }
h3 { font-size: 20px; }
.why { font-size: 17px; font-weight: 600; }
.bullets { margin: 0; padding-left: 18px; display: flex; flex-direction: column; gap: 2px; }
.bullets li { font-size: 14px; line-height: 1.3; color: var(--ink); }
.mv { background: var(--bad-50); border-radius: 8px; padding: 6px 10px; }
.park .mv { background: #E6E2DA; }
.mv p { font-size: 16px; color: var(--ink); }
.tg { margin-top: auto; font-size: 14px; color: var(--muted); }
.tg b { color: var(--muted); }
</style>
