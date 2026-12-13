<script setup>
// Ad image with numbered pins. pins: [{ n, x, y, good }] — x, y in % of the image box.
defineProps({ src: String, alt: String, w: { type: Number, default: 220 }, h: { type: Number, default: 440 }, pins: { type: Array, default: () => [] } })
</script>
<template>
  <div class="aa" :style="{ width: w + 'px', height: h + 'px' }">
    <img :src="src" :alt="alt" />
    <div v-for="p in pins" :key="p.n" class="pin" :class="{ good: p.good }" :style="{ left: p.x + '%', top: p.y + '%' }"><span>{{ p.n }}</span></div>
  </div>
</template>
<style scoped>
.aa { position: relative; flex: none; border-radius: 10px; overflow: hidden; border: 1px solid var(--line-2); background: #fff; }
.aa img { width: 100%; height: 100%; object-fit: contain; }
.pin { position: absolute; width: 28px; height: 28px; margin: -14px 0 0 -14px; border-radius: 999px; background: var(--bad-ink); border: 2px solid #fff; display: flex; align-items: center; justify-content: center; }
.pin.good { background: var(--good); }
.pin span { font-size: 15px; font-weight: 700; color: #fff; }
</style>
