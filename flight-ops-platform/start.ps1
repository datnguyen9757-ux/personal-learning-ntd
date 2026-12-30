# Chạy sản phẩm: backend (API_PORT, mặc định 8000) + frontend (FRONTEND_PORT, mặc định 5173).
# -Autopilot : bật TICKET_AUTOPILOT (user báo lỗi -> orchestrator tự sửa ở nhánh agent/*, chờ admin duyệt).
# -Sample : nạp dữ liệu MẪU (source='sample') + vài issue/lỗi để thử orchestrator. KHÔNG phải dữ liệu thật.
param([switch]$Sample, [switch]$Autopilot, [int]$ApiPort = 8000, [int]$FrontPort = 5173)
$root = $PSScriptRoot
$py = Join-Path $root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) { python -m venv "$root\backend\.venv"; & $py -m pip install -r "$root\backend\requirements.txt" }
if (-not (Test-Path "$root\frontend\node_modules")) { Push-Location "$root\frontend"; npm install; Pop-Location }
if (-not (Test-Path "$root\.env")) { Copy-Item "$root\.env.example" "$root\.env"; Write-Host "Đã tạo .env từ .env.example:" }
if ($Autopilot) { $env:TICKET_AUTOPILOT = 'true' }   # orchestrator tự nhận ticket (docs/DEMO-AUTOFIX.md)
$env:PYTHONPATH = "$root\backend;$root"
Start-Process -WindowStyle Minimized $py -ArgumentList "-m","uvicorn","app.main:app","--host","127.0.0.1","--port","$ApiPort" -WorkingDirectory "$root\backend"
Start-Sleep 4
if ($Sample) { & $py "$root\scripts\seed_demo.py" }
$env:API_URL = "http://127.0.0.1:$ApiPort"; $env:FRONTEND_PORT = "$FrontPort"
Push-Location "$root\frontend"; npm run dev; Pop-Location
