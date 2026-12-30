// Tailwind config of the starter page, read two ways.
//
// Production, the default: compile once, link the result last in <head>.
//   cd assets && npx -y tailwindcss@3.4.17 -c tailwind.config.js -o starter-page.css --minify
// The content globs cover the starter, the components and the snippets, so
// any of them copied beside it is already styled. Rebuild after adding a class.
//
// Prototype only: replace the starter-page.css <link> with
//   <script src="https://cdn.tailwindcss.com"></script>
//   <script src="./tailwind.config.js"></script>
// The Play CDN compiles in the browser on every visit; on a slow phone it held
// first paint near 7 s where the compiled sheet paints in under half a second.
//
// Type: Roboto at two weights (font-normal 400, font-bold 700) and three
// sizes (text-[13px] notes, text-[17px] body and headings, text-4xl the
// page title or one key figure). Hierarchy comes from weight and space.
//
// Contrast: every `ink` tone carries text at 4.5:1 or more. White on
// brand blue #0088FF is 3.52:1, so a filled button uses blue.ink #0073E9
// (4.54:1, the deraison.ai button blue). label.secondary is 75 % opaque,
// since the platform's 60 % gives 3.3:1 on surface.secondary. label.tertiary
// draws rules, tracks and icons, never text.
const config = {
  content: {
    relative: true,
    files: ['./starter-page.html', './components/**/*.html', './snippets/**/*.html'],
  },
  darkMode: ['class', '[data-color-scheme="dark"]'],
  theme: {
    extend: {
      fontFamily: {
        sans:  ['Roboto', 'sans-serif'],
        serif: ['Roboto Serif', 'serif'],
        mono:  ['Roboto Mono', 'ui-monospace', 'monospace'],
      },
      colors: {
        brand: {
          blue:      { DEFAULT: '#0088FF', dark: '#0091FF', light: '#CCE7FF', ink: '#0073E9' },
          red:       { DEFAULT: '#FF383C', dark: '#FF4245', light: '#FFD7D8', ink: '#E00005' },
          green:     { DEFAULT: '#34C759', dark: '#30D158', light: '#D6F4DE', ink: '#217E38' },
          orange:    { DEFAULT: '#FF8D28', dark: '#FF9230', light: '#FFE8D4' },
          yellow:    { DEFAULT: '#FFCC00', dark: '#FFD600', light: '#FFF5CC' },
          purple:    { DEFAULT: '#CB30E0', dark: '#DB34F2', light: '#F5D6F9' },
          pink:      { DEFAULT: '#FF2D55', dark: '#FF375F', light: '#FFC0CC' },
          turquoise: { DEFAULT: '#00C3D0', dark: '#00D2E0', light: '#CCF3F6' },
        },
        label: {
          primary: '#000000', 'primary-dark': '#FFFFFF',
          secondary: 'rgba(60,60,67,0.75)', 'secondary-dark': 'rgba(235,235,245,0.6)',
          tertiary: 'rgba(60,60,67,0.3)', 'tertiary-dark': 'rgba(235,235,245,0.3)',
        },
        surface: {
          primary: '#FFFFFF', 'primary-dark': '#000000',
          secondary: '#F2F2F7', 'secondary-dark': '#1C1C1E',
          tertiary: '#FFFFFF', 'tertiary-dark': '#2C2C2E',
        },
        separator: { DEFAULT: 'rgba(60,60,67,0.36)', dark: 'rgba(84,84,88,0.65)' },
      },
      backdropBlur: { ultra: '20px', thin: '24px', regular: '32px', thick: '40px' },
      transitionTimingFunction: {
        'native':        'cubic-bezier(0.32, 0.72, 0, 1)',
        'native-spring': 'cubic-bezier(0.5, 1.6, 0.4, 0.7)',
        'standard':      'cubic-bezier(0.4, 0, 0.2, 1)',
      },
      keyframes: {
        'fade-in': { from: { opacity: '0', transform: 'translateY(4px)' }, to: { opacity: '1', transform: 'none' } },
      },
      animation: { 'fade-in': 'fade-in 240ms cubic-bezier(0.4, 0, 0.2, 1) both' },
    },
  },
};

if (typeof module !== 'undefined') module.exports = config;
else tailwind.config = config;
