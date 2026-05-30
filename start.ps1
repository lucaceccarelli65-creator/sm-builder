# SM Builder — avvio backend + frontend
# Eseguire da: C:\Users\186511\OneDrive\Documenti\AI\sm-builder

$root = $PSScriptRoot

# Carica la chiave API se c'è un .env
$envFile = Join-Path $root "backend\.env"
if (Test-Path $envFile) {
    Get-Content $envFile | ForEach-Object {
        if ($_ -match "^\s*([^#][^=]+)=(.*)$") {
            [System.Environment]::SetEnvironmentVariable($matches[1].Trim(), $matches[2].Trim(), "Process")
        }
    }
}

Write-Host "Avvio backend FastAPI..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command",
    "cd '$root\backend'; python -m uvicorn main:app --port 8000"

Start-Sleep 2

Write-Host "Avvio frontend React..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command",
    "cd '$root\frontend'; npm run dev"

Write-Host ""
Write-Host "App disponibile su: http://localhost:5173" -ForegroundColor Green
