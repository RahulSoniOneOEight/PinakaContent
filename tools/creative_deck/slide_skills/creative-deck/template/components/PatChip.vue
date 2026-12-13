<script setup>
// Pattern chip: bold count + what it means.
defineProps({ n: String })
</script>
<template><div class="pc"><p><b>{{ n }}</b> <slot /></p></div></template>
<style scoped>
.pc { flex: 1; background: var(--ink); border-radius: 8px; padding: 8px 12px; display: flex; align-items: center; } .pc p { font-size: 15px; color: var(--dark-sub); } .pc b { color: var(--bad-lt); font-size: 17px; }
</style>
