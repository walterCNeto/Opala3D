/** Comandos do interior (lote 19): vistas de câmera, chave, luzes, banco, porta-luvas, freio de mão e manivelas. */
import { useInterior, vidroLigado } from './useInterior'
import { useLinhas } from './useLinhas'
import { alvoDoVidro, useVidros } from './useVidros'
import { VISTA_BANCO_TRASEIRO, VISTA_MOTORISTA, VISTA_PAINEL } from './vistas'

const PORTAS: [string, string][] = [
  ['porta_diant_e', 'dianteiro E'], ['porta_diant_d', 'dianteiro D'], ['porta_tras_e', 'traseiro E'], ['porta_tras_d', 'traseiro D'],
]

export function PainelInterior() {
  const i = useInterior()
  const ac = useLinhas((s) => s.compressor)
  const alvo = useVidros((s) => s.alvo)
  const corrente = i.chave === 'ignicao' || vidroLigado()
  const alternarVidro = useVidros((s) => s.alternar)
  return (
    <section className="interior">
      <h3>Interior</h3>
      <div className="par">
        <button title={VISTA_MOTORISTA.descricao} onClick={() => i.irParaVista('motorista')}>
          Vista do motorista
        </button>
        <button title={VISTA_BANCO_TRASEIRO.descricao} onClick={() => i.irParaVista('banco_traseiro')}>
          Vista do banco traseiro
        </button>
      </div>
      <button title={VISTA_PAINEL.descricao} onClick={() => i.irParaVista('painel')}>
        Vista do painel
      </button>
      <button title="Carro no chão, câmera na altura do carro, carro inteiro enquadrado" onClick={() => i.irParaVista('captura')}>
        Vista de captura
      </button>
      <label>
        Chave
        <select value={i.chave} onChange={(e) => i.set({ chave: e.target.value as typeof i.chave })}>
          <option value="desligada">Desligada</option>
          <option value="ignicao">Ignição (luzes-espia)</option>
        </select>
      </label>
      <label>
        Luzes
        <select value={i.luzes} onChange={(e) => i.set({ luzes: e.target.value as typeof i.luzes })}>
          <option value="desligado">Apagadas</option>
          <option value="faroletes">Lanternas</option>
          <option value="farois">Faróis</option>
        </select>
      </label>
      <label className="linha">
        <input type="checkbox" checked={ac} onChange={(e) => useLinhas.getState().setCompressor(e.target.checked)} />
        Ar-condicionado (botão do painel: a embreagem do compressor acopla com o motor girando)
      </label>
      <label className="linha">
        <input type="checkbox" checked={i.alta} onChange={(e) => i.set({ alta: e.target.checked })} />
        Luz alta
      </label>
      <label>
        Seta
        <select value={i.seta} onChange={(e) => i.set({ seta: e.target.value as typeof i.seta })}>
          <option value="desligada">Desligada</option>
          <option value="esquerda">Esquerda</option>
          <option value="direita">Direita</option>
        </select>
      </label>
      <label>
        Combustível: {Math.round(i.combustivel * 100)}%
        <input type="range" min={0} max={1} step={0.05} value={i.combustivel} onChange={(e) => i.set({ combustivel: +e.target.value })} />
      </label>
      <label>
        Banco do motorista: {i.bancoPosicao < 0.5 ? 'para trás' : i.bancoPosicao > 0.5 ? 'para a frente' : 'no meio'}
        <input type="range" min={0} max={1} step={0.05} value={i.bancoPosicao} onChange={(e) => i.set({ bancoPosicao: +e.target.value })} />
      </label>
      <label>
        Encosto: {Math.round(i.bancoReclinacao * 30)}° reclinado
        <input type="range" min={0} max={1} step={0.05} value={i.bancoReclinacao} onChange={(e) => i.set({ bancoReclinacao: +e.target.value })} />
      </label>
      <div className="par">
        <button aria-pressed={i.portaLuvasAberto} onClick={() => i.set({ portaLuvasAberto: !i.portaLuvasAberto })}>
          {i.portaLuvasAberto ? 'Fechar porta-luvas' : 'Abrir porta-luvas'}
        </button>
        <button aria-pressed={i.freioMaoPuxado} onClick={() => i.set({ freioMaoPuxado: !i.freioMaoPuxado })}>
          {i.freioMaoPuxado ? 'Soltar freio de mão' : 'Puxar freio de mão'}
        </button>
        <button aria-pressed={i.placaTraseiraAberta} onClick={() => i.set({ placaTraseiraAberta: !i.placaTraseiraAberta })}>
          {i.placaTraseiraAberta ? 'Fechar placa traseira' : 'Abrir placa traseira (bocal)'}
        </button>
      </div>
      <p className="dica">Vidros elétricos (interruptores do console){corrente ? ':' : ' — ligue a chave em ignição:'}</p>
      <div className="par">
        {PORTAS.map(([id, nome]) => (
          <button key={id} disabled={!corrente} aria-pressed={alvoDoVidro(alvo, id) === 1} onClick={() => alternarVidro(id, vidroLigado())}>
            {nome}
          </button>
        ))}
      </div>
    </section>
  )
}
