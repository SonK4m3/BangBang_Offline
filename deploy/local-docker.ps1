param(
    [ValidateSet('start', 'stop', 'restart', 'status', 'logs')]
    [string]$Action = 'start',
    [int]$Port = 18083,
    [string]$Accounts = $env:BB_PREVIEW_ACCOUNTS
)

$ErrorActionPreference = 'Stop'
$name = 'bangbang-local'
$image = 'bangbang-preview:local'
$volume = 'bangbang-local-data'

function Wait-Healthy([int]$TimeoutSeconds = 120) {
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $response = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/health" -UseBasicParsing -TimeoutSec 3
            if ($response.StatusCode -eq 200 -and $response.Content -match 'bangbang-private') {
                Write-Output "healthy: $($response.Content)"
                Write-Output "open: http://127.0.0.1:$Port/html5/"
                return $true
            }
        } catch { }
        Start-Sleep -Seconds 2
    }
    Write-Warning 'health check timed out; inspect logs with: powershell -File deploy\local-docker.ps1 -Action logs'
    return $false
}

switch ($Action) {
    'start' {
        & docker image inspect $image *> $null
        if ($LASTEXITCODE -ne 0) {
            throw "Docker image '$image' is missing. Build it first: docker build -t $image ."
        }
        $existing = & docker ps -a --filter "name=^/$name$" --format '{{.Names}}'
        if ($existing) {
            & docker start $name *> $null
        } else {
            if (-not $Accounts) {
                throw 'First run needs -Accounts "player1:Password1!,player2:Password2!" (or set BB_PREVIEW_ACCOUNTS).'
            }
            & docker volume create $volume *> $null
            & docker run -d --name $name --restart unless-stopped `
                -p "127.0.0.1:${Port}:8080" `
                -e PORT=8080 `
                -e BB_PREVIEW_MODE=1 `
                -e BB_TRUST_PROXY=0 `
                -e "BB_ALLOWED_ORIGINS=http://127.0.0.1:$Port,http://localhost:$Port" `
                -e "BB_PREVIEW_ACCOUNTS=$Accounts" `
                -e BB_LOGIN_RATE_MAX=30 `
                -e BB_LOGIN_RATE_WINDOW=60 `
                -e BB_LOCAL_ASSETS_ONLY=1 `
                -e BB_GRACEFUL_STOP=1 `
                -v "${volume}:/data" `
                $image *> $null
        }
        Wait-Healthy | Out-Null
    }
    'stop' {
        & docker stop --time 30 $name
        Write-Output 'stopped; the SQLite volume is kept'
    }
    'restart' {
        & docker restart $name
        Wait-Healthy | Out-Null
    }
    'status' {
        & docker ps -a --filter "name=^/$name$" --format '{{.Names}}  {{.Status}}  {{.Ports}}'
        try {
            $response = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/health" -UseBasicParsing -TimeoutSec 3
            Write-Output "health: $($response.Content)"
        } catch {
            Write-Output 'health: unavailable'
        }
    }
    'logs' {
        & docker logs --tail 120 $name
    }
}
