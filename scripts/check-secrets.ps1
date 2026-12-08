<#
.SYNOPSIS
  Pre-push check: fails if anything that would be published looks like a secret,
  a real IP address, a private hostname or a phone number.

.DESCRIPTION
  Scans every file git would commit (tracked + untracked, minus .gitignore) and
  the built site in dist/ if it exists. Run it before every push:

      pwsh scripts/check-secrets.ps1

  Exit code 0 = clean, 1 = something to look at.
#>
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')

# --- files that must never be committed, whatever their content -------------
$forbiddenNames = @('*.pem', '*.ppk', '*.key', '*.p12', '*.pfx', 'id_rsa*', '*.tfstate', '*.tfstate.*', '*.tfvars',
  '*.csv', '.env', '.env.*', '*credentials*', '*PAT*.txt', '*.docx')

# --- content patterns ---------------------------------------------------------
$patterns = [ordered]@{
  'AWS access key'        = '\b(AKIA|ASIA)[0-9A-Z]{16}\b'
  'Private key block'     = '-----BEGIN [A-Z ]*PRIVATE KEY-----'
  'GitHub token'          = '\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,}'
  'Docker Hub token'      = 'dckr_pat_[A-Za-z0-9_-]{10,}'
  'Slack/Google key'      = 'xox[abpr]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}'
  'Hard-coded secret'     = '(?i)\b(password|passwd|secret|api[_-]?key|token)\b\s*[:=]\s*["''][^"''<>{}$&\s]{6,}["'']'
  'Load balancer DNS'     = '[a-z0-9-]+\.[a-z0-9-]+\.elb\.amazonaws\.com'
  'EC2 hostname'          = '\bec2-\d+-\d+-\d+-\d+\.'
  'Dynamic DNS hostname'  = '[a-z0-9-]+\.duckdns\.org'
  'AWS account ARN'       = 'arn:aws:[a-z0-9-]+:[a-z0-9-]*:\d{12}:'
  'Bangladesh phone no.'  = '(\+?88[\s-]?)?\b01[3-9]\d{2}[\s-]?\d{6}\b'
}
# IPv4 literals, except CIDR blocks (x.x.x.x/nn) and a few documented placeholders.
$ipPattern = '(?<![\d.])(\d{1,3}\.){3}\d{1,3}(?![\d./])'
$ipAllowed = @('0.0.0.0', '127.0.0.1', '10.0.0.0', '10.0.255.255', '255.255.255.255',
  '185.199.108.153', '185.199.109.153', '185.199.110.153', '185.199.111.153')  # GitHub Pages, documented in README

$textExt = @('.astro', '.md', '.mdx', '.ts', '.js', '.mjs', '.cjs', '.json', '.css', '.html', '.xml', '.txt', '.yml', '.yaml',
  '.py', '.ps1', '.sh', '.svg', '.webmanifest', '.toml', '')
$skipFiles = @('package-lock.json')

$files = @(git ls-files --cached --others --exclude-standard) | Where-Object { $_ }
if (Test-Path dist) {
  $files += Get-ChildItem dist -Recurse -File | ForEach-Object { Resolve-Path -Relative $_.FullName }
}

$problems = New-Object System.Collections.Generic.List[string]

foreach ($f in $files) {
  $name = Split-Path $f -Leaf
  foreach ($pat in $forbiddenNames) {
    if ($name -like $pat) { $problems.Add("FORBIDDEN FILE  $f") }
  }
  if ($f -match '\.pdf$' -and $f -notmatch '(^|[\\/])(public|dist)[\\/]cv[\\/]') { $problems.Add("PDF OUTSIDE public/cv  $f") }

  $ext = [IO.Path]::GetExtension($f).ToLower()
  if ($textExt -notcontains $ext -or $skipFiles -contains $name -or -not (Test-Path $f -PathType Leaf)) { continue }
  $lines = Get-Content -LiteralPath $f -ErrorAction SilentlyContinue
  if (-not $lines) { continue }
  $n = 0
  foreach ($line in $lines) {
    $n++
    foreach ($k in $patterns.Keys) {
      if ($line -match $patterns[$k]) { $problems.Add(("{0,-20} {1}:{2}  {3}" -f $k, $f, $n, $Matches[0])) }
    }
    foreach ($m in [regex]::Matches($line, $ipPattern)) {
      $ip = $m.Value
      $octets = $ip.Split('.') | ForEach-Object { [int]$_ }
      if (($octets | Where-Object { $_ -gt 255 }).Count -gt 0) { continue }   # version numbers etc.
      if ($ipAllowed -contains $ip) { continue }
      $problems.Add(("{0,-20} {1}:{2}  {3}" -f 'IPv4 address', $f, $n, $ip))
    }
  }
}

if ($problems.Count -gt 0) {
  Write-Host "check-secrets: $($problems.Count) finding(s)" -ForegroundColor Red
  $problems | Sort-Object -Unique | ForEach-Object { Write-Host "  $_" }
  exit 1
}
Write-Host "check-secrets: clean ($($files.Count) files scanned)" -ForegroundColor Green
exit 0
