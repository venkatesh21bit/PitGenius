# Google Cloud Deployment Script for Toyota Racing Dashboard
# Run this script to deploy both backend and frontend to Cloud Run

param(
    [string]$ProjectId = "",
    [string]$Region = "us-central1"
)

# Colors for output
$ErrorColor = "Red"
$SuccessColor = "Green"
$InfoColor = "Cyan"

Write-Host "================================================" -ForegroundColor $InfoColor
Write-Host "  TOYOTA RACING DASHBOARD - CLOUD DEPLOYMENT  " -ForegroundColor $InfoColor
Write-Host "================================================" -ForegroundColor $InfoColor
Write-Host ""

# Check if gcloud is installed
if (!(Get-Command gcloud -ErrorAction SilentlyContinue)) {
    Write-Host "ERROR: gcloud CLI not found. Please install Google Cloud SDK." -ForegroundColor $ErrorColor
    Write-Host "Download from: https://cloud.google.com/sdk/docs/install" -ForegroundColor $ErrorColor
    exit 1
}

# Get project ID if not provided
if ([string]::IsNullOrEmpty($ProjectId)) {
    $ProjectId = Read-Host "Enter your Google Cloud Project ID"
}

Write-Host "Project ID: $ProjectId" -ForegroundColor $InfoColor
Write-Host "Region: $Region" -ForegroundColor $InfoColor
Write-Host ""

# Set project
Write-Host "[1/6] Setting Google Cloud project..." -ForegroundColor $InfoColor
gcloud config set project $ProjectId

# Enable required APIs
Write-Host "`n[2/6] Enabling required APIs..." -ForegroundColor $InfoColor
gcloud services enable run.googleapis.com
gcloud services enable cloudbuild.googleapis.com
gcloud services enable containerregistry.googleapis.com

# Deploy Backend
Write-Host "`n[3/6] Building and deploying backend to Cloud Run..." -ForegroundColor Cyan
gcloud run deploy toyota-racing-backend `
    --source . `
    --platform managed `
    --region $Region `
    --allow-unauthenticated `
    --memory 2Gi `
    --cpu 2 `
    --timeout 300 `
    --max-instances 10 `
    --min-instances 0 `
    --port 8080

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Backend deployment failed!" -ForegroundColor Red
    exit 1
}

# Get backend URL
Write-Host "`n[4/6] Getting backend service URL..." -ForegroundColor $InfoColor
$backendUrl = gcloud run services describe toyota-racing-backend --region $Region --format 'value(status.url)'
Write-Host "Backend URL: $backendUrl" -ForegroundColor $SuccessColor

# Update frontend environment variable
Write-Host "`n[5/6] Updating frontend API URL..." -ForegroundColor $InfoColor
$envContent = "VITE_API_URL=$backendUrl"
Set-Content -Path "frontend\.env.production" -Value $envContent
Write-Host "Updated frontend/.env.production" -ForegroundColor $SuccessColor

# Deploy Frontend
Write-Host "`n[6/6] Building and deploying frontend to Cloud Run..." -ForegroundColor $InfoColor
gcloud run deploy toyota-racing-frontend `
    --source ./frontend `
    --platform managed `
    --region $Region `
    --allow-unauthenticated `
    --memory 512Mi `
    --cpu 1 `
    --timeout 60 `
    --max-instances 10 `
    --port 8080

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Frontend deployment failed!" -ForegroundColor $ErrorColor
    exit 1
}

# Get frontend URL
$frontendUrl = gcloud run services describe toyota-racing-frontend --region $Region --format 'value(status.url)'

# Success message
Write-Host "`n================================================" -ForegroundColor $SuccessColor
Write-Host "       DEPLOYMENT SUCCESSFUL! 🎉               " -ForegroundColor $SuccessColor
Write-Host "================================================" -ForegroundColor $SuccessColor
Write-Host ""
Write-Host "Backend API:  $backendUrl" -ForegroundColor $SuccessColor
Write-Host "Frontend App: $frontendUrl" -ForegroundColor $SuccessColor
Write-Host ""
Write-Host "API Docs:     $backendUrl/docs" -ForegroundColor $InfoColor
Write-Host ""
Write-Host "Opening frontend in browser..." -ForegroundColor $InfoColor
Start-Process $frontendUrl
