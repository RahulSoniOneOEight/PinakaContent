<script setup>
// Dark contact band: name + role, WhatsApp, call button, QR to LinkedIn.
defineProps({ name: String, role: String, phone: String, wa: String, call: String, qr: { type: String, default: '/brand/qr.png' }, linkedin: String })
</script>
<template>
  <div class="cb">
    <div class="cl">
      <p class="cn"><b>{{ name }}</b> · {{ role }}</p>
      <div class="cr">
        <p class="ci"><span class="i-tabler-brand-whatsapp" /> WhatsApp <a :href="wa">{{ phone }}</a></p>
        <a class="btn" :href="call">Book a 30-min call ↗</a>
      </div>
    </div>
    <img class="qr" :src="qr" alt="QR code to LinkedIn" />
    <div class="qt"><p class="ce">Scan for LinkedIn</p><p>{{ linkedin }}</p></div>
  </div>
</template>
<style scoped>
.cb { display: flex; gap: 20px; align-items: center; background: var(--ink); border-radius: 10px; padding: 12px 20px; }
.cl { flex: 1; display: flex; flex-direction: column; gap: 8px; justify-content: center; }
.cn { font-size: 18px; color: var(--dark-sub); } .cn b { font-family: var(--display); font-size: 22px; color: #F7F5F1; }
.cr { display: flex; gap: 24px; align-items: center; }
.ci { font-size: 16px; color: #F7F5F1; display: flex; gap: 6px; align-items: center; } .ci span { color: var(--bad-lt); font-size: 20px; } .ci a { color: #F7F5F1; }
.btn { background: var(--bad-lt); color: var(--ink) !important; border-radius: 999px; padding: 6px 16px; font-size: 16px; font-weight: 600; }
.qr { width: 104px; height: 104px; border-radius: 8px; }
.qt { width: 200px; display: flex; flex-direction: column; gap: 2px; justify-content: center; }
.ce { font-size: 14px; letter-spacing: 0.08em; text-transform: uppercase; color: var(--dark-muted); font-weight: 600; } .qt p { font-size: 16px; color: #F7F5F1; }
</style>
