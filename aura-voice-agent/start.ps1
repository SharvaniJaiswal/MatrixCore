# AURA — one-command local start (Windows)
$root = $PSScriptRoot

Write-Host "Starting AURA backend on http://localhost:8000 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "cd '$root\backend'; .\venv\Scripts\activate; uvicorn main:app --reload --port 8000"
)

Start-Sleep -Seconds 2

Write-Host "Starting AURA frontend on http://localhost:5173 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "cd '$root\frontend'; npm run dev"
)

Write-Host ""
Write-Host "Done! Open http://localhost:5173 in Chrome/Edge." -ForegroundColor Green
Write-Host "Make sure backend\.env has your OPENAI_API_KEY and RIME_API_KEY." -ForegroundColor Yellow
