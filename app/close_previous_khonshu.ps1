# Close ONLY Virtual Khonshu desktop Python scripts; never other Python applications.
$ErrorActionPreference = 'Continue'
$pattern = '(?i)(?:^|[\\/\s\x22])(?:virtual_khonshu_v[0-9]{1,3}|virtual_khonshu_desktop)\.py(?:\x22|\s|$)'
try {
    $processes = Get-CimInstance Win32_Process -Filter "Name = 'python.exe' OR Name = 'pythonw.exe'" -ErrorAction Stop
    foreach ($process in $processes) {
        if ($process.CommandLine -and $process.CommandLine -match $pattern) {
            Write-Host "Closing older Virtual Khonshu (PID $($process.ProcessId))"
            Stop-Process -Id $process.ProcessId -Force -ErrorAction SilentlyContinue
        }
    }
} catch {
    Write-Host 'Old Khonshu process cleanup skipped. Close previous versions if two pets appear.'
}
