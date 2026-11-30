param([string]$out)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$paises = 'ARG;BOL;BRA;CHL;COL;CRI;DOM;ECU;GTM;HND;MEX;NIC;PAN;PER;PRY;SLV;URY;LCN'
$ind = @(
  'NY.GDP.MKTP.KD.ZG',  # crecimiento PIB real %
  'NY.GDP.PCAP.PP.KD',  # PIB per capita PPA, USD constantes 2021
  'NY.GDP.MKTP.CD',     # PIB USD corrientes
  'FP.CPI.TOTL.ZG',     # inflacion IPC %
  'SL.UEM.TOTL.ZS',     # desempleo % (OIT modelado)
  'BN.CAB.XOKA.GD.ZS',  # cuenta corriente % PIB
  'NE.EXP.GNFS.ZS',     # exportaciones % PIB
  'BX.KLT.DINV.WD.GD.ZS', # IED entrada neta % PIB
  'SP.POP.TOTL'         # poblacion
)
$filas = New-Object System.Collections.Generic.List[string]
$filas.Add('pais_iso3,pais,indicador_codigo,indicador,anio,valor')
foreach ($i in $ind) {
  $u = "https://api.worldbank.org/v2/country/$paises/indicator/${i}?date=2000:2024&format=json&per_page=20000"
  $r = Invoke-RestMethod -Uri $u -Headers @{ 'User-Agent' = 'data-download' }
  foreach ($x in $r[1]) {
    $nombre = $x.country.value -replace '"', ''
    $indn = $x.indicator.value -replace '"', ''
    $v = if ($null -eq $x.value) { '' } else { [string]::Format([cultureinfo]::InvariantCulture, '{0}', $x.value) }
    $filas.Add("$($x.countryiso3code),""$nombre"",$($x.indicator.id),""$indn"",$($x.date),$v")
  }
  "$i -> $($r[1].Count) filas (ultima actualizacion: $($r[0].lastupdated))"
}
[IO.File]::WriteAllLines($out, $filas, (New-Object Text.UTF8Encoding $false))
"Total: $($filas.Count - 1) filas"
