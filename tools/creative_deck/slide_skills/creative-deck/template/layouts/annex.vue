<script setup>
// Annex slide: same frame on the darker paper, no page number, optional back link.
// Frontmatter: eyebrow, title, foot (HTML), back (slide number to return to)
defineProps({ eyebrow: String, title: String, foot: String, back: [String, Number] })
</script>
<template>
  <div class="slidev-layout cd annex">
    <header>
      <div class="top"><p class="eyebrow">{{ eyebrow }}</p><Link v-if="back" class="back" :to="String(back)">← Back to slide {{ back }}</Link></div>
      <h2>{{ $frontmatter.title }}</h2>
    </header>
    <main><slot /></main>
    <footer>
      <p class="foot" v-html="foot || ''"></p>
      <img src="/brand/studio-ocean.png" alt="Pinaka Studio logo" />
    </footer>
  </div>
</template>
