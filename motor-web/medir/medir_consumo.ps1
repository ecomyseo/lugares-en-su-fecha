# Consumo del ordenador y de un programa (con todos sus hijos), una muestra por segundo. Deja un CSV y un resumen.
#   powershell -NoProfile -ExecutionPolicy Bypass -File medir_consumo.ps1 -Id 1234 -Segundos 60 [-Nombre chrome_bethesda] [-Salida carpeta]
# Usa las clases de rendimiento de WMI, que se llaman igual en un Windows en español que en uno en inglés.
param(
    [Parameter(Mandatory = $true)][int]$Id,
    [int]$Segundos = 60,
    [string]$Nombre = "consumo",
    [string]$Salida = (Join-Path $PSScriptRoot "resultados")
)
$ErrorActionPreference = "Stop"
if (-not (Get-Process -Id $Id -ErrorAction SilentlyContinue)) { Write-Error "No hay ningún proceso con el PID $Id"; exit 1 }
New-Item -ItemType Directory -Force $Salida | Out-Null
$nucleos = [Environment]::ProcessorCount

function Get-Arbol([int]$raiz) {
    $hijos = @{}
    foreach ($p in Get-CimInstance -Query "SELECT ProcessId, ParentProcessId FROM Win32_Process") {
        $padre = [int]$p.ParentProcessId
        if (-not $hijos.ContainsKey($padre)) { $hijos[$padre] = New-Object System.Collections.ArrayList }
        [void]$hijos[$padre].Add([int]$p.ProcessId)
    }
    $todos = @{}
    $cola = New-Object System.Collections.Queue
    $cola.Enqueue($raiz)
    while ($cola.Count) {
        $n = $cola.Dequeue()
        if ($todos.ContainsKey($n)) { continue }
        $todos[$n] = $true
        if ($hijos.ContainsKey($n)) { foreach ($h in $hijos[$n]) { $cola.Enqueue($h) } }
    }
    $todos
}

function Get-Tiempos($arbol) {
    $t = @{}
    foreach ($p in Get-Process -Id @($arbol.Keys) -ErrorAction SilentlyContinue) {
        if ($null -ne $p.TotalProcessorTime) { $t[$p.Id] = @($p.TotalProcessorTime.TotalSeconds, $p.WorkingSet64, $p.PrivateMemorySize64) }
    }
    $t
}

# Contadores por .NET: tras la primera lectura cuestan milisegundos (por WMI, la primera vuelta pasaba de 10 s).
# Los porcentajes salen de la diferencia entre dos lecturas.
$catGpu = New-Object Diagnostics.PerformanceCounterCategory "GPU Engine"
$catMem = New-Object Diagnostics.PerformanceCounterCategory "GPU Process Memory"
$cpuSis = New-Object Diagnostics.PerformanceCounter "Processor", "% Processor Time", "_Total"
$libreSis = New-Object Diagnostics.PerformanceCounter "Memory", "Available Bytes"
[void]$cpuSis.NextValue()
$gpuAntes = $catGpu.ReadCategory()["Utilization Percentage"]
[void]$catMem.ReadCategory()
[void](Get-Arbol $Id)

