$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    New-Item -ItemType Directory -Force -Path 'build' | Out-Null
    foreach ($pass in 1..2) {
        & xelatex --disable-installer -interaction=nonstopmode -halt-on-error -output-directory=build report.tex
        if ($LASTEXITCODE -ne 0) { throw "XeLaTeX failed on pass $pass" }
    }
    Copy-Item -LiteralPath 'build/report.pdf' -Destination 'report.pdf'
} finally {
    Pop-Location
}
