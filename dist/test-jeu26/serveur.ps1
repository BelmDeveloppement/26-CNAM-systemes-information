# Petit serveur local pour les pages de test du jeu 26 (port 8765, autorisé par le relais)
$root = $PSScriptRoot
$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add("http://localhost:8765/")
$listener.Start()
Write-Host "Serveur lance sur http://localhost:8765/ - ne pas fermer cette fenetre pendant le test."
while ($listener.IsListening) {
  $ctx = $listener.GetContext()
  $nom = $ctx.Request.Url.AbsolutePath.TrimStart('/')
  if ($nom -eq '') { $nom = 'tdc-test.html' }
  $chemin = Join-Path $root $nom
  if ((Test-Path $chemin -PathType Leaf) -and ($nom -match '^[A-Za-z0-9._-]+$')) {
    $octets = [System.IO.File]::ReadAllBytes($chemin)
    $ctx.Response.ContentType = 'text/html; charset=utf-8'
    $ctx.Response.OutputStream.Write($octets, 0, $octets.Length)
  } else {
    $ctx.Response.StatusCode = 404
  }
  $ctx.Response.Close()
}
