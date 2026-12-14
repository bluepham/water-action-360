$ErrorActionPreference = "Stop"
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  DAY DU AN WATER ACTION 360 LEN GITHUB & RENDER.COM" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "[!] May chua cai Git tren PATH. Dang thu cai Git qua winget..." -ForegroundColor Yellow
    winget install --id Git.Git -e --source winget
    $env:Path += ";C:\Program Files\Git\cmd"
}

$RepoUrl = Read-Host "Nhap link GitHub Repository trống cua ban (VD: https://github.com/ten-ban/water-action-360.git)"
if (-not $RepoUrl) {
    Write-Host "Ban chua nhap link GitHub Repo. Hay tao 1 repo moi tai https://github.com/new roi chay lai script nay!" -ForegroundColor Red
    exit 1
}

Set-Location $PSScriptRoot
if (-not (Test-Path ".git")) {
    git init
    git branch -M main
}

git add .
git commit -m "Deploy WATER ACTION 360 Full-Stack STEM Platform to Render"
git remote remove origin 2>$null
git remote add origin $RepoUrl
git push -u origin main --force

Write-Host "`n[OK] Da day ma nguon len GitHub thanh cong!" -ForegroundColor Green
Write-Host "Dang mo trang Render Blueprint de ban bam 'Apply' 1 cham..." -ForegroundColor Cyan
Start-Process "https://dashboard.render.com/select-repo?type=blueprint"
