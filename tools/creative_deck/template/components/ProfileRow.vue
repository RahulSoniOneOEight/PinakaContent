<script setup>
// One row of an ad profile. tone g (strong/ok) | m (partial) | b (gap/risk).
defineProps({ k: String, s: String, tone: { type: String, default: 'm' } })
</script>
<template><div class="pr"><p class="k">{{ k }}</p><p class="v"><slot /></p><span class="pill" :class="'t-' + tone">{{ s }}</span></div></template>
<style scoped>
.pr { display: grid; grid-template-columns: 172px 1fr 104px; gap: 12px; align-items: center; padding: 5px 0; border-bottom: 1px solid var(--line-2); }
.k { font-size: 16px; font-weight: 600; color: var(--ink); } .v { font-size: 15px; } .pill { text-align: center; }
</style>
