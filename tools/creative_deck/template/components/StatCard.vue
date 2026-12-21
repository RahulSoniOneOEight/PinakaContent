<script setup>
// Glance card: icon + big number, short title, evidence, link to the annex table.
defineProps({
  big: String,
  title: String,
  text: String,
  sub: String,
  read: String,
  to: [String, Number],
  label: String,
  icon: { type: String, default: 'chart-bar' },
  tone: { type: String, default: 'bad' },
})
</script>
<template>
  <div class="stat" :class="tone">
    <div class="top">
      <span class="ic"><i :class="`i-tabler-${icon}`" /></span>
      <p class="big">{{ big }}</p>
    </div>
    <h3>{{ title }}</h3>
    <p class="txt">{{ text }}</p>
    <p v-if="sub" class="sub">{{ sub }}</p>
    <p v-if="read" class="read">{{ read }}</p>
    <Link v-if="to" class="lk" :to="String(to)">{{ label }} ↗ slide {{ to }}</Link>
  </div>
</template>
<style scoped>
.stat { height: 100%; background: var(--card); border: 1px solid var(--line); border-top: 6px solid var(--bad); border-radius: 10px; padding: 16px; display: flex; flex-direction: column; gap: 10px; min-width: 0; }
.stat.good { border-top-color: var(--good); }
.top { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; }
.ic { width: 34px; height: 34px; flex: none; border-radius: 9px; background: var(--bad-50); color: var(--bad-ink); display: flex; align-items: center; justify-content: center; font-size: 20px; }
.good .ic { background: var(--good-50); color: var(--good-ink); }
.big { font-family: var(--display); font-size: 42px; font-weight: 700; color: var(--bad-ink); line-height: 1; text-align: right; }
.good .big { color: var(--good-ink); }
h3 { font-size: 19px; line-height: 1.2; }
.txt { font-size: 15px; line-height: 1.35; }
.sub { margin-top: 2px; padding-top: 8px; border-top: 1.5px dashed var(--bad); font-size: 14px; line-height: 1.3; color: var(--muted); }
.good .sub { border-top-color: var(--good); }
.read { margin-top: 2px; padding-top: 8px; border-top: 1px solid var(--line); font-size: 14px; line-height: 1.3; color: var(--muted); }
.lk { margin-top: auto; font-size: 15px; }
</style>
