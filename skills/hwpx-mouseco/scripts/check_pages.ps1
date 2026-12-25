# Open an HWPX in Hancom Office (read only) and report the real page count.
# Needs Windows and Hancom Office. Exit codes: 0 ok, 1 too many pages, 2 could not check.
param(
  [Parameter(Mandatory=$true)][string]$Path,
  [int]$MaxPages = 1
)
$pages = 0; $h = $null
try {
  $src = (Resolve-Path -LiteralPath $Path -ErrorAction Stop).ProviderPath
  $h = New-Object -ComObject HWPFrame.HwpObject -ErrorAction Stop
  try { $h.RegisterModule("FilePathCheckDLL","FilePathCheckerModule") | Out-Null } catch {}
  $h.XHwpWindows.Item(0).Visible = $false
  if (-not $h.Open($src,"HWPX","forceopen:true")) { throw "Hancom could not open the file" }
  $pages = $h.PageCount
} catch {
  "status=unchecked reason=$($_.Exception.Message)"
  exit 2
} finally {
  if ($h) { $h.Clear(1) | Out-Null; $h.Quit() | Out-Null }
}
if ($pages -gt $MaxPages) { "status=over pages=$pages max=$MaxPages"; exit 1 }
"status=ok pages=$pages max=$MaxPages"
exit 0
