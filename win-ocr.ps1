param(
    [Parameter(Mandatory = $true)][string]$Path,
    [string]$OutPath
)

$ErrorActionPreference = 'Stop'

function Emit([string]$Text) {
    if ($OutPath) {
        [System.IO.File]::WriteAllText($OutPath, $Text, (New-Object System.Text.UTF8Encoding($false)))
    }
    Write-Output $Text
}

try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime

    $typeOcrEngine      = [Windows.Media.Ocr.OcrEngine, Windows.Media.Ocr, ContentType=WindowsRuntime]
    $typeOcrResult      = [Windows.Media.Ocr.OcrResult, Windows.Media.Ocr, ContentType=WindowsRuntime]
    $typeBitmapDecoder  = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
    $typeSoftwareBitmap = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
    $typePixelFormat    = [Windows.Graphics.Imaging.BitmapPixelFormat, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
    $typeLanguage       = [Windows.Globalization.Language, Windows.Globalization, ContentType=WindowsRuntime]

    $asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]

    function Await($WinRtTask, $ResultType) {
        $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
        $netTask = $asTask.Invoke($null, @($WinRtTask))
        $netTask.Wait(-1) | Out-Null
        $netTask.Result
    }

    $full = [System.IO.Path]::GetFullPath($Path)
    if (-not (Test-Path -LiteralPath $full)) { throw "File not found: $full" }

    $fs = [System.IO.File]::OpenRead($full)
    try {
        $ras = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($fs)
        $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($ras)) $typeBitmapDecoder
        $bitmap = Await ($decoder.GetSoftwareBitmapAsync()) $typeSoftwareBitmap
    }
    finally {
        $fs.Dispose()
    }

    if ($bitmap.BitmapPixelFormat -ne $typePixelFormat::Bgra8) {
        $bitmap = [Windows.Graphics.Imaging.SoftwareBitmap]::Convert($bitmap, $typePixelFormat::Bgra8)
    }

    $engine = $null
    try { $engine = $typeOcrEngine::TryCreateFromUserProfileLanguages() } catch { $engine = $null }
    if (-not $engine) {
        foreach ($tag in @('zh-Hans', 'zh-CN', 'zh', 'zh-Hant', 'zh-TW', 'en-US', 'en-GB', 'ja', 'ko')) {
            try { $engine = $typeOcrEngine::TryCreateFromLanguage($typeLanguage::new($tag)) } catch { $engine = $null }
            if ($engine) { break }
        }
    }
    if (-not $engine) { throw 'No Windows OCR language pack available.' }

    $result = Await ($engine.RecognizeAsync($bitmap)) $typeOcrResult

    $sb = New-Object System.Text.StringBuilder
    [void]$sb.AppendLine('LANG=' + $engine.RecognizerLanguage.LanguageTag)
    [void]$sb.AppendLine('-----OCR-TEXT-BEGIN-----')
    if ($result.Lines.Count -gt 0) {
        foreach ($line in $result.Lines) { [void]$sb.AppendLine($line.Text) }
    }
    else {
        [void]$sb.AppendLine($result.Text)
    }
    [void]$sb.AppendLine('-----OCR-TEXT-END-----')
    Emit $sb.ToString()
    exit 0
}
catch {
    Emit ('OCR-FAILED: ' + ($_ | Out-String))
    exit 1
}
