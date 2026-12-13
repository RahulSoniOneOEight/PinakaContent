<script setup>
// Main slide: eyebrow + title header, body slot, footer with source line, page number and studio logo.
// Frontmatter: eyebrow, title, foot (HTML allowed), pg ("2 / 7"; main slides only)
defineProps({ eyebrow: String, title: String, foot: String, pg: String })
</script>
<template>
  <div class="slidev-layout cd">
    <header>
      <p class="eyebrow">{{ eyebrow }}</p>
      <h2>{{ $frontmatter.title }}</h2>
    </header>
    <main><slot /></main>
    <footer>
      <p class="foot" v-html="foot || ''"></p>
      <span v-if="pg" class="pg">{{ pg }}</span>
      <img src="/brand/studio-ocean.png" alt="Pinaka Studio logo" />
    </footer>
  </div>
</template>
