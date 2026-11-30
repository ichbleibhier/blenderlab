# satisfy.exe factory runner (Windows PowerShell 5.1+). Renders every job in jobs\ that has no finished MP4,
# pulls new jobs from GitHub between videos, and keeps going until you create a file named STOP in this folder.
# Started by RUN_FACTORY.bat. Safe to close at any time: rerun to resume (finished frames are kept).
param([string]$Blender = "", [switch]$Once, [int]$IdleMinutes = 30, [int]$MaxFails = 2)
$ErrorActionPreference = "Continue"
$env:PYTHONUNBUFFERED = "1"     # show Blender progress lines live (piped stdout is otherwise buffered)
Set-Location -Path $PSScriptRoot
New-Item -ItemType Directory -Force work, output | Out-Null
$Log = Join-Path $PSScriptRoot "factory.log"
function Say($m) { $line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm"), $m; Write-Host $line -ForegroundColor Cyan; Add-Content -Path $Log -Value $line }

# keep the PC awake while this window runs (decimal flags: PS 5.1 reads 0x8... as negative)
Add-Type -Namespace Win -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'
try { [void][Win.Power]::SetThreadExecutionState([uint32]2147483649) } catch { Write-Host "(Could not set keep-awake; set Sleep to Never manually)" }

if (-not $Blender) {
  $cands = @("C:\blender\blender.exe") + (Get-ChildItem "C:\Program Files\Blender Foundation\*\blender.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | ForEach-Object FullName)
  $Blender = $cands | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $Blender -or -not (Test-Path $Blender)) { Say "Blender not found. Run: RUN_FACTORY.bat -Blender 'C:\path\to\blender.exe'"; exit 1 }
$Py = Get-ChildItem (Split-Path $Blender) -Recurse -Filter python.exe -ErrorAction SilentlyContinue | Where-Object { $_.FullName -match '\\python\\bin\\' } | Select-Object -First 1 -ExpandProperty FullName
if (-not $Py) { $Py = "python" }
$Assets = Join-Path $PSScriptRoot ".assets_cache"
Say ("Factory started. Blender: {0}" -f $Blender)

function Render-Job($job) {
  $id = $job.Name
  $meta = Get-Content (Join-Path $job.FullName "job.json") -Raw | ConvertFrom-Json
  $frames = [int]$meta.frames; $fps = [int]$meta.fps
  $work = Join-Path $PSScriptRoot ("work\" + $id)
  $outDir = Join-Path $PSScriptRoot ("output\" + $id)
  New-Item -ItemType Directory -Force $work, $outDir | Out-Null
  $blend = Join-Path $work "scene.blend"
  $build = Join-Path $job.FullName "build.py"
  if (-not (Test-Path $blend) -or ((Get-Item $build).LastWriteTime -gt (Get-Item $blend).LastWriteTime)) {
    Say "[$id] building scene"
    Remove-Item -Recurse -Force (Join-Path $work "frames") -ErrorAction SilentlyContinue
    & $Blender -b --factory-startup --python $build -- --out $blend --assets $Assets 2>&1 | Select-String -Pattern "BUILD_OK|Error|Traceback" | ForEach-Object { Write-Host $_ }
    if (-not (Test-Path $blend)) { throw "scene build failed" }
  }
  Copy-Item (Join-Path $job.FullName "sounds.json") $work -Force
  $fdir = Join-Path $work "frames"
  Say "[$id] rendering $frames frames (resumes automatically)"
  & $Blender -b --factory-startup $blend --python (Join-Path $PSScriptRoot "tools\render_kit.py") -- render --profile final --frames ("1-" + $frames) --out $fdir --batch 10 2>&1 | Select-String -Pattern "^VLAB|Error|Traceback" | ForEach-Object { Write-Host $_ }
  & $Py (Join-Path $PSScriptRoot "tools\render_kit.py") verify --out $fdir --frames ("1-" + $frames) | Out-Null
  if ($LASTEXITCODE -ne 0) { throw "frame verification failed (rerun resumes)" }
  & $Py (Join-Path $PSScriptRoot "tools\make_audio.py") $work | ForEach-Object { Write-Host $_ }
  $mp4 = Join-Path $outDir ($id + ".mp4")
  & $Blender -b --factory-startup --python (Join-Path $PSScriptRoot "tools\encode_video.py") -- $fdir $mp4 (Join-Path $work "audio.wav") $fps 2>&1 | Select-String -Pattern "ENCODE_OK|WARNING|Error" | ForEach-Object { Write-Host $_ }
  if (-not (Test-Path $mp4)) { throw "encode failed" }
  $poster = "{0:D4}.png" -f [int]([math]::Floor($frames * 0.93))
  if (Test-Path (Join-Path $fdir $poster)) { Copy-Item (Join-Path $fdir $poster) (Join-Path $outDir "poster.png") -Force }
  $tags = ($meta.hashtags -join " ")
  $caption = "{0}`r`n{1}`r`n`r`nTitle: {2}`r`nDisclose as CGI / AI-assisted where the platform asks." -f $meta.caption, $tags, $meta.title
  Set-Content -Path (Join-Path $outDir "caption.txt") -Value $caption
  Copy-Item (Join-Path $fdir "manifest.json") (Join-Path $outDir "render_manifest.json") -Force
  # free disk: frames and caches are no longer needed once the MP4 exists (scene.blend is kept)
  Remove-Item -Recurse -Force $fdir, (Join-Path $work "cache") -ErrorAction SilentlyContinue
  Say "[$id] DONE -> $mp4"
  try { & $Py (Join-Path $PSScriptRoot "post\publish.py") $id | ForEach-Object { Write-Host $_ } } catch { Say "[$id] phone publish skipped: $($_.Exception.Message)" }
}

while ($true) {
  if (Test-Path (Join-Path $PSScriptRoot "STOP")) { Say "STOP file found - stopping."; break }
  if (Test-Path (Join-Path $PSScriptRoot ".git")) {
    try { git -C $PSScriptRoot pull --ff-only 2>&1 | ForEach-Object { Write-Host $_ } } catch { Say "git pull failed (will retry later)" }
  }
  $did = $false
  $jobs = Get-ChildItem (Join-Path $PSScriptRoot "jobs") -Directory | Sort-Object Name
  foreach ($job in $jobs) {
    if (Test-Path (Join-Path $PSScriptRoot "STOP")) { break }
    $id = $job.Name
    if (Test-Path (Join-Path $PSScriptRoot ("output\" + $id + "\" + $id + ".mp4"))) { continue }
    if (-not (Test-Path (Join-Path $job.FullName "job.json"))) { continue }
    $failFile = Join-Path $PSScriptRoot ("work\" + $id + ".fails")
    $fails = 0
    if (Test-Path $failFile) { $fails = [int](Get-Content $failFile) }
    if ($fails -ge $MaxFails) { continue }
    try {
      $t0 = Get-Date
      Render-Job $job
      Say ("[{0}] took {1} min" -f $id, [math]::Round(((Get-Date) - $t0).TotalMinutes, 1))
      $did = $true
    } catch {
      $fails += 1; Set-Content -Path $failFile -Value $fails
      Say ("[{0}] FAILED ({1}/{2}): {3}" -f $id, $fails, $MaxFails, $_.Exception.Message)
    }
  }
  # catch-up: publish any finished video that is not on the phone site yet (e.g. rendered by an older runner)
  try { & $Py (Join-Path $PSScriptRoot "post\publish.py") | ForEach-Object { Write-Host $_ } } catch { }
  if ($Once) { break }
  if (-not $did) { Say "Nothing new to render. Checking again in $IdleMinutes min (create a STOP file to quit)."; Start-Sleep -Seconds ($IdleMinutes * 60) }
}
try { [void][Win.Power]::SetThreadExecutionState([uint32]2147483648) } catch {}
Say "Factory stopped. Finished videos are in the output folder."
