# Lo llama jugar_web.bat: arranca servidor.mjs sin ventana propia en un puerto libre y abre el juego. Nunca en Microsoft Edge.
param([Parameter(Mandatory = $true)][string]$Web, [switch]$SinNavegador, [int]$Segundos = 0, [string]$Titulo = "Central Park, sábado 24 de octubre de 1981")
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$web = (Resolve-Path $Web).Path.TrimEnd('\')
$servidor = Join-Path $PSScriptRoot "..\..\servidor.mjs" | Resolve-Path

$node = (Get-Command node.exe -ErrorAction SilentlyContinue).Source
if (-not $node) { Write-Host "No encuentro Node.js, que hace falta para el servidor del juego."; exit 1 }
if (-not (Test-Path (Join-Path $web "index.html"))) { Write-Host "Falta $web\index.html: el juego web aún no está montado."; exit 1 }

$oyente = New-Object Net.Sockets.TcpListener ([Net.IPAddress]::Loopback, 0)
$oyente.Start()
$puerto = $oyente.LocalEndpoint.Port
$oyente.Stop()

# -NoNewWindow: comparte esta consola, así que al cerrar la ventana Windows lo cierra con ella
$registro = Join-Path $env:TEMP "motor_web_$puerto"
$proceso = Start-Process $node -ArgumentList "`"$servidor`"", "`"$web`"", $puerto -NoNewWindow -PassThru `
    -RedirectStandardOutput "$registro.log" -RedirectStandardError "$registro.err"
try {
    $hasta = (Get-Date).AddSeconds(10)
    while ($true) {
        if ($proceso.HasExited) { Write-Host "El servidor no ha arrancado:"; Get-Content "$registro.err" -Encoding UTF8; exit 1 }
        $c = New-Object Net.Sockets.TcpClient
        try { $c.Connect("127.0.0.1", $puerto); break } catch { if ((Get-Date) -gt $hasta) { Write-Host "El servidor no contesta."; exit 1 }; Start-Sleep -Milliseconds 100 }
        finally { $c.Close() }
    }
    $direccion = "http://127.0.0.1:$puerto/"

    $chrome = @("$env:ProgramFiles\Google\Chrome\Application\chrome.exe", "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
        "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
    if (-not $chrome) {
        foreach ($raiz in "HKCU:", "HKLM:") {
            $ruta = (Get-ItemProperty "$raiz\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe" -ErrorAction SilentlyContinue)."(default)"
            if ($ruta -and (Test-Path $ruta)) { $chrome = $ruta; break }
        }
    }
    if (-not $SinNavegador) {
        if ($chrome) { Start-Process $chrome -ArgumentList "--new-window", $direccion }
        else {
            $porDefecto = (Get-ItemProperty "HKCU:\Software\Microsoft\Windows\Shell\Associations\UrlAssociations\http\UserChoice" -ErrorAction SilentlyContinue).ProgId
            if ($porDefecto -and $porDefecto -notmatch "Edge|^AppXq0fevzme2pys62n3e0fbqa7peapykr8v") { Start-Process $direccion }
            else { Write-Host "No encuentro Google Chrome. Copia esta dirección en tu navegador:" }
        }
    }
    Write-Host ""
    Write-Host "  $Titulo"
    Write-Host "  Dirección: $direccion"
    Write-Host ""
    Write-Host "  Deja esta ventana abierta mientras juegas. Al cerrarla se para el servidor."
    if ($Segundos -gt 0) { Start-Sleep -Seconds $Segundos } else { $proceso.WaitForExit() }
}
finally {
    if (-not $proceso.HasExited) { $proceso.Kill() }
    $fallos = Get-Content "$registro.err" -Encoding UTF8 -ErrorAction SilentlyContinue
    if ($fallos) { Write-Host "Avisos del servidor:"; $fallos | Select-Object -Last 10 }
    Remove-Item "$registro.log", "$registro.err" -ErrorAction SilentlyContinue
}
