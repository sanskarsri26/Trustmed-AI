[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidatePattern('^[a-z][a-z0-9_-]*$')]
    [string] $Asurite,

    [ValidateRange(1, 8)]
    [int] $Hours = 4,

    [switch] $KeepRunning
)

$ErrorActionPreference = 'Stop'
$login = "$Asurite@sol.asu.edu"
$modelId = 'Qwen/Qwen3-30B-A3B-Instruct-2507'
$endpoint = 'http://127.0.0.1:8765'
$remoteScript = '$HOME/trustmed-sol/serve_qwen.slurm'
$ssh = (Get-Command ssh.exe -CommandType Application).Source
$sshOptions = @('-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10', '-o', 'LogLevel=ERROR')

function Invoke-Sol([string] $Command) {
    $result = & $ssh @sshOptions $login $Command
    if ($LASTEXITCODE -ne 0) {
        throw "Sol SSH command failed (exit $LASTEXITCODE). Check VPN and key-based SSH access."
    }
    return $result
}

function Test-Qwen {
    $response = & curl.exe -fs --noproxy '*' --max-time 3 "$endpoint/v1/models"
    if ($LASTEXITCODE -ne 0 -or -not $response) {
        return $false
    }
    $models = $response | ConvertFrom-Json
    return $modelId -in $models.data.id
}

function Get-SolJobs {
    Invoke-Sol "squeue --noheader --me --name=trustmed-qwen --format='%i|%T|%N'"
}

if (Test-Qwen) {
    Write-Host "Qwen is already available at $endpoint."
    return
}

$jobId = $null
do {
    $jobs = @(Get-SolJobs)
    if ($jobs.Count -gt 1) {
        throw 'More than one trustmed-qwen job is queued or running. Keep the intended job and try again.'
    }
    if ($jobs.Count) {
        $jobId = ($jobs[0] -split '\|')[0]
    } else {
        $limit = '{0:00}:00:00' -f $Hours
        $jobId = (Invoke-Sol "sbatch --parsable --time=$limit $remoteScript") -split ';' |
            Select-Object -First 1
    }
    if ($jobId -notmatch '^\d+$') {
        throw 'Slurm did not return a numeric job ID.'
    }
    Write-Host "Sol job $jobId. Waiting for a GPU and Qwen startup."
    $tunnel = $null
    $reportedReady = $false
    $tunnelFailures = 0
    $lastState = $null
    try {
        while ($true) {
            $row = Get-SolJobs | Where-Object { $_.StartsWith("$jobId|") }
            if (-not $row) {
                break
            }
            $id, $state, $node = $row -split '\|'
            if ($state -ne $lastState) {
                Write-Host "Sol job ${jobId}: $state $node"
                $lastState = $state
            }
            if ($id -eq $jobId -and $state -eq 'RUNNING' -and $node -match '^[a-zA-Z0-9.-]+$') {
                if ($null -ne $tunnel -and $tunnel.HasExited) {
                    $tunnelFailures++
                    $tunnel = $null
                    $reportedReady = $false
                }
                if ($tunnelFailures -ge 3) {
                    throw 'The tunnel failed three times. Check key-based SSH access to the compute node and local port 8765.'
                }
                if ($null -eq $tunnel) {
                    $tunnel = Start-Process -FilePath $ssh -PassThru -WindowStyle Hidden -ArgumentList (
                        $sshOptions + @(
                            '-N', '-o', 'ExitOnForwardFailure=yes',
                            '-o', 'ServerAliveInterval=10', '-o', 'ServerAliveCountMax=3',
                            '-o', 'StrictHostKeyChecking=accept-new',
                            '-L', '127.0.0.1:8765:127.0.0.1:8765',
                            '-J', $login, "$Asurite@$node"
                        )
                    )
                }
                if (-not $reportedReady -and (Test-Qwen)) {
                    Write-Host "Qwen is ready at $endpoint on $node (job $jobId)."
                    $reportedReady = $true
                    $tunnelFailures = 0
                }
            }
            Start-Sleep -Seconds 15
        }
    } finally {
        if ($null -ne $tunnel -and -not $tunnel.HasExited) {
            $tunnel.Kill()
        }
    }

    for ($attempt = 0; $attempt -lt 3; $attempt++) {
        $finalState = Invoke-Sol "sacct -n -X -P -j $jobId --format=State"
        if ($finalState -and $finalState -notin @('PENDING', 'RUNNING', 'COMPLETING')) {
            break
        }
        Start-Sleep -Seconds 3
    }
    Write-Host "Sol job $jobId ended ($finalState)."
} while ($KeepRunning -and $finalState -in @('COMPLETED', 'TIMEOUT'))
