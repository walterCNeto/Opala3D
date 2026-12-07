import { useEffect, useState } from 'react'
import { avisoSemCatalogo, carregarCatalogoGm, cobertura, linhasDaPeca, percentual, type CatalogoGm, type Contagem } from './catalogoGm'
import { pecas } from './data'
import { linhas, pnsDasLinhas } from './linhas'
import { GRUPOS_FIXADOR, totalFixadores } from './fixadores'

function useCatalogoGm() {
  const [catalogo, setCatalogo] = useState<CatalogoGm | null>()
  useEffect(() => {
    let vivo = true
    carregarCatalogoGm().then(
      (c) => vivo && setCatalogo(c),
      () => vivo && setCatalogo(null),
    )
    return () => {
      vivo = false
    }
  }, [])
  return catalogo
}

/** No painel da peça: número GM, aplicação, quantidade e substituta. */
export function PecaNoCatalogoGm({ pns }: { pns: string[] }) {
  const catalogo = useCatalogoGm()
  if (!pns.length) return null
  const linhas = catalogo ? linhasDaPeca(catalogo.itens, pns) : []
  return (
    <section>
      <h3>Catálogo GM</h3>
      {!linhas.length && (
        <p>
          <b>PN GM:</b> {pns.join(', ')}
        </p>
      )}
      {linhas.map((l, n) => (
        <div key={n} className="gm">
          <p>
            <b>PN GM {l.pn}</b>
            {l.nls && ' (fora de linha)'}
          </p>
          <p>{l.descricao}</p>
          <p>
            Aplicação: {l.ano_ini}/{l.ano_fim} {l.aplicacao}
          </p>
          <p>
            Quantidade: {l.qtd === 'AN' ? 'conforme necessário' : (l.qtd ?? '—')} · Substituta: {l.substituta ?? '—'}
          </p>
          {l.situacao === 'verificar' && <p className="aviso">Verificar: depende do chassi, motor ou acabamento do carro.</p>}
        </div>
      ))}
    </section>
  )
}

/** Indicador "Cobertura do catálogo 1989"; sem o catálogo, só o aviso. */
export function CoberturaCatalogo() {
  const catalogo = useCatalogoGm()
  if (catalogo === undefined) return null // carregando
  if (!catalogo)
    return (
      <>
        <h3>Cobertura do catálogo 1989</h3>
        <p className="dica">{avisoSemCatalogo(__PUBLICO__)}</p>
      </>
    )
  const c = cobertura(catalogo.itens, pecas, undefined, linhas)
  const semLinhas = cobertura(catalogo.itens, pecas)
  const ligadosPelasLinhas = c.pecas.ligados - semLinhas.pecas.ligados + (c.fixadores.ligados - semLinhas.fixadores.ligados)
  const linha = (nome: string, n: Contagem) => (
    <p className="dica">
      {nome}: {n.ligados}/{n.total} ({percentual(n)})
    </p>
  )
  return (
    <>
      <h3>Cobertura do catálogo 1989</h3>
      {linha('Peças', c.pecas)}
      {linha('Fixadores', c.fixadores)}
      <p className="dica">
        Fixadores instanciados: {totalFixadores} em {GRUPOS_FIXADOR.length} tipos e medidas; coberto = o item tem ao menos um ponto.
      </p>
      <p className="dica">
        Itens que aplicam: {c.classes.modelavel} modeláveis, {c.classes.consumivel_kit} consumíveis/kits, {c.classes.duplicado} duplicados — só os modeláveis entram na conta.
      </p>
      <p className="dica">
        Linhas (tubos, mangueiras, cabos e chicote): {pnsDasLinhas().pecas.length} números e {pnsDasLinhas().presilhas.length} de presilhas ligados; {ligadosPelasLinhas} itens a mais que sem elas.
      </p>
      <p className="dica">{c.verificar} itens a verificar ficam fora da conta.</p>
    </>
  )
}
