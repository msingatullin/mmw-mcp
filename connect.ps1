param(
  [ValidateSet('codex','cursor','vscode','windsurf','claude','gemini','generic','all')][string]$Client,
  [string]$Workspace,
  [string]$Endpoint,
  [switch]$Verify,
  [switch]$Uninstall,
  [switch]$DryRun,
  [switch]$Help
)
$ErrorActionPreference='Stop'
$helper=Join-Path $PSScriptRoot 'connect_safe.py'
$kitArgs=@()
if($Help){$kitArgs+= '--help'}
else{
  if($Client){$kitArgs+= @('--client',$Client)}
  if($Workspace){$kitArgs+= @('--workspace',$Workspace)}
  if($Endpoint){$kitArgs+= @('--endpoint',$Endpoint)}
  if($Verify){$kitArgs+= '--verify'}
  if($Uninstall){$kitArgs+= '--uninstall'}
  if($DryRun){$kitArgs+= '--dry-run'}
}
$py=Get-Command py -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if($py){& $py.Source -3 -I -B $helper @kitArgs; exit $LASTEXITCODE}
$python=Get-Command python -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if($python -and $python.Source -notmatch 'WindowsApps'){& $python.Source -I -B $helper @kitArgs; exit $LASTEXITCODE}
if($Help){Write-Output 'Usage: ./connect.ps1 -Client codex [-DryRun] [-Endpoint HTTPS_URL] [-Verify|-Uninstall]'; exit 0}
Write-Error 'Python 3.11+ is required for safe legacy configuration. Use https://docs.mmwhub.tech/clients/overview/ or https://docs.mmwhub.ru/clients/overview/.'
exit 3
