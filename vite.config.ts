import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import { BASE_PUBLICA, semArquivosLocais } from './vite.publico.ts'

export default defineConfig(({ mode }) => {
  // build do GitHub Pages: vite build --mode publico, ou PUBLICO=1
  const publico = mode === 'publico' || process.env.PUBLICO === '1'
  return {
    base: publico ? BASE_PUBLICA : '/',
    define: { __PUBLICO__: JSON.stringify(publico) },
    plugins: [react(), publico && semArquivosLocais()],
    test: { include: ['tests/**/*.test.ts'] },
  }
})
