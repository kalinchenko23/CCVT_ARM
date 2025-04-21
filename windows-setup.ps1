param(
    [string]$mode = "base"
)

Write-Host "▶️ Beginning environment setup for CCVT installation on Windows. Mode selected: $mode"

# Ensure running as administrator
if (-not ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole("Administrator")) {
    Write-Host "❌ This script must be run as Administrator. Please right-click and 'Run as Administrator'."
    exit 1
}

# Check for winget
if (!(Get-Command winget -ErrorAction SilentlyContinue)) {
    Write-Host "❌ winget not found. Please install it manually from the Microsoft Store (App Installer)."
    Write-Host "🔗 https://apps.microsoft.com/store/detail/app-installer/9NBLGGH4NNS1"
    exit 1
} else {
    Write-Host "✅ winget is available."
}

# Debug print
if ($mode -eq "base") {
    Write-Host "🔍 Looking for: Git, Docker Desktop"
} elseif ($mode -eq "full") {
    Write-Host "🔍 Looking for: Git, Docker Desktop, NVIDIA CUDA Toolkit"
} else {
    Write-Host "⚠️ Invalid mode '$mode'. Supported modes: base, full"
    exit 1
}

# Git
if (!(Get-Command git.exe -ErrorAction SilentlyContinue)) {
    Write-Host "🔧 Installing Git..."
    winget install --id Git.Git -e --source winget
    Write-Host "✅ Git installed."
} else {
    Write-Host "✅ Git is already installed."
}

# Docker Desktop
if (!(Test-Path "C:\Program Files\Docker\Docker\Docker Desktop.exe")) {
    Write-Host "🔧 Installing Docker Desktop..."
    winget install --id Docker.DockerDesktop -e --source winget
    Write-Host "✅ Docker Desktop installed. Please restart if prompted."
} else {
    Write-Host "✅ Docker Desktop is already installed."
}

# Full mode extras
if ($mode -eq "full") {
    # CUDA Toolkit
    $cudaPath = "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA"
    if (!(Test-Path $cudaPath)) {
        Write-Host "🔧 Installing NVIDIA CUDA Toolkit..."
        winget install --id NVIDIA.CUDA -e --source winget
        Write-Host "✅ NVIDIA CUDA Toolkit installation initiated. Follow any GUI prompts to complete."
    } else {
        Write-Host "✅ CUDA Toolkit is already installed."
    }
}

Write-Host "🎉 All requested dependencies have been installed/verified. Done."