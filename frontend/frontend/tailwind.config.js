/** Design tokens exported from the Stitch project. */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        'surface-container-highest': '#e6e2db', 'surface-container-low': '#f7f3ec', 'on-secondary': '#ffffff',
        background: '#fdf9f2', error: '#ba1a1a', 'on-surface-variant': '#3f484a', 'on-tertiary': '#ffffff',
        'on-error': '#ffffff', 'on-background': '#1c1c18', tertiary: '#5c310e', primary: '#004349',
        secondary: '#865300', 'tertiary-container': '#784723', 'primary-container': '#0f5c63',
        'secondary-container': '#fead44', 'surface-container': '#f1ede6', 'surface-container-high': '#ebe8e1',
        'surface-container-lowest': '#ffffff', 'error-container': '#ffdad6', surface: '#fdf9f2',
        'on-surface': '#1c1c18', 'surface-variant': '#e6e2db', 'on-primary': '#ffffff',
        'on-primary-container': '#91d2da', 'primary-fixed': '#aceef6', 'on-primary-fixed': '#002023',
        'on-error-container': '#93000a', 'on-secondary-container': '#6e4300', outline: '#6f797a',
        'outline-variant': '#bfc8c9', 'surface-tint': '#21676f',
      },
      borderRadius: { DEFAULT: '0.25rem', lg: '0.5rem', xl: '0.75rem', full: '9999px' },
      spacing: { 'space-xl': '2rem', 'space-lg': '1.5rem', gutter: '1rem', 'space-md': '1rem', margin: '1.25rem', 'space-sm': '0.5rem', 'space-xs': '0.25rem' },
      fontFamily: { sans: ['Plus Jakarta Sans', 'system-ui', 'sans-serif'] },
    },
  },
  plugins: [],
}
