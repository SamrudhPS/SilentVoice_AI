import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  // Relative base so AssetLoader URL .../assets/www/index.html resolves ./assets/* correctly
  base: './',
  plugins: [react(), tailwindcss()],
  server: {
    // Don't watch Python venv / MediaPipe .task — causes EBUSY crashes on Windows
    watch: {
      ignored: ['**/backend/**', '**/signbridge_app/**'],
    },
  },
})
