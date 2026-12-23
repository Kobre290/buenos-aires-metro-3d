<# Copia los vehículos construidos a una carpeta de contenido de Open Rails.
   Ejemplo: .\herramientas\openrails\instalar.ps1 -Contenido 'D:\OpenRails\MiRuta' -Id SBA_CAL
   -Contenido es la carpeta que tiene adentro ROUTES y GLOBAL. #>
param([Parameter(Mandatory)][string]$Contenido, [Parameter(Mandatory)][string]$Id)
$ErrorActionPreference = 'Stop'
$origen = Join-Path $PSScriptRoot '..\..\build\TRAINS'
if (-not (Test-Path "$origen\TRAINSET\$Id")) { throw "Falta construir ${Id}: python herramientas/construir.py <carpeta>" }
if (-not (Test-Path "$Contenido\ROUTES")) { throw "$Contenido no parece una carpeta de contenido: no tiene ROUTES" }
foreach ($d in "TRAINSET\$Id", 'CONSISTS') { New-Item -ItemType Directory -Force "$Contenido\TRAINS\$d" | Out-Null }
Copy-Item "$origen\TRAINSET\$Id\*" "$Contenido\TRAINS\TRAINSET\$Id" -Force
if (Test-Path "$origen\CONSISTS\$Id.con") { Copy-Item "$origen\CONSISTS\$Id.con" "$Contenido\TRAINS\CONSISTS" -Force }
Write-Output "$Id instalado en $Contenido\TRAINS"
