# Check if UDP 51821 is blocked
Write-Host "=== Firewall rules for WireGuard ==="
Get-NetFirewallRule | Where-Object { $_.DisplayName -match 'WireGuard|wireguard' } |
    Select-Object DisplayName, Direction, Action, Enabled | Format-Table -AutoSize

Write-Host "`n=== Test UDP to VPS ==="
$udp = New-Object System.Net.Sockets.UdpClient
try {
    $udp.Connect("62.72.1.199", 51821)
    Write-Host "UDP socket to 62.72.1.199:51821 - OK (socket created)"
    $udp.Close()
} catch {
    Write-Host "UDP socket FAILED: $_"
}

Write-Host "`n=== Route to VPS ==="
tracert -d -h 5 -w 1000 62.72.1.199
