# Runs forge.py with a Python that has what the kit needs: .\forge.ps1 doctor
# Order: $env:FORGE_PYTHON, then Comfy Desktop's Python (it has Pillow and numpy), then python on PATH.
$candidates = @(
    $env:FORGE_PYTHON,
    "$env:LOCALAPPDATA\Comfy-Desktop\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe"
)
$python = $candidates | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $python) { $python = "python" }
& $python "$PSScriptRoot\forge.py" @args
exit $LASTEXITCODE
