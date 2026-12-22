$ErrorActionPreference = "Stop"
$docx = "D:\python\ClaudeProject\EduMate\output\_build.docx"
$pdf  = "D:\python\ClaudeProject\EduMate\output\_build.pdf"

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($docx, $false, $false)
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() | Out-Null }
    $doc.Fields.Update() | Out-Null
    $doc.Repaginate()
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() | Out-Null }
    $doc.Repaginate()
    $doc.Save()
    $pages = $doc.ComputeStatistics(2)
    $chars = $doc.ComputeStatistics(3)
    Write-Output "PAGES=$pages"
    Write-Output "CHARS=$chars"
    Write-Output "TOCS=$($doc.TablesOfContents.Count)"
    $doc.SaveAs([ref]$pdf, [ref]17)
    $doc.Close($false)
} finally {
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
