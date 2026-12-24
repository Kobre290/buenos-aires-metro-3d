<# Lee los archivos generados con las DLL de Open Rails: el mismo código que usa el simulador.
   No reemplaza la prueba de manejo, que necesita una ruta instalada. #>
param([string]$Trains, [string]$Id, [string]$Ficha, [string]$OpenRails = $(if ($env:OPENRAILS_DIR) { $env:OPENRAILS_DIR } else { 'C:\Program Files\Open Rails' }))
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$fallas = New-Object Collections.Generic.List[string]
function Test-Regla([bool]$ok, [string]$texto) {
    if ($ok) { Write-Host "  OK    $texto" } else { Write-Host "  FALLA $texto"; $script:fallas.Add($texto) }
}
foreach ($dll in 'Orts.Parsers.Msts', 'Orts.Formats.Msts', 'Orts.Simulation') {
    [void][Reflection.Assembly]::LoadFrom("$OpenRails\$dll.dll")
}
$registro = New-Object IO.StringWriter
[void][Diagnostics.Trace]::Listeners.Add((New-Object Diagnostics.TextWriterTraceListener $registro))
$datos = Get-Content $Ficha -Raw -Encoding UTF8 | ConvertFrom-Json
$dir = Join-Path $Trains "TRAINSET\$Id"
$s = $datos.simulacion

Write-Host "Forma ($Id.s)"
$forma = (New-Object Orts.Formats.Msts.ShapeFile("$dir\$Id.s", $false)).shape
$nombres = @($forma.matrices | ForEach-Object { $_.Name })
$jerarquia = $forma.lod_controls[0].distance_levels[0].distance_level_header.hierarchy
Write-Host "  Nodos: $($nombres -join ' ')"
Test-Regla ($nombres[0] -eq 'MAIN') 'el nodo raíz es MAIN'
foreach ($n in 1, 2) {
    $b = [array]::IndexOf($nombres, "BOGIE$n")
    Test-Regla ($b -gt 0 -and $jerarquia[$b] -eq 0) "BOGIE$n cuelga de la raíz"
    $ejes = @(0..($nombres.Count - 1) | Where-Object { $nombres[$_] -match "^WHEELS$n[123]$" })
    Test-Regla ($ejes.Count -ge 2 -and -not ($ejes | Where-Object { $jerarquia[$_] -ne $b })) "$($ejes.Count) ejes cuelgan de BOGIE$n"
}
$z1 = $forma.matrices[[array]::IndexOf($nombres, 'BOGIE1')].DZ
$z2 = $forma.matrices[[array]::IndexOf($nombres, 'BOGIE2')].DZ
Test-Regla ([Math]::Abs($z1 - $z2 - $datos.entre_bogies_m) -lt 0.01) "distancia entre bogies: $([Math]::Round($z1 - $z2, 3)) m"
$puertas = @(0..($nombres.Count - 1) | Where-Object { $nombres[$_] -like 'DOOR_*' })
foreach ($i in $puertas) {
    $lado = if ($nombres[$i][5] -in 'A', 'B', 'C') { 1 } else { -1 }
    $claves = @($forma.animations[0].anim_nodes[$i].controllers[0])
    $ok = ($forma.matrices[$i].DX * $lado -gt 0) -and ($claves[-1].Frame -eq $s.puertas_s)
    if (-not $ok) { Test-Regla $false "$($nombres[$i]): lado o duración incorrectos" }
}
Test-Regla ($puertas.Count -gt 0) "$($puertas.Count) hojas de puerta, lado y duración revisados"
$niveles = @($forma.lod_controls[0].distance_levels | ForEach-Object { $_.distance_level_header.dlevel_selection })
Test-Regla ($niveles.Count -ge 2) "niveles de detalle: $($niveles -join ', ') m"
foreach ($t in $forma.images) { Test-Regla (Test-Path "$dir\$t") "textura $t" }

Write-Host 'Configuración'
$esMotor = [bool]$s.motor
$cfg = "$dir\$Id" + $(if ($esMotor) { '.eng' } else { '.wag' })
[void](New-Object Orts.Formats.Msts.ShapeDescriptorFile("$dir\$Id.sd"))
Test-Regla $true "$Id.sd se lee"
$con = New-Object Orts.Formats.Msts.ConsistFile("$Trains\CONSISTS\$(if ($datos.consist) { $datos.consist } else { $Id }).con")
$coches = @($con.Train.TrainCfg.WagonList)
Test-Regla ($coches.Count -eq @($datos.formacion).Count) "formación de $($coches.Count) coches"
foreach ($c in $coches) {
    $ext = if ($c.IsEngine) { 'eng' } else { 'wag' }
    if (-not (Test-Path "$Trains\TRAINSET\$($c.Folder)\$($c.Name).$ext")) { Test-Regla $false "falta $($c.Folder)\$($c.Name).$ext" }
}

# Carga con la clase física del simulador, sin abrir una ruta.
$vacio = { param($t) [Runtime.Serialization.FormatterServices]::GetUninitializedObject($t) }
$privado = [Reflection.BindingFlags]'Instance,Public,NonPublic'
$sim = & $vacio ([Orts.Simulation.Simulator])
$tCampo = [Orts.Simulation.Simulator].GetField('TRK', $privado)
$trk = & $vacio $tCampo.FieldType
$rCampo = $tCampo.FieldType.GetField('Tr_RouteFile', $privado)
$rCampo.SetValue($trk, (& $vacio $rCampo.FieldType))
$tCampo.SetValue($sim, $trk)
$aCampo = [Orts.Simulation.Simulator].GetFields($privado) | Where-Object { $_.FieldType.Name -eq 'UserSettings' } | Select-Object -First 1
$ajustes = & $vacio $aCampo.FieldType
$ajustes.Units = 'Metric'
$aCampo.SetValue($sim, $ajustes)
$clase = if ($esMotor) { [Orts.Simulation.RollingStocks.MSTSElectricLocomotive] } else { [Orts.Simulation.RollingStocks.MSTSWagon] }
$coche = [Activator]::CreateInstance($clase, @($sim, $cfg))
$coche.LoadFromWagFile($cfg)
Test-Regla ([Math]::Abs($coche.CarLengthM - $datos.largo_m) -lt 0.001) "largo: $($coche.CarLengthM) m"
Test-Regla ([Math]::Abs($coche.MassKG - $s.masa_t * 1000) -lt 1) "masa: $($coche.MassKG) kg"
Test-Regla ([Math]::Abs($coche.WheelRadiusM - $datos.radio_rueda_m) -lt 0.001) "radio de rueda: $($coche.WheelRadiusM) m"
if ($esMotor) {
    Test-Regla ([Math]::Abs($coche.MaxPowerW - $s.potencia_kW * 1000) -lt 1) "potencia: $($coche.MaxPowerW) W"
    Test-Regla ([Math]::Abs($coche.MaxSpeedMpS * 3.6 - $s.velocidad_max_kmh) -lt 0.01) "velocidad máxima: $([Math]::Round($coche.MaxSpeedMpS * 3.6, 1)) km/h"
}
$avisos = $registro.ToString().Trim()
if ($avisos) { Write-Host "Avisos de Open Rails:`n$avisos" }
if ($s.provisorio) { Write-Host 'Nota: los parámetros físicos de esta ficha son provisorios.' }
if ($fallas.Count) { Write-Host "RESULTADO: $($fallas.Count) fallas"; exit 1 }
Write-Host 'RESULTADO: todo correcto'
