import type { Camera, Material, Mesh, Object3D, Scene, WebGLRenderer } from 'three'

/**
 * Compila a variante transparente dos materiais da peça assim que ela entra na cena, para o primeiro
 * foco ou raio-X não engasgar compilando shaders. O three guarda os dois programas em cada material.
 */
export function precompilarTransparentes(
  gl: Pick<WebGLRenderer, 'compile'>,
  peca: Object3D,
  camera: Camera,
  cena: Scene,
) {
  const materiais = new Set<Material>()
  peca.traverse((o) => {
    const malha = o as Mesh
    if (!malha.isMesh) return
    // só a chapa da peça, como no foco: o contorno e a caixa de seleção não têm emissive
    for (const m of [malha.material].flat()) if ('emissive' in m) materiais.add(m)
  })
  if (!materiais.size) return
  const antes = [...materiais].map((m) => ({ m, transparent: m.transparent, depthWrite: m.depthWrite }))
  for (const { m } of antes) {
    m.transparent = true
    m.depthWrite = false
  }
  gl.compile(peca, camera, cena)
  for (const { m, transparent, depthWrite } of antes) {
    m.transparent = transparent
    m.depthWrite = depthWrite
    m.needsUpdate = true // volta a escolher o programa do estado atual
  }
}
