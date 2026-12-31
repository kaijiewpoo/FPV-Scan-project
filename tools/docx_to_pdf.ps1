# แปลง .docx เป็น PDF ผ่าน Microsoft Word (อัปเดตสารบัญและฟิลด์ทั้งหมดก่อน)
# ใช้: powershell -File tools/docx_to_pdf.ps1 <input.docx> <output.pdf>
param([Parameter(Mandatory)][string]$In, [Parameter(Mandatory)][string]$Out)
$In = (Resolve-Path $In).Path
$Out = [System.IO.Path]::GetFullPath($Out)
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($In, $false, $false)
    # อัปเดตฟิลด์ 2 รอบ: รอบแรกสร้างสารบัญ รอบสองแก้เลขหน้าหลังสารบัญขยาย
    for ($k = 0; $k -lt 2; $k++) {
        foreach ($t in $doc.TablesOfContents) { $t.Update() }
        $doc.Fields.Update() | Out-Null
        foreach ($s in $doc.Sections) {
            foreach ($h in $s.Headers) { $h.Range.Fields.Update() | Out-Null }
            foreach ($f in $s.Footers) { $f.Range.Fields.Update() | Out-Null }
        }
    }
    # ล้างข้อมูลส่วนตัว (Author / Last Author) ก่อนบันทึกและส่งออก PDF
    try { $doc.RemoveDocumentInformation(8) } catch {}   # 8 = wdRDIDocumentProperties
    try { $doc.BuiltInDocumentProperties("Author").Value = "" } catch {}
    try { $doc.BuiltInDocumentProperties("Last Author").Value = "" } catch {}
    $doc.Save()
    $doc.ExportAsFixedFormat($Out, 17)   # 17 = wdExportFormatPDF
    "pages: " + $doc.ComputeStatistics(2)
    $doc.Close($false)
} finally {
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
"saved $Out"
