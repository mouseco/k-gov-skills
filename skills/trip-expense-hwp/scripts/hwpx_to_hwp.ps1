# 한컴 COM으로 HWPX를 진짜 HWP(OLE)로 저장한다. 출력: open=.. save=.. pages=..
param([Parameter(Mandatory=$true)]$src, [Parameter(Mandatory=$true)]$dst)
$h = New-Object -ComObject HWPFrame.HwpObject
try { $h.RegisterModule("FilePathCheckDLL","FilePathCheckerModule") | Out-Null } catch {}
$h.XHwpWindows.Item(0).Visible = $false
try {
  $ok1 = $h.Open($src,"HWPX","forceopen:true")
  $ok2 = $h.SaveAs($dst,"HWP","")
  $pages = $h.PageCount
} finally { $h.Clear(1); $h.Quit() }
"open=$ok1 save=$ok2 pages=$pages"
