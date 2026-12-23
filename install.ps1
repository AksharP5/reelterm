# Installs the latest Reelterm release into %LOCALAPPDATA%\Programs\reelterm, after checking its
# checksum, and puts that directory on your PATH.
#
#   irm https://raw.githubusercontent.com/AksharP5/reelterm/main/install.ps1 | iex
#
# $env:REELTERM_VERSION = 'v0.2.0' picks a release, and $env:REELTERM_BIN another directory.

# Everything is in a block, so a download cut short runs nothing and your session keeps its settings.
& {
    $ErrorActionPreference = 'Stop'
    $repo = 'https://github.com/AksharP5/reelterm'
    $name = 'reelterm-windows-x64'
    $bin = if ($env:REELTERM_BIN) { $env:REELTERM_BIN } else { "$env:LOCALAPPDATA\Programs\reelterm" }
    $from = if ($env:REELTERM_FROM) { $env:REELTERM_FROM }
        elseif ($env:REELTERM_VERSION) { "$repo/releases/download/$env:REELTERM_VERSION" }
        else { "$repo/releases/latest/download" }

    $work = Join-Path ([IO.Path]::GetTempPath()) "reelterm-$([Guid]::NewGuid())"
    New-Item -ItemType Directory $work | Out-Null
    try {
        foreach ($file in "$name.zip", 'SHA256SUMS') {
            curl.exe -fsSL -o "$work\$file" "$from/$file"
            if ($LASTEXITCODE) { throw "reelterm: cannot download $from/$file" }
        }
        $want = (Get-Content "$work\SHA256SUMS" | Where-Object { $_ -match "^(\w+) [ *]$name\.zip$" }) -replace ' .*'
        if (-not $want -or $want -ne (Get-FileHash "$work\$name.zip").Hash) {
            throw 'reelterm: the download does not match its checksum; nothing was installed'
        }
        Expand-Archive "$work\$name.zip" $work
        $version = & "$work\$name\reelterm.exe" --version
        if ($LASTEXITCODE) { throw 'reelterm: this build does not run here' }
        New-Item -ItemType Directory -Force $bin | Out-Null
        # A program that is running can be renamed but not replaced.
        Remove-Item "$bin\reelterm.old.exe" -ErrorAction SilentlyContinue
        if (Test-Path "$bin\reelterm.exe") { Move-Item -Force "$bin\reelterm.exe" "$bin\reelterm.old.exe" }
        Copy-Item "$work\$name\reelterm.exe" $bin
        Remove-Item "$bin\reelterm.old.exe" -ErrorAction SilentlyContinue
    } finally {
        Remove-Item -Recurse -Force $work
    }

    # Read and written as it is stored, so that entries such as %USERPROFILE%\bin stay that way.
    $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $true)
    $path = $key.GetValue('Path', '', 'DoNotExpandEnvironmentNames')
    if (($path -split ';') -notcontains $bin) {
        $key.SetValue('Path', (@($path.TrimEnd(';'), $bin) -ne '' -join ';'), 'ExpandString')
        # Any change made this way tells running programs to look again.
        [Environment]::SetEnvironmentVariable('REELTERM_INSTALL', $null, 'User')
    }
    $key.Close()
    if (($env:Path -split ';') -notcontains $bin) { $env:Path += ";$bin" }

    "installed reelterm $version in $bin"
    if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
        'install FFmpeg too; Reelterm uses it to write video: winget install ffmpeg'
    }
}
