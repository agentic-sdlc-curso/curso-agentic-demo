# Collects the data of the current branch to draft a pull request description.
# Read-only: it never modifies files.
$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
Set-Location $root

$branch = (git branch --show-current).Trim()
$commits = @(git log --oneline main..HEAD)
$stat = @(git diff --stat main...HEAD)
$uncommitted = @(git status --short)

Write-Output "## Datos de la rama $branch"
Write-Output ""
Write-Output "### Commits respecto a main: $($commits.Count)"
if ($commits.Count -eq 0) { Write-Output "(ninguno)" } else { $commits | ForEach-Object { Write-Output "- $_" } }
Write-Output ""
Write-Output "### Archivos cambiados respecto a main"
if ($stat.Count -eq 0) { Write-Output "(ninguno)" } else { $stat | ForEach-Object { Write-Output "    $_" } }
Write-Output ""
Write-Output "### Archivos sin commit (no entran en la PR)"
if ($uncommitted.Count -eq 0) { Write-Output "(ninguno)" } else { $uncommitted | ForEach-Object { Write-Output "- $_" } }