# Collects the verification evidence of a story. Read-only: it never modifies files.
param(
  [string]$Historia = ""
)
$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
Set-Location $root
$python = Join-Path $root ".venv\Scripts\python.exe"

function Get-Passed([string[]]$pytestArgs) {
  $out = & $python -m pytest @pytestArgs -p no:cacheprovider 2>&1 | Out-String
  $m = [regex]::Match($out, "\d+ (passed|failed)[^\r\n]*")
  if ($m.Success) { return $m.Value } else { return "sin resultado" }
}

$branch = (git branch --show-current).Trim()
if (-not $Historia) { $Historia = "la rama $branch" }
$uncommitted = @(git status --short)
$changed = @(git diff --name-only main...HEAD)
$testFiles = @($changed | Where-Object { $_ -like "tests/test_*.py" })

try {
  & (Join-Path $root "scripts\check.ps1") *> $null
  $check = "Todo correcto"
} catch {
  $check = "Falló: " + $_.Exception.Message
}

if ($testFiles.Count -gt 0) {
  $storyTests = (Get-Passed $testFiles) + " (" + ($testFiles -join ", ") + ")"
} else {
  $storyTests = "ningún archivo de tests cambiado en esta rama"
}
$allTests = Get-Passed @()

if ($uncommitted.Count -eq 0) { $status = "ninguno" } else { $status = ($uncommitted -join "; ") }

Write-Output "## Evidencias de $Historia"
Write-Output ""
Write-Output "| Evidencia | Resultado |"
Write-Output "|---|---|"
Write-Output "| Rama | $branch |"
Write-Output "| Archivos sin commit | $status |"
Write-Output "| Archivos cambiados respecto a main | $($changed.Count) |"
Write-Output "| Verificación completa (check.ps1) | $check |"
Write-Output "| Tests de la historia | $storyTests |"
Write-Output "| Tests en total | $allTests |"