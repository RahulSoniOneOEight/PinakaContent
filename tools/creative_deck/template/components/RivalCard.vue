<script setup>
// Rival card: frame, icon + brand · id, link, bullets on what it does.
defineProps({ src: String, alt: String, label: String, link: String, icon: { type: String, default: 'photo' } })
</script>
<template>
  <div class="rc">
    <div class="im"><img :src="src" :alt="alt" /></div>
    <div class="rc-head">
      <span class="ic"><i :class="`i-tabler-${icon}`" /></span>
      <p class="bn">{{ label }}</p>
    </div>
    <a v-if="link" :href="link" target="_blank">Open the ad ↗</a>
    <div class="tx"><slot /></div>
  </div>
</template>
<style scoped>
.rc { flex: 1; height: 100%; background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 10px; display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.im { height: 230px; border-radius: 8px; overflow: hidden; background: #fff; } .im img { width: 100%; height: 100%; object-fit: contain; object-position: center; }
.rc-head { display: flex; align-items: center; gap: 8px; }
.ic { width: 28px; height: 28px; flex: none; border-radius: 8px; background: var(--bad-50); color: var(--bad-ink); display: flex; align-items: center; justify-content: center; font-size: 17px; }
.bn { font-family: var(--display); font-size: 17px; font-weight: 700; color: var(--ink); }
a { font-size: 14px; }
.tx { font-size: 15px; line-height: 1.35; }
.tx :deep(ul) { margin: 4px 0 0; padding-left: 18px; display: flex; flex-direction: column; gap: 4px; }
.tx :deep(li) { font-size: 15px; line-height: 1.35; }
.tx :deep(li::marker) { color: var(--bad-ink); }
</style>
