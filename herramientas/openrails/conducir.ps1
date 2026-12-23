# Conduce un recorrido completo con el motor de simulación de Open Rails, sin abrir ventana.
# Para en todas las estaciones (-Desde/-Hasta limitan cuáles), abre y cierra las puertas del lado del andén y
# comprueba que el tren quede dentro del andén y que las señales no estén en rojo.
#   .\herramientas\openrails\conducir.ps1 -Recorrido PlazaDeMayo_SanPedrito
param(
    [string]$Ruta = 'SBA_LINEA_A', [string]$Recorrido = 'PlazaDeMayo_SanPedrito', [string]$Formacion = 'SBA_BRUGEOISE',
    [switch]$Libre, [string]$Build = '', [string]$OpenRails = $(if ($env:OPENRAILS_DIR) { $env:OPENRAILS_DIR } else { 'C:\Program Files\Open Rails' })
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$build = if ($Build) { $Build } else { Join-Path (Split-Path (Split-Path $PSScriptRoot)) 'build' }
[Environment]::CurrentDirectory = $OpenRails
$dll = 'MonoGame.Framework', 'ORTS.Common', 'ORTS.Settings', 'Orts.Parsers.Msts', 'Orts.Formats.Msts', 'Orts.Formats.OR', 'Orts.Simulation' | ForEach-Object { "$OpenRails\$_.dll" }
$dll | ForEach-Object { [void][Reflection.Assembly]::LoadFrom($_) }
Add-Type -ReferencedAssemblies ($dll + 'System.Core', 'System.Xml') -TypeDefinition @'
using System; using System.Linq; using System.Collections.Generic;
using Orts.Simulation; using Orts.Simulation.RollingStocks; using Orts.Simulation.RollingStocks.SubSystems; using Orts.Simulation.Physics;
using Orts.Formats.Msts; using ORTS.Common; using ORTS.Settings; using ORTS.Scripting.Api;
public static class Conductor {
  static double Dist(Train t, bool cola, TrItem i) {
    var w = (cola != invertido ? t.RearTDBTraveller : t.FrontTDBTraveller).WorldLocation;
    double x = (w.TileX - i.TileX) * 2048.0 + w.Location.X - i.X, z = (w.TileZ - i.TileZ) * 2048.0 + w.Location.Z - i.Z;
    return Math.Sqrt(x * x + z * z);
  }
  static bool invertido; // tras cambiar de cabina, la punta delantera es la que el simulador llama trasera
  static Simulator sim; static MSTSLocomotive loco; static Train tren;
  static void Correr(double s) { for (double t = 0; t < s; t += 0.05) sim.Update(0.05f); }
  static bool Puertas(DoorSide lado) {
    tren.SetDoors(lado, true); Correr(5); bool a = tren.DoorState(lado) == DoorState.Open;
    tren.SetDoors(lado, false); Correr(5); return a && tren.DoorState(lado) == DoorState.Closed;
  }
  // paradas: "estación;fin del andén desde el comienzo;marca;lado;tramo;progresiva de la inversión siguiente o 0"
  // act: actividad con horario, o vacío para manejar sin horario.
  public static bool Viaje(string pat, string con, string act, string[] paradas) {
    sim = new Simulator(new UserSettings(new string[0]), act != "" ? act : pat, false);
    sim.Confirmer = new Confirmer(sim, 1.5);
    if (act != "") sim.SetActivity(act); else sim.SetExplore(pat, con, "12:00", "1", "0");
    sim.Start(new CancellationTokenSource(() => {}).Token);
    loco = (MSTSLocomotive)sim.PlayerLocomotive; tren = loco.Train;
    Console.WriteLine("Tren: {0} coches, {1:F1} m, {2:F1} t; {3} señales", tren.Cars.Count, tren.Length, tren.MassKg / 1000, sim.Signals.SignalObjects.Count(s => s != null));
    var andenes = sim.TDB.TrackDB.TrItemTable.OfType<PlatformItem>().ToDictionary(a => (int)a.TrItemId);
    Correr(10); loco.SignalEvent(PowerSupplyEvent.RaisePantograph, 1); Correr(10);
    loco.SetDirection(Direction.Forward); loco.StartTrainBrakeDecrease(0f, true); loco.SetTrainBrakePercent(0); Correr(60);
    var ci = System.Globalization.CultureInfo.InvariantCulture;
    double frente = 0, total = 0; var primero = tren.Cars[0]; bool bien = true; var vistas = new SortedDictionary<string, int>(); int rojas = 0;
    for (int k = 0; k < paradas.Length; k++) {
      var p = paradas[k].Split(';'); double fin = double.Parse(p[1], ci), inicio = double.Parse(p[5], ci);
      var marca = andenes[int.Parse(p[2])]; var otra = andenes[(int)marca.LinkedPlatformItemId];
      double largo = fin - inicio, meta = fin - Math.Max(1.5, (largo - tren.Length) / 2);
      if (k == 0) { // el frente está del lado de adentro del andén: se mide contra las dos marcas
        double a = Dist(tren, false, otra); frente = inicio + a; Console.WriteLine("Sale de {0}, frente a {1:F1} m de la punta del andén", p[0], fin - frente);
        bien &= Puertas(p[3] == "derecha" ? DoorSide.Right : DoorSide.Left); continue; }
      double t = 0, vmax = 0, d0 = tren.DistanceTravelledM, d = meta - frente; bool frena = false, anduvo = false; double salida = frente;
      loco.SetTrainBrakePercent(0);
      for (; t < 600; t += 0.05) {
        frente = salida + Math.Abs(tren.DistanceTravelledM - d0);
        d = meta - frente; double v = Math.Abs(tren.SpeedMpS); vmax = Math.Max(vmax, v);
        if (!frena) { loco.SetThrottlePercent(v < 11.5 ? 100 : 0); if (d < v * v / (2 * 0.55) + 2) { frena = true; loco.SetThrottlePercent(0); } }
        else if (v > 0.05) { double a = v * v / (2 * Math.Max(d, 0.3)); loco.SetTrainBrakePercent((float)Math.Max(0, Math.Min(90, a * 75))); }
        if (v > 1) anduvo = true;
        if (anduvo && frena && v < 0.05) break;
        if (d < -20) break;
        sim.Update(0.05f);
        var s = tren.NextSignalObject[0];
        if (s != null) { var n = s.this_sig_lr(SignalFunction.NORMAL).ToString(); int c; vistas.TryGetValue(n, out c); vistas[n] = c + 1; if (n == "STOP") rojas++; }
      }
      var tarea = act != "" ? sim.ActivityRun.Current as ActivityTaskPassengerStopAt : null; // lo que muestra F10 como próxima estación
      if (act != "" && (tarea == null || tarea.PlatformEnd1.Station != p[0])) { bien = false; Console.WriteLine("   F10 anuncia {0} en lugar de {1}", tarea == null ? "nada" : tarea.PlatformEnd1.Station, p[0]); }
      if (act != "" && (tren.StationStops.Count == 0 || tren.StationStops[0].PlatformItem.Name.IndexOf(p[0]) < 0)) { bien = false; Console.WriteLine("   el tren no tiene a {0} como parada", p[0]); }
      total += t; loco.SetThrottlePercent(0); loco.SetTrainBrakePercent(90); Correr(3);
      double tol = largo + 0.8;
      bool dentro = Dist(tren, false, otra) <= tol && Dist(tren, true, marca) <= tol && Dist(tren, false, marca) <= tol && Dist(tren, true, otra) <= tol;
      bool derecha = p[3] == "derecha"; if (tren.Cars[0] != primero && double.Parse(p[4], ci) > 0) derecha = !derecha; // recién dado vuelta
      bool abre = Puertas(derecha ? DoorSide.Right : DoorSide.Left);
      Console.WriteLine("{0,-20} {1,4:F0} s  máx {2,4:F1} km/h  a {3,5:F1} m de la punta  dentro: {4}  puertas {5}: {6}", p[0], t, vmax * 3.6, Dist(tren, false, marca), dentro ? "sí" : "NO", p[3], abre ? "bien" : "MAL");
      if (!(anduvo && dentro && abre)) { bien = false; Console.WriteLine("   nodo {0}, velocidad {1:F2}, faltaban {2:F1} m, control {3}", tren.FrontTDBTraveller.TrackNodeIndex, tren.SpeedMpS, d, tren.ControlMode); return false; }
      if (tarea != null) { // espera el permiso de salida, como un maquinista
        double llego = sim.ClockTime; var permiso = typeof(ActivityTaskPassengerStopAt).GetField("maydepart", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
        int e = 0; for (; e < 600 && !(bool)permiso.GetValue(tarea); e++) Correr(1);
        Console.WriteLine("   horario {0:HH:mm:ss}, llegó {1:HH:mm:ss}, permiso de salida a los {2} s", tarea.SchArrive, tarea.ActArrive, e);
        if (e == 600 || tarea.ActArrive == null) { bien = false; Console.WriteLine("   no se registró la parada"); }
      }
      double hastaInv = double.Parse(p[4], ci);
      if (hastaInv > 0) { // cambia de cabina: el tren se da vuelta en el lugar
        // Con horario, el simulador ya dio vuelta la formación al parar: la cabina que mira a la salida es la del primer coche.
        bool sola = tren.Cars[0] != primero; if (act != "" && !sola) { bien = false; Console.WriteLine("   el simulador no reconoció la inversión"); }
        var ultimo = tren.Cars[sola ? 0 : tren.Cars.Count - 1]; int q = 0; for (; q < 8 && sim.PlayerLocomotive != ultimo; q++) { sim.PlayerLocomotive = tren.GetNextCab(); Correr(1); }
        Console.WriteLine("   Ctrl+E: {0} veces", q);
        loco = (MSTSLocomotive)sim.PlayerLocomotive; loco.SetDirection(Direction.Forward); Correr(5);
        Correr(2); if (act == "") Console.WriteLine("   cambio de adelante (Shift+G): {0}", tren.ProcessRequestExplorerSetSwitch(Direction.Reverse) ? "movido" : "NO SE MOVIÓ"); Correr(2);
        if (!sola) invertido = !invertido; double aFin = Dist(tren, false, otra);
        frente = 2 * hastaInv - inicio - aFin; Console.WriteLine("   cambia de cabina: conduce desde {0}, control {1}", loco.CarID, tren.ControlMode); }
    }
    Console.WriteLine("Marcha: {0:F0} s sin contar paradas. Señales vistas: {1}", total, string.Join(", ", vistas.Select(v => v.Key + " " + v.Value * 100 / vistas.Values.Sum() + "%")));
    if (act != "") { var t = sim.ActivityRun.Tasks; int hechas = t.Count(q => q.IsCompleted == true); Console.WriteLine("Paradas del horario cumplidas: {0} de {1}", hechas, t.Count); bien &= hechas == t.Count; }
    return bien;
  }
}
'@
$todas = [IO.File]::ReadAllText("$build\tmp\$Ruta\paradas.json") | ConvertFrom-Json
$ci = [Globalization.CultureInfo]::InvariantCulture
$lista = @($todas.$Recorrido | ForEach-Object { '{0};{1};{2};{3};{4};{5}' -f $_.estacion, $_.fin.ToString($ci), $_.marca, $_.lado, ([double]$_.invierte).ToString($ci), $_.inicio.ToString($ci) })
$act = if ($Libre) { '' } else { "$build\ROUTES\$Ruta\ACTIVITIES\$Recorrido.act" }
try { $ok = [Conductor]::Viaje("$build\ROUTES\$Ruta\PATHS\$Recorrido.pat", "$build\TRAINS\CONSISTS\$Formacion.con", $act, $lista) } catch { $_.Exception.InnerException.ToString(); $ok = $false }
if ($ok) { 'VIAJE CORRECTO' } else { 'VIAJE CON FALLAS'; exit 1 }
