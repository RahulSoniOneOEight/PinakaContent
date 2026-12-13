<script setup>
// Annex 1 card: ad image, id + format, link, stage strip, keep / fix lines.
defineProps({ src: String, alt: String, title: String, link: String, scores: Object, fit: { type: String, default: 'cover' }, keep: { type: Array, default: () => [] }, fix: { type: Array, default: () => [] } })
</script>
<template>
  <div class="ac">
    <div class="im"><img :src="src" :alt="alt" :style="{ objectFit: fit }" /></div>
    <div class="hd"><h3>{{ title }}</h3><a v-if="link" :href="link" target="_blank">Open the ad ↗</a></div>
    <StageStrip :scores="scores" />
    <p class="nt" v-for="k in keep" :key="k"><b class="g">Keep:</b> {{ k }}</p>
    <p class="nt" v-for="f in fix" :key="f"><b class="f">Fix:</b> {{ f }}</p>
  </div>
</template>
<style scoped>
.ac { flex: 1; background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 12px; display: flex; flex-direction: column; gap: 8px; min-width: 0; }
.im { height: 190px; border-radius: 8px; overflow: hidden; background: #fff; border: 1px solid var(--line); } .im img { width: 100%; height: 100%; object-fit: cover; }
.hd { display: flex; justify-content: space-between; align-items: baseline; } h3 { font-size: 18px; } .hd a { font-size: 14px; }
.nt { font-size: 15px; } .g { color: var(--good-ink); } .f { color: var(--bad-ink); }
</style>
