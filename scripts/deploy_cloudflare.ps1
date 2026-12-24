param(
    [string]$ProjectName = "kitframe-3d"
)

$ErrorActionPreference = "Stop"
Write-Host "[1/3] Exporting full static web bundle with refs & manual cuts (site/dist)..." -ForegroundColor Cyan
python scripts/export_web.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[2/3] Checking Cloudflare authentication..." -ForegroundColor Cyan
npx --yes wrangler whoami 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Cloudflare 로그인이 필요합니다. 브라우저 창이 열리면 로그인 후 허용을 눌러주세요..." -ForegroundColor Yellow
    npx --yes wrangler login
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Write-Host "[3/3] Deploying site/dist to Cloudflare Pages ($ProjectName)..." -ForegroundColor Cyan
npx --yes wrangler pages deploy site/dist --project-name $ProjectName
