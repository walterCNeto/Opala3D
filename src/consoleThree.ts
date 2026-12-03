import { setConsoleFunction } from 'three'

/**
 * O @react-three/fiber ainda cria um THREE.Clock, que o three marca como obsoleto: aviso sem ação
 * possível aqui. Todo o resto passa igual.
 */
setConsoleFunction((nivel, mensagem, ...resto) => {
  if (mensagem.startsWith('THREE.Clock: This module has been deprecated')) return
  console[nivel](mensagem, ...resto)
})
