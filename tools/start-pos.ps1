param(
    [ValidateRange(0,65535)][int]$Port = 0,
    [switch]$Pos,
    [switch]$NoBrowser,
    [switch]$Help
)

if ($Help) {
    Write-Host 'SmartCoffee setup'
    Write-Host '  setup.bat                 Mo trang dang nhap SmartCoffee'
    Write-Host '  setup.bat -Pos            Mo thang trang dang nhap nhan vien'
    Write-Host '  setup.bat -Port 8080      Dung cong 8080'
    Write-Host '  setup.bat -NoBrowser      Khoi dong ma khong mo trinh duyet'
    return
}
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location -LiteralPath $root
$server = $null
try {
    $php = Get-Command php -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (!$php) {
        $php = Get-Command 'C:\xampp\php\php.exe' -ErrorAction SilentlyContinue
    }
    if (!$php) { throw 'Can PHP 8.1+ trong PATH hoac C:\xampp\php\php.exe.' }
    # Resolve PHP wrappers (including Herd) to the actual interpreter.
    $binary = & $php.Source -r 'echo PHP_BINARY;'
    if ($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath $binary -PathType Leaf)) { throw 'Khong khoi dong duoc PHP CLI.' }
    & $binary tools/local-pos.php
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    if (!$Port) {
        $listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 0)
        $listener.Start()
        try { $Port = $listener.LocalEndpoint.Port } finally { $listener.Stop() }
    }
    $url = "http://127.0.0.1:$Port"
    $loginUrl = "$url/frontend/login/"
    $launchUrl = if ($Pos) { $loginUrl } else { "$url/" }
    $server = Start-Process -FilePath $binary -ArgumentList @(
        '-d', 'opcache.enable_cli=0', '-S', "127.0.0.1:$Port", 'tools/local-pos.php'
    ) -WorkingDirectory $root -WindowStyle Hidden -PassThru
    $ready = $false
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        Start-Sleep -Milliseconds 200
        if ($server.HasExited) { throw "Khong mo duoc cong $Port." }
        try { $ready = (Invoke-RestMethod "$url/api/health" -TimeoutSec 2).data.status -eq 'ok' } catch { continue }
        if ($ready) { break }
    }
    if (!$ready) { throw 'API SmartCoffee khong phan hoi.' }
    Write-Host "SmartCoffee: $url/"
    Write-Host "Dang nhap nhan vien: $loginUrl"
    Write-Host "Dia chi khoi dong: $launchUrl"
    Write-Host 'Giu cua so nay khi su dung. Nhan Ctrl+C de dung.'
    if (!$NoBrowser) { Start-Process $launchUrl }
    while (!$server.WaitForExit(500)) {}
    if ($server.ExitCode -ne 0) { throw "PHP dung voi ma $($server.ExitCode)." }
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
} finally {
    if ($server -and !$server.HasExited) { $server.Kill() }
}
