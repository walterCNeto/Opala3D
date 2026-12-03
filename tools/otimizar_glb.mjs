// Publica os glb das peças: lê os brutos do gerar_pecas.py (blender/_check/brutos/), reduz as
// texturas a no máximo 1024 px em WebP, quantiza as malhas e recomprime com Draco.
// Também publica o cenário (gerar_oficina.py), juntando os objetos repetidos em instâncias.
// Uso: npm run otimizar-glb              todos (um arquivo e uma etapa por vez, para não pesar na máquina)
//      npm run otimizar-glb -- oficina   só o cenário
import { existsSync, statSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { draco, instance, prune, quantize, textureCompress } from '@gltf-transform/functions'
import draco3d from 'draco3dgltf'
import sharp from 'sharp'
import { Matrix4, Quaternion, Vector3 } from 'three'

const caminho = (c) => fileURLToPath(new URL(`../${c}`, import.meta.url))
const LADO_MAX = 1024

sharp.concurrency(1)
sharp.cache(false)

const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({
  'draco3d.decoder': await draco3d.createDecoderModule(),
  'draco3d.encoder': await draco3d.createEncoderModule(),
})

const matriz = (n) => new Matrix4().compose(new Vector3(...n.getTranslation()), new Quaternion(...n.getRotation()), new Vector3(...n.getScale()))

/**
 * Quantiza sem mexer na transformação dos nodes: o app anima e posiciona por ela. A escala e o
 * deslocamento que o quantize põe no node vão para um filho "<nome>__q", que fica com a malha.
 */
async function quantizar(doc) {
  const antes = doc.getRoot().listNodes().filter((n) => n.getMesh()).map((n) => ({
    n, t: n.getTranslation(), r: n.getRotation(), s: n.getScale(),
  }))
  await doc.transform(quantize())
  for (const { n, t, r, s } of antes) {
    const malha = n.getMesh()
    if (!malha) continue
    const depois = matriz(n)
    n.setTranslation(t).setRotation(r).setScale(s)
    const local = matriz(n).invert().multiply(depois)
    const [pos, giro, escala] = [new Vector3(), new Quaternion(), new Vector3()]
    local.decompose(pos, giro, escala)
    const filho = doc.createNode(`${n.getName()}__q`).setMesh(malha)
      .setTranslation(pos.toArray()).setRotation(giro.toArray()).setScale(escala.toArray())
    n.setMesh(null).addChild(filho)
  }
}

/** Materiais que o principal já leva: no de detalhe ficam sem textura, e o app usa os do principal. */
const doPrincipal = new Set()

const soOficina = process.argv.includes('oficina')

for (const arquivo of soOficina ? [] : ['opala.glb', 'opala_detalhe.glb']) {
  const bruto = caminho(`blender/_check/brutos/${arquivo}`)
  const saida = caminho(`public/models/${arquivo}`)
  const doc = await io.read(bruto)
  for (const m of doc.getRoot().listMaterials()) {
    if (arquivo === 'opala.glb') doPrincipal.add(m.getName())
    else if (doPrincipal.has(m.getName()))
      m.setBaseColorTexture(null).setNormalTexture(null).setMetallicRoughnessTexture(null)
  }
  // mantém atributos (as UVs servem às texturas emprestadas) e folhas (nodes que o app procura)
  await doc.transform(prune({ keepAttributes: true, keepLeaves: true }))
  for (const mapa of [/normal/i, /^(?!.*normal)/i])
    await doc.transform(textureCompress({
      encoder: sharp, targetFormat: 'webp', resize: [LADO_MAX, LADO_MAX], pattern: mapa,
      quality: mapa.source === 'normal' ? 85 : 80, limitInputPixels: true,
    }))
  await quantizar(doc)
  await doc.transform(draco({ method: 'edgebreaker' }))
  await io.write(saida, doc)
  console.log(`[otimizar] ${arquivo}: ${(statSync(bruto).size / 1e6).toFixed(2)} MB → ${(statSync(saida).size / 1e6).toFixed(2)} MB`)
}

const cenario = caminho('blender/_check/brutos/oficina.glb')
if (existsSync(cenario)) {
  const doc = await io.read(cenario)
  await doc.transform(
    instance({ min: 3 }),
    prune({ keepLeaves: true }),
    textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [LADO_MAX, LADO_MAX], quality: 82, limitInputPixels: true }),
    draco({ method: 'edgebreaker' }),
  )
  const saida = caminho('public/models/oficina.glb')
  await io.write(saida, doc)
  console.log(`[otimizar] oficina.glb: ${(statSync(cenario).size / 1e6).toFixed(2)} MB → ${(statSync(saida).size / 1e6).toFixed(2)} MB`)
} else if (soOficina) throw new Error('falta blender/_check/brutos/oficina.glb: rode blender/gerar_oficina.py')
