# Run from inside the amphetamine folder: .\setup.ps1
$ErrorActionPreference = "Stop"

if (-not (Test-Path ".git")) {
    git init | Out-Null
    Write-Host "git repository initialised"
} else {
    Write-Host "git repository already present"
}

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host ".env created - PUT YOUR FISH API KEY IN IT NOW (it is gitignored)"
} else {
    Write-Host ".env already present"
}

git add -A
git commit -m "Scaffold: script, direction docs, CLAUDE.md" | Out-Null
Write-Host "Initial commit done."
Write-Host ""
Write-Host "Next: edit .env, then open Claude Code here and say:"
Write-Host '  Stage: hello-world. Read CLAUDE.md, fetch the Fish API docs, generate B1 with a library voice to takes/.'
