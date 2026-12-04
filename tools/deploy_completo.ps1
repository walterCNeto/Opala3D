# Build local (com carroceria.glb, public/figs e o catalogo GM) e publicacao no Cloudflare Pages privado.
# Uso:  powershell -ExecutionPolicy Bypass -File tools\deploy_completo.ps1
# Antes da primeira vez: npx wrangler@4 login. Arquivo em ASCII por causa do PowerShell 5.1.
$ErrorActionPreference = 'Stop'
$projeto = 'opala3d-completo'
$dominio = "$projeto.pages.dev"
Set-Location (Split-Path $PSScriptRoot -Parent)

# Falha se algum endereco entregar arquivo sem o login do Cloudflare Access.
function Test-Protecao {
    $caminhos = '/', '/models/carroceria.glb', '/models/opala.glb', '/figs/323.jpg', '/figs/indice.json', '/figs_gm/indice.json', '/dados_gm/catalogo_gm.json', '/dados_gm/fixadores_gm.json', '/manual.pdf'
    $abertos = @()
    foreach ($h in $dominio, "teste-preview.$dominio") {
        foreach ($c in $caminhos) {
            $r = curl.exe -s -o NUL --max-time 30 -w '%{http_code} %{redirect_url}' "https://$h$c"
            Write-Host "  $h$c -> $(($r -split '\?')[0])"
            if ($r -notmatch '^403' -and $r -notmatch '^302 https://[^/]+\.cloudflareaccess\.com/') { $abertos += "$h$c" }
        }
    }
    if ($abertos) { throw "Sem protecao do Cloudflare Access: $($abertos -join ', ')" }
}

Remove-Item Env:PUBLICO -ErrorAction SilentlyContinue
npm run build
if ($LASTEXITCODE) { throw 'o build falhou' }

foreach ($f in 'dist\models\carroceria.glb', 'dist\figs\indice.json', 'dist\figs_gm\indice.json', 'dist\dados_gm\catalogo_gm.json', 'dist\dados_gm\fixadores_gm.json') {
    if (-not (Test-Path $f)) { throw "falta $f (veja 'Gerar tudo' e 'Figuras do manual' no README)" }
}
if (-not (Select-String -Path dist\index.html -SimpleMatch 'src="/assets/' -Quiet)) { throw "o dist nao esta com base '/'" }

# so publica se o Access ja estiver na frente do projeto
Write-Host 'Conferindo a protecao antes de publicar...'
Test-Protecao

npx --yes wrangler@4 pages deploy dist --project-name $projeto --branch main --commit-dirty=true --commit-message 'deploy completo'
if ($LASTEXITCODE) { throw 'o deploy falhou' }

Write-Host 'Conferindo a protecao depois de publicar...'
Test-Protecao
Write-Host "Publicado: https://$dominio"
