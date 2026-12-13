<script setup>
// Annex 2 rival card: frame, brand · id, link, one line on what it does.
defineProps({ src: String, alt: String, label: String, link: String })
</script>
<template>
  <div class="rc"><div class="im"><img :src="src" :alt="alt" /></div><p class="bn">{{ label }}</p><a v-if="link" :href="link" target="_blank">Open the ad ↗</a><p class="tx"><slot /></p></div>
</template>
<style scoped>
.rc { flex: 1; background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 10px; display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.im { height: 230px; border-radius: 8px; overflow: hidden; background: #fff; } .im img { width: 100%; height: 100%; object-fit: cover; object-position: top; }
.bn { font-family: var(--display); font-size: 17px; font-weight: 700; color: var(--ink); } a { font-size: 14px; } .tx { font-size: 15px; line-height: 1.35; }
</style>
