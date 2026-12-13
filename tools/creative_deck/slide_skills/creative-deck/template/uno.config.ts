import { defineConfig } from 'unocss'

// Icons used by components through dynamic class names must be listed here,
// or UnoCSS will not generate them. Add a name before using it in a slide.
export default defineConfig({
  safelist: [
    'database', 'book', 'chart-bar', 'tool', 'link', 'bulb', 'search', 'bolt', 'key', 'send',
    'presentation', 'message-circle', 'star', 'flask', 'hand-stop', 'brand-whatsapp', 'calendar',
    'users', 'target', 'shield-check', 'shopping-cart', 'eye', 'clock', 'sparkles', 'map-pin',
  ].map(n => `i-tabler-${n}`),
})
