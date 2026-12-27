#requires -Version 5.1
<#
Shinjuku Station Shorts - Windows PowerShell pipeline helper.

Examples:
  .\run_all.ps1 -Step build
  .\run_all.ps1 -Step narration
  .\run_all.ps1 -Step audio
  .\run_all.ps1 -Step overlays
  .\run_all.ps1 -Step final-render          # resumes automatically (skips existing frames)
  .\run_all.ps1 -Step final-render -Overwrite
  .\run_all.ps1 -Step final-post            # narration + overlays + 1080p mux
  .\run_all.ps1 -Step all                   # full pipeline from scratch (long)
  .\run_all.ps1 -Step preview-render
  .\run_all.ps1 -Step preview-mux
#>
param(
    [ValidateSet('build', 'narration', 'audio', 'overlays', 'stills', 'preview-render', 'preview-mux', 'final-render', 'final-post', 'all')]
    [string]$Step = 'final-post',
    [string]$Blender = '',
    [string]$Python = 'python',
    [int]$Samples = 4,
    [switch]$Overwrite
)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

if (-not $Blender) {
    $portable = Join-Path $PSScriptRoot 'tools\blender-4.5.18-windows-x64\blender.exe'
    if (Test-Path -LiteralPath $portable) { $Blender = $portable } else { $Blender = 'blender' }
}

function Invoke-Tool {
    param([string]$Exe, [string[]]$ArgList)
    Write-Host "`n>>> $Exe $($ArgList -join ' ')" -ForegroundColor Cyan
    & $Exe @ArgList
    if ($LASTEXITCODE -ne 0) { throw "Command failed with exit code $LASTEXITCODE" }
}

function Invoke-Stage {
    param([string]$Name)
    switch ($Name) {
        'build' {
            Invoke-Tool $Blender @('-b', '--factory-startup', '-P', 'scripts\build_shorts.py', '--', '--mode', 'build', '--samples', "$Samples")
        }
        'narration' {
            Invoke-Tool $Python @('scripts\make_narration.py', '--engine', 'edge', '--voice', 'nanami')
        }
        'audio' {
            Invoke-Tool $Python @('scripts\postprocess.py', '--stage', 'audio')
        }
        'overlays' {
            Invoke-Tool $Python @('scripts\postprocess.py', '--stage', 'overlays')
        }
        'stills' {
            Invoke-Tool $Blender @('-b', '--factory-startup', '-P', 'scripts\build_shorts.py', '--', '--mode', 'stills', '--res', '540x960', '--samples', '6', '--outdir', 'output\previews')
        }
        'preview-render' {
            Invoke-Tool $Blender @('-b', '--factory-startup', '-P', 'scripts\build_shorts.py', '--', '--mode', 'render', '--res', '360x640', '--samples', '4', '--outdir', 'output\preview_360')
        }
        'preview-mux' {
            Invoke-Stage 'audio'
            Invoke-Stage 'overlays'
            Invoke-Tool $Python @('scripts\postprocess.py', '--stage', 'mux', '--frames-dir', 'output\preview_360', '--out', 'output\preview_360_with_audio.mp4', '--res', '360x640', '--crf', '24', '--preset', 'veryfast')
        }
        'final-render' {
            $a = @('-b', '--factory-startup', '-P', 'scripts\build_shorts.py', '--', '--mode', 'render', '--res', '1080x1920', '--samples', "$Samples", '--outdir', 'output\frames_final')
            if ($Overwrite) { $a += '--overwrite' }
            Invoke-Tool $Blender $a
        }
        'final-post' {
            Invoke-Tool $Python @('scripts\postprocess.py', '--stage', 'all', '--frames-dir', 'output\frames_final', '--out', 'output\shinjuku_shorts_1080x1920.mp4', '--res', '1080x1920', '--crf', '17', '--preset', 'slow')
        }
        'all' {
            Invoke-Stage 'build'
            Invoke-Stage 'narration'
            Invoke-Stage 'audio'
            Invoke-Stage 'overlays'
            Invoke-Stage 'final-render'
            Invoke-Stage 'final-post'
        }
    }
}

Invoke-Stage $Step
Write-Host "`nDone: $Step" -ForegroundColor Green
