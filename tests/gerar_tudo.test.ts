import { describe, expect, it } from 'vitest'
import { spawnSync } from 'node:child_process'
import { existsSync, readFileSync } from 'node:fs'

// A cadeia de geradores de data/ (tools/gerar_tudo.py) precisa do catálogo da GM (privado, fora do repositório público),
// do python e do manifesto das peças CAD (pecas_cad/out, gerado localmente): sem eles só vale o teste da documentação.
const python = ['python', 'python3'].find((p) => spawnSync(p, ['--version']).status === 0)
const completo = !!python && existsSync('data/catalogo_gm.json') && existsSync('pecas_cad/out/manifesto.json')

const LOTES = ['14', '16b', '16c', '17', '18', '19', '20', '21', '22b']

describe('gerar_tudo', () => {
  it('o mapa de dependências cita cada lote da cadeia e cada gerador node', () => {
    const md = readFileSync('tools/gerar_tudo.md', 'utf-8')
    const py = readFileSync('tools/gerar_tudo.py', 'utf-8')
    for (const passo of ['ligar_pn_gm', 'gerar_bocais']) {
      expect(py, `${passo} fora da cadeia`).toContain(`py("${passo}")`)
      expect(md, `${passo} sem mapa`).toContain(`${passo}.py`)
    }
    for (const l of LOTES) {
      expect(py, `lote ${l} fora da cadeia`).toContain(`("${l}", [`)
      expect(md, `lote ${l} sem mapa`).toContain(`lote${l}.py`)
    }
    for (const n of ['lote18_exportar', 'lote19_exportar', 'lote20_exportar', 'lote21_exportar', 'lote16c_malhas', 'lote18_malhas', 'lote19_malhas']) {
      expect(md, n).toContain(n)
      expect(py, n).toContain(`"${n}"`)
    }
  })

  it('cada gerador declara as remoções que espera', () => {
    expect(readFileSync('tools/ligar_pn_gm.py', 'utf-8')).toContain('REMOCOES_ESPERADAS')
    for (const l of LOTES.filter((x) => x !== '16c' && x !== '22b')) {
      expect(readFileSync(`tools/lote${l}.py`, 'utf-8'), `lote${l}.py`).toContain('REMOCOES_ESPERADAS')
    }
  })

  it.skipIf(!completo)(
    '--verificar: a cadeia no estado atual não muda nenhum arquivo de data/ nem perde id, número GM, ponto de fixação ou linha',
    () => {
      const r = spawnSync(python!, ['tools/gerar_tudo.py', '--verificar'], { encoding: 'utf-8', maxBuffer: 64 * 1024 * 1024 })
      expect(r.stdout + r.stderr).toContain('confere')
      expect(r.status, r.stdout.slice(-3000)).toBe(0)
    },
    600_000,
  )
})
