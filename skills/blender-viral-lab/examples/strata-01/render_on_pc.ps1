# STRATA-01 one-click render for Windows (called by RENDER_ON_MY_PC.bat).
# Builds the scene, configures Cycles for your NVIDIA GPU (OptiX), benchmarks, renders all 300 frames
# with checksummed resume, makes the audio and encodes the MP4. Run it again any time to resume.
param([string]$Blender = "", [switch]$Rebuild, [switch]$SkipBenchmark, [switch]$Preview)
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

# Keep the PC awake while this window runs (no permanent power-setting change).
Add-Type -Namespace Win -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'
try { [void][Win.Power]::SetThreadExecutionState([uint32]2147483649) } catch { Write-Host "(Could not set keep-awake; set Sleep to Never manually)" }   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED (decimal: PS 5.1 reads 0x8... as negative Int32)

function Say($m) { Write-Host "`n== $m" -ForegroundColor Cyan }

# 1. Find Blender (4.2 LTS .. 5.x)
if (-not $Blender) {
  $cands = @("C:\blender\blender.exe") + (Get-ChildItem "C:\Program Files\Blender Foundation\*\blender.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | ForEach-Object FullName)
  $Blender = $cands | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $Blender -or -not (Test-Path $Blender)) { throw "Blender not found. Run: RENDER_ON_MY_PC.bat -Blender 'C:\path\to\blender.exe'" }
$ver = (& $Blender --version | Select-Object -First 1)
Say "Using $Blender ($ver)"
$Py = Get-ChildItem (Split-Path $Blender) -Recurse -Filter python.exe -ErrorAction SilentlyContinue | Where-Object { $_.FullName -match '\\python\\bin\\' } | Select-Object -First 1 -ExpandProperty FullName
if (-not $Py) { $Py = "python" }

# 2. GPU check
try { $gpu = (& nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv,noheader) } catch { $gpu = "nvidia-smi not found" }
Say "GPU: $gpu"
Write-Host "Tip: close other GPU apps (Blender windows, games, ChatGPT/Codex desktop, overlays) for the fastest, safest render."

# 3. Build scene (once)
$stale = (Test-Path "strata.blend") -and ((Get-Item "build_strata.py").LastWriteTime -gt (Get-Item "strata.blend").LastWriteTime)
if ($stale) { Say "build_strata.py is newer than strata.blend - rebuilding the scene"; Remove-Item -Recurse -Force "frames", "frames_preview", "benchmarks" -ErrorAction SilentlyContinue }
if ($Rebuild -or $stale -or -not (Test-Path "strata.blend")) {
  Say "Building scene (downloads free CC0 textures from Poly Haven if needed)"
  & $Blender -b --factory-startup --python build_strata.py -- --out strata.blend
  if ($LASTEXITCODE -ne 0 -or -not (Test-Path "strata.blend")) { throw "Scene build failed - see messages above." }
}

$prof = if ($Preview) { "preview" } else { "final" }
$frames = if ($Preview) { "frames_preview" } else { "frames" }

# 4. Benchmark + forecast
if (-not $SkipBenchmark -and -not (Test-Path "$frames\manifest.json")) {
  Say "Benchmarking 2 frames at exact $prof settings"
  & $Blender -b --factory-startup strata.blend --python render_kit.py -- benchmark --profile $prof --frames 90,210 --out benchmarks
  if (-not (Test-Path "benchmarks\benchmark.json")) { throw "Benchmark failed - see the Blender messages above, then send them to Claude." }
  $b = Get-Content benchmarks\benchmark.json | ConvertFrom-Json
  Say ("Backend: {0}  |  {1} s/frame  |  forecast {2} h for 300 frames  |  VRAM used {3} MB" -f $b.gpu.backend, $b.mean_s, $b.forecast_full_hours, $b.vram_used_mb_after)
  if ($b.gpu.backend -eq "CPU") { Write-Host "WARNING: no GPU backend found - update your NVIDIA driver. Rendering on CPU will be very slow." -ForegroundColor Yellow }
  if ($b.forecast_full_hours -gt 8) {
    $ans = Read-Host "Forecast is over 8 hours. Continue anyway? (y/n)"
    if ($ans -ne "y") { exit 1 }
  }
}

# 5. Render all frames (rerun = resume; only missing/corrupt frames are rendered)
Say "Rendering 300 frames ($prof). Safe to stop with Ctrl+C and rerun to resume."
$t0 = Get-Date
& $Blender -b --factory-startup strata.blend --python render_kit.py -- render --profile $prof --frames 1-300 --out $frames --batch 10
& $Py render_kit.py verify --out $frames --frames 1-300 | Select-Object -Last 3
if ($LASTEXITCODE -ne 0) { throw "Frame verification failed - rerun this script to re-render missing/corrupt frames." }
$mins = [math]::Round(((Get-Date) - $t0).TotalMinutes, 1)

# 6. Audio (draft synthesized Foley from events.json) + encode with Blender's built-in FFmpeg
Say "Building audio"
& $Py make_audio.py
New-Item -ItemType Directory -Force output | Out-Null
$mp4 = if ($Preview) { "output\STRATA-01_preview.mp4" } else { "output\STRATA-01_final.mp4" }
Say "Encoding $mp4"
& $Blender -b --factory-startup --python encode_video.py -- $frames $mp4 audio.wav 30
Copy-Item "$frames\0280.png" "output\poster_f280.png" -Force

$report = @"
# STRATA-01 render report
- Blender: $ver
- GPU: $gpu
- Profile: $prof
- Render wall time this session: $mins min
- Output: $mp4
- Benchmark: see benchmarks\benchmark.json ; per-frame times in $frames\manifest.json
- Audio: DRAFT synthesized Foley (replace with licensed takes via cues.json for final)
"@
$report | Out-File -Encoding utf8 output\render_report.md
Say "DONE -> $mp4  (report: output\render_report.md)"
try { [void][Win.Power]::SetThreadExecutionState([uint32]2147483648) } catch {}
