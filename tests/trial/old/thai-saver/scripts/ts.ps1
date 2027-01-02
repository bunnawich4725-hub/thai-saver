# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
# The same as ts.sh, for Windows without Git Bash. Plain ASCII only: Windows PowerShell 5.1 misreads other letters here.
$utf8 = New-Object System.Text.UTF8Encoding $false
$OutputEncoding = $utf8
try { [Console]::OutputEncoding = $utf8 } catch { }
$env:PYTHONUTF8 = '1'; $env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONDONTWRITEBYTECODE = '1'
$ask = Join-Path $PSScriptRoot 'ask.py'
$words = @($args | ForEach-Object { if ($_ -is [array]) { $_ -join ',' } else { "$_" } })  # a,b,c arrives as a list
$program = 'Claude Code'
if ($words.Count -and $words[0] -eq '--agent') { $words = @($words | Select-Object -Skip 1); $ask = Join-Path $PSScriptRoot 'agent.py'; $program = 'this program' }  # see agent.py
# The question comes as one text after --asked. It goes on in a variable: a pipe or an argument of Windows PowerShell 5.1 would spoil Thai or quotes.
$typed = $null
if ($words.Count -and $words[0] -eq '--asked') { $typed = ($words | Select-Object -Skip 1) -join ' '; $words = @() }
$places = @('python3', 'python', 'py')
foreach ($root in @("$env:LOCALAPPDATA\Programs\Python", $env:ProgramFiles)) {
  if ($root) { $places += @(Get-ChildItem -Path "$root\Python3*\python.exe" -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName }) }
}
foreach ($p in $places) {
  $works = $false
  try { & $p -c 'import sys; sys.exit(sys.version_info < (3, 8))' 2>$null | Out-Null; $works = $LASTEXITCODE -eq 0 } catch { }
  if ($works) {
    if ($words.Count) { & $p $ask @words } else { $env:THAI_SAVER_ASKED = "$typed "; $null | & $p $ask }  # the space: an empty variable would not exist
    exit 0
  }
}
Write-Output "NO DATA: this computer has no Python 3.8 or newer. Tell the user to install it from python.org (tick 'Add python.exe to PATH'), reopen $program and try again."
exit 0
