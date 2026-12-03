import { Component, Suspense, useEffect, type ReactNode } from 'react'
import { useGLTF } from '@react-three/drei'
import { DRACO } from './draco'
import { ARQUIVO_DETALHE, ARQUIVO_PRINCIPAL, useDetalhes } from './etapas'
import { urlModelo } from './useCarroceria'

const terminar = () => useDetalhes.setState({ pronto: true })

class SemEtapas extends Component<{ children: ReactNode }, { erro: boolean }> {
  state = { erro: false }
  static getDerivedStateFromError() {
    return { erro: true }
  }
  // sem um dos arquivos não há o que esperar: as peças caem no placeholder
  componentDidCatch(e: unknown) {
    console.warn('[etapas] carregamento incompleto', e)
    terminar()
  }
  render() {
    return this.state.erro ? null : this.props.children
  }
}

/** Suspende até o arquivo principal chegar; só então monta o que vem depois. */
function Principal({ children }: { children: ReactNode }) {
  useGLTF(urlModelo(ARQUIVO_PRINCIPAL), DRACO)
  return children
}

function Detalhe() {
  useGLTF(urlModelo(ARQUIVO_DETALHE), DRACO)
  useEffect(terminar, [])
  return null
}

/** Vai dentro do Canvas: baixa o principal e, em seguida, o detalhe. */
export function Etapas() {
  return (
    <SemEtapas>
      <Suspense fallback={null}>
        <Principal>
          <Suspense fallback={null}>
            <Detalhe />
          </Suspense>
        </Principal>
      </Suspense>
    </SemEtapas>
  )
}

export function AvisoDetalhes() {
  const pronto = useDetalhes((s) => s.pronto)
  return pronto ? null : (
    <div className="carregando" role="status">
      carregando detalhes…
    </div>
  )
}
