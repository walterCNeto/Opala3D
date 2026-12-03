import { useEffect, useState } from 'react'
import { carroceriaAtual } from './carroceria'
import { pecas } from './data'
import { existeModelo } from './modelos'
import { useStore } from './store'

export const urlModelo = (arquivo: string) => `${import.meta.env.BASE_URL}models/${arquivo}`

/** Arquivo da carroceria escaneada: o glb da peça que tem uma alternativa própria. */
const ESCANEADA = pecas.find((p) => p.id === 'monobloco')!.glb!.split('#')[0]

export function useCarroceria() {
  const escolha = useStore((s) => s.carroceria)
  const [temEscaneada, setTem] = useState<boolean>()
  useEffect(() => {
    let ativo = true
    void existeModelo(urlModelo(ESCANEADA)).then((existe) => ativo && setTem(existe))
    return () => {
      ativo = false
    }
  }, [])
  return { atual: carroceriaAtual(escolha, temEscaneada), temEscaneada }
}