$filas = New-Object System.Collections.ArrayList
$reloj = [Diagnostics.Stopwatch]::StartNew()
$antes = Get-Tiempos (Get-Arbol $Id)
$tAntes = $reloj.Elapsed.TotalSeconds
for ($i = 1; $i -le $Segundos; $i++) {
    $falta = $i - $reloj.Elapsed.TotalSeconds
    if ($falta -gt 0) { Start-Sleep -Milliseconds ([int]($falta * 1000)) }
    $arbol = Get-Arbol $Id
    $ahora = Get-Tiempos $arbol
    $tAhora = $reloj.Elapsed.TotalSeconds
    $cpu = 0.0; $trabajo = 0; $privada = 0
    foreach ($k in $ahora.Keys) {
        if ($antes.ContainsKey($k)) { $cpu += $ahora[$k][0] - $antes[$k][0] }
        $trabajo += $ahora[$k][1]; $privada += $ahora[$k][2]
    }
    $cpuArbol = 100 * $cpu / (($tAhora - $tAntes) * $nucleos)
    $antes = $ahora; $tAntes = $tAhora

    $cpuTotal = $cpuSis.NextValue()
    $libre = $libreSis.NextValue()

    # motor 3D: cada instancia es «pid_N_luid_..._eng_M_engtype_3D»; el total de un motor es la suma de sus procesos
    $porMotor = @{}; $gpuArbol = @{}
    $gpuAhora = $catGpu.ReadCategory()["Utilization Percentage"]
    foreach ($n in $gpuAhora.Keys) {
        if ($n -notmatch '^pid_(\d+)_(.+engtype_3d)$' -or -not $gpuAntes.Contains($n)) { continue }
        $duenyo = [int]$Matches[1]; $motor = $Matches[2]
        $v = [double][Diagnostics.CounterSample]::Calculate($gpuAntes[$n].Sample, $gpuAhora[$n].Sample)
        $porMotor[$motor] += $v
        if ($arbol.ContainsKey($duenyo)) { $gpuArbol[$motor] += $v }
    }
    $gpuAntes = $gpuAhora
    $gpuTotal = [Math]::Min(100, [double](($porMotor.Values | Measure-Object -Maximum).Maximum))
    $gpu = [Math]::Min(100, [double](($gpuArbol.Values | Measure-Object -Maximum).Maximum))

    $dedicada = 0; $compartida = 0
    $mem = $catMem.ReadCategory()
    foreach ($par in @(@("Dedicated Usage", $true), @("Shared Usage", $false))) {
        $col = $mem[$par[0]]
        foreach ($n in $col.Keys) {
            if ($n -match '^pid_(\d+)_' -and $arbol.ContainsKey([int]$Matches[1])) {
                if ($par[1]) { $dedicada += $col[$n].RawValue } else { $compartida += $col[$n].RawValue }
            }
        }
    }

    [void]$filas.Add([pscustomobject]@{
        segundo = $i; procesos = $ahora.Count
        cpu_total = [int]$cpuTotal; cpu_arbol = [Math]::Round($cpuArbol, 1)
        gpu3d_total = [Math]::Round($gpuTotal, 1); gpu3d_arbol = [Math]::Round($gpu, 1)
        ram_mb = [Math]::Round($trabajo / 1MB); privada_mb = [Math]::Round($privada / 1MB); libre_mb = [Math]::Round($libre / 1MB)
        gpu_dedicada_mb = [Math]::Round($dedicada / 1MB); gpu_compartida_mb = [Math]::Round($compartida / 1MB)
    })
    if (-not (Get-Process -Id $Id -ErrorAction SilentlyContinue)) { Write-Warning "El proceso $Id se ha cerrado en el segundo $i"; break }
    if ($reloj.Elapsed.TotalSeconds -ge $Segundos) { break }
}

$base = Join-Path $Salida ("{0}_{1:yyyyMMdd_HHmmss}" -f $Nombre, (Get-Date))
$filas | Export-Csv "$base.csv" -NoTypeInformation -Encoding UTF8 -Delimiter ';'
$lineas = @("$Nombre · PID $Id · $($filas.Count) muestras en $([Math]::Round($reloj.Elapsed.TotalSeconds, 1)) s · $nucleos hilos", "",
    ("{0,-20}{1,10}{2,10}{3,10}" -f "medida", "media", "p95", "máximo"))
foreach ($c in "cpu_total", "cpu_arbol", "gpu3d_total", "gpu3d_arbol", "ram_mb", "privada_mb", "libre_mb", "gpu_dedicada_mb", "gpu_compartida_mb", "procesos") {
    $v = @($filas | ForEach-Object { [double]$_.$c } | Sort-Object)
    $media = ($v | Measure-Object -Average).Average
    $p95 = $v[[Math]::Max(0, [int][Math]::Ceiling(0.95 * $v.Count) - 1)]
    $lineas += "{0,-20}{1,10:N1}{2,10:N1}{3,10:N1}" -f $c, $media, $p95, $v[-1]
}
$lineas | Set-Content "$base.txt" -Encoding UTF8
$lineas
"CSV: $base.csv"
"Resumen: $base.txt"
