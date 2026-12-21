<script setup>
// Numbered annotation that matches a pin on AnnotatedAd.
defineProps({ n: [String, Number], title: String, sub: String, good: Boolean })
</script>
<template>
  <div class="note">
    <div class="badge" :class="{ good }"><span>{{ n }}</span></div>
    <div class="nb"><h3>{{ title }}</h3><p><slot /></p><p v-if="sub" class="sub">{{ sub }}</p></div>
  </div>
</template>
<style scoped>
.note { display: flex; gap: 14px; align-items: flex-start; }
.badge { width: 30px; height: 30px; flex: none; border-radius: 999px; background: var(--bad-ink); display: flex; align-items: center; justify-content: center; }
.badge.good { background: var(--good); }
.badge span { font-size: 15px; font-weight: 700; color: #fff; }
.nb { display: flex; flex-direction: column; gap: 2px; }
h3 { font-size: 19px; }
p { font-size: 16px; }
.sub { font-size: 14px; color: var(--muted); }
</style>
