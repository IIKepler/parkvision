$taskOutput = 'D:\ParkVisionIA\docs\diagramas_archify'
$taskWordApp = $null
$taskWordDoc = $null
try {
    $taskWordApp = New-Object -ComObject Word.Application
    $taskWordApp.Visible = $false
    $taskWordApp.DisplayAlerts = 0
    $taskWordDoc = $taskWordApp.Documents.Open("$taskOutput\figuras_01_03_corregidas.docx", $false, $true)
    $taskWordDoc.Repaginate()
    $taskPages = $taskWordDoc.ComputeStatistics(2)
    $taskWordDoc.ExportAsFixedFormat("$taskOutput\figuras_01_03_corregidas.pdf", 17)
    @{ pages = $taskPages; renderer = 'Microsoft Word; copia de figuras abierta solo lectura'; output = "$taskOutput\figuras_01_03_corregidas.pdf" } | ConvertTo-Json | Set-Content -LiteralPath "$taskOutput\revision_bpmn_20261120\word_render.json" -Encoding utf8
    Write-Output "Word: $taskPages páginas exportadas."
} finally {
    if ($null -ne $taskWordDoc) { $taskWordDoc.Close(0) }
    if ($null -ne $taskWordApp) { $taskWordApp.Quit() }
}
