import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import { BASE_PUBLICA, dadosGm, semArquivosLocais } from './vite.publico.ts'

export default defineConfig(({ mode }) => {
  // build do GitHub Pages: vite build --mode publico, ou PUBLICO=1
  const publico = mode === 'publico' || process.env.PUBLICO === '1'
  return {
    base: publico ? BASE_PUBLICA : '/',
    define: { __PUBLICO__: JSON.stringify(publico) },
    plugins: [react(), publico ? semArquivosLocais() : dadosGm()],
    // bibliotecas e catálogo em chunks próprios (o manualChunks do Vite 8); o three vem em dois
    // arquivos e juntos passariam de 500 kB
    build: {
      rolldownOptions: {
        output: {
          codeSplitting: {
            groups: [
              { name: 'three-core', test: /node_modules[\\/]three[\\/]build[\\/]three\.core/, priority: 4 },
              { name: 'three', test: /node_modules[\\/]three(-stdlib)?[\\/]/, priority: 3 },
              { name: 'react-three', test: /node_modules[\\/]@react-three[\\/]/, priority: 2 },
              { name: 'catalogo', test: /catalogo_pecas\.json|src[\\/](figuras\.ts|ListaItens\.tsx)/, priority: 1 },
            ],
          },
        },
      },
    },
    test: { include: ['tests/**/*.test.ts'] },
  }
})
