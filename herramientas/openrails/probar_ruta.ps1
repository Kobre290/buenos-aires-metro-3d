# Abre la ruta en Open Rails, captura la ventana y muestra errores y avisos del registro.
#   .\herramientas\openrails\probar_ruta.ps1 -Recorrido PlazaDeMayo_SanPedrito -Teclas 'ESC,HOME,w5'
# Teclas: cada elemento se envía a la ventana y después se captura. 'w5' espera 5 s sin tocar nada. 'D+100' mantiene D 100 ms.
param(
    [string]$Ruta = 'SBA_LINEA_A', [string]$Recorrido = 'PlazaDeMayo_SanPedrito', [string]$Formacion = 'SBA_CAL',
    [string]$Hora = '12:00', [string]$Teclas = '', [int]$Espera = 9, [string]$Nombre = 'toma',
    [string]$OpenRails = $(if ($env:OPENRAILS_DIR) { $env:OPENRAILS_DIR } else { 'C:\Program Files\Open Rails' }),
    [switch]$Horario   # abre la actividad del recorrido, con su propio tren y horario, como jugar.cmd
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$build = Join-Path (Split-Path (Split-Path $PSScriptRoot)) 'build'
$salida = Join-Path $build 'tmp\pruebas'
New-Item -ItemType Directory -Force $salida | Out-Null
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System; using System.Runtime.InteropServices;
public static class Ventana {
  [StructLayout(LayoutKind.Sequential)] public struct R { public int L, T, Rr, B; }
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out R r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint f);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern void keybd_event(byte v, byte s, uint f, UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, IntPtr p);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
  public static void AlFrente(IntPtr h) {
    uint yo = GetCurrentThreadId(), otro = GetWindowThreadProcessId(GetForegroundWindow(), IntPtr.Zero);
    AttachThreadInput(yo, otro, true); SetForegroundWindow(h); AttachThreadInput(yo, otro, false);
  }
  [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint c, uint t);
}
'@
[Ventana]::SetProcessDPIAware() | Out-Null
$registro = Join-Path $salida "$Nombre.txt"
$modo = if ($Horario) { '/activity' } else { '/explorer' }
$que = if ($Horario) { "`"$build\ROUTES\$Ruta\ACTIVITIES\$Recorrido.act`"" } else { "`"$build\ROUTES\$Ruta\PATHS\$Recorrido.pat`" `"$build\TRAINS\CONSISTS\$Formacion.con`" $Hora 1 0" }
$argumentos = "/start $modo /LoggingPath=`"$salida`" /LoggingFilename=$Nombre.txt /FullScreen=false /WindowSize=1280x720 /Logging=true $que"
$p = Start-Process "$OpenRails\RunActivity.exe" $argumentos -PassThru

function Capturar($n) {
    $p.Refresh(); $h = $p.MainWindowHandle
    if ($h -eq [IntPtr]::Zero) { "sin ventana"; return }
    $r = New-Object Ventana+R; [Ventana]::GetWindowRect($h, [ref]$r) | Out-Null
    $b = New-Object Drawing.Bitmap ($r.Rr - $r.L), ($r.B - $r.T)
    $g = [Drawing.Graphics]::FromImage($b); $dc = $g.GetHdc()
    [Ventana]::PrintWindow($h, $dc, 2) | Out-Null   # 2: incluye lo dibujado con Direct3D
    $g.ReleaseHdc($dc); $g.Dispose()
    $f = Join-Path $salida "${Nombre}_$n.png"; $b.Save($f); $b.Dispose(); "captura $f"
}
function Pulsar($t) {
    # Solo se escribe si la ventana del simulador está al frente: nunca en otro programa.
    $h = $p.MainWindowHandle
    if ([Ventana]::GetForegroundWindow() -ne $h) { [Ventana]::AlFrente($h); Start-Sleep -Milliseconds 300 }
    if ([Ventana]::GetForegroundWindow() -ne $h) { "la ventana no está al frente: no se envió '$t'"; return }
    $ms = 120; if ($t -match '^(.+)\+(\d+)$') { $t = $Matches[1]; $ms = [int]$Matches[2] }
    $codigos = @(); $nombres = @{ SHIFT = 0x10; CTRL = 0x11; ALT = 0x12; ESC = 0x1B; HOME = 0x24; END = 0x23; ARRIBA = 0x26; ABAJO = 0x28; IZQ = 0x25; DER = 0x27; F5 = 0x74; F9 = 0x78; F1 = 0x70; F10 = 0x79; F6 = 0x75; PUNTO = 0xBE; COMA = 0xBC; ENIE = 0xBA; REPAG = 0x21; AVPAG = 0x22 }
    foreach ($k in $t -split '-') { $codigos += if ($nombres.ContainsKey($k)) { $nombres[$k] } else { [int][char]$k.ToUpper() } }
    foreach ($c in $codigos) { $ext = if ($c -ge 0x21 -and $c -le 0x28) { 1 } else { 0 }; [Ventana]::keybd_event($c, [Ventana]::MapVirtualKey($c, 0), $ext, [UIntPtr]::Zero) }
    Start-Sleep -Milliseconds $ms
    [array]::Reverse($codigos)
    foreach ($c in $codigos) { $ext = if ($c -ge 0x21 -and $c -le 0x28) { 3 } else { 2 }; [Ventana]::keybd_event($c, [Ventana]::MapVirtualKey($c, 0), $ext, [UIntPtr]::Zero) }
}
try {
    if ($p.WaitForExit($Espera * 1000)) { "Open Rails se cerró solo (código $($p.ExitCode))" }
    else {
        Capturar 0
        $i = 1
        foreach ($t in ($Teclas -split ',' | Where-Object { $_ })) {
            if ($t -match '^w(\d+)$') { Start-Sleep -Seconds ([int]$Matches[1]) } else { Pulsar $t; Start-Sleep -Milliseconds 700 }
            Capturar $i; $i++
        }
    }
} finally { if (!$p.HasExited) { Stop-Process -Id $p.Id } }
$texto = Get-Content $registro -Encoding UTF8
$desde = ($texto | Select-String '^Mode ').LineNumber | Select-Object -Last 1
$texto | Select-Object -Skip $desde | Where-Object { $_ -match 'Error|Warning|Exception|en Orts' } | Select-Object -First 25 | ForEach-Object { $_.Substring(0, [Math]::Min(230, $_.Length)) }
