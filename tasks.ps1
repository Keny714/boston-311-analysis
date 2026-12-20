param([Parameter(Mandatory)][ValidateSet('setup','rebuild','validate','test')][string]$Task)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
    switch ($Task) {
        'setup' {
            py -3.12 -m venv .venv
            if ($LASTEXITCODE) { exit $LASTEXITCODE }
            & $python -m pip install -r requirements.txt pytest
        }
        'rebuild' { & $python src/rebuild.py }
        'validate' { & $python build/boston311/src/validate_outputs.py }
        'test' { & $python -m pytest -q }
    }
    exit $LASTEXITCODE
} finally { Pop-Location }
