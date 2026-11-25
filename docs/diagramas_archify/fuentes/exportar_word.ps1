$taskOutput = 'D:\ParkVisionIA\docs\diagramas_archify'
$taskWordApp = $null
$taskWordDoc = $null
try {
    $taskWordApp = New-Object -ComObject Word.Application
    $taskWordApp.Visible = $false
    $taskWordApp.DisplayAlerts = 0
    $taskWordDoc = $taskWordApp.Documents.Open("$taskOutput\laminas_carta.docx", $false, $true)
    $taskWordDoc.Repaginate()
    $taskPages = $taskWordDoc.ComputeStatistics(2)
    $taskWordDoc.ExportAsFixedFormat("$taskOutput\laminas_carta.pdf", 17)
    @{ pages = $taskPages; renderer = 'Microsoft Word; nueva copia documental, abierta solo lectura'; output = "$taskOutput\laminas_carta.pdf" } | ConvertTo-Json | Set-Content -LiteralPath "$taskOutput\evidencia\word_render.json" -Encoding utf8
    Write-Output "Word: $taskPages páginas tamaño carta exportadas."
} finally {
    if ($null -ne $taskWordDoc) { $taskWordDoc.Close(0) }
    if ($null -ne $taskWordApp) { $taskWordApp.Quit() }
}
