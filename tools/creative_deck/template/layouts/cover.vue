<script setup>
// Cover: dark, brand bar (client left, studio right), hero slot, footer line and page number.
// Frontmatter: client, subtitle, foot (HTML), pg, logo (empty = no staged logo)
defineProps({ client: String, subtitle: String, foot: String, pg: String,
  logo: { type: String, default: '' } })
</script>
<template>
  <div class="slidev-layout cd cover">
    <div class="brandbar">
      <div class="side">
        <img v-if="logo" :src="logo" :alt="client + ' logo'" @error="($event.target.style.display='none')" />
        <div><p class="n">{{ client }}</p><p class="s">{{ subtitle }}</p></div>
      </div>
      <div class="side">
        <p class="k">Prepared by</p>
        <img src="/brand/studio-ice.png" alt="Pinaka Studio logo" />
        <div><p class="n">Pinaka <span style="color: var(--cyan)">Studio</span></p><p class="s">by Pinaka Intelligence · AI + Human</p></div>
      </div>
    </div>
    <main style="padding-top: 24px"><slot /></main>
    <footer>
      <p class="foot" v-html="foot || ''"></p>
      <span v-if="pg" class="pg">{{ pg }}</span>
    </footer>
  </div>
</template>
