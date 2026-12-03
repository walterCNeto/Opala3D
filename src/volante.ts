/** Giro (graus, horário na tela positivo) entre dois ângulos de tela (rad, y para baixo), pelo caminho curto. */
export function giroArrastado(antes: number, agora: number) {
  const d = Math.atan2(Math.sin(agora - antes), Math.cos(agora - antes))
  return (d * 180) / Math.PI
}
