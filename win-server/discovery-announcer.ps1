param([string]$Name = $env:COMPUTERNAME, [int]$Port = 24800, [int]$DiscPort = 24801)
# Broadcast a discovery beacon on the LAN every 2s. Stop with Ctrl+C or by killing this process.
$udp = New-Object System.Net.Sockets.UdpClient
$udp.EnableBroadcast = $true
$ep = New-Object System.Net.IPEndPoint([System.Net.IPAddress]::Broadcast, $DiscPort)
$msg = [System.Text.Encoding]::UTF8.GetBytes("DFDISC1|$Name|$Port")
Write-Host "announcing DFDISC1|$Name|$Port on UDP $DiscPort"
while ($true) { [void]$udp.Send($msg, $msg.Length, $ep); Start-Sleep -Seconds 2 }
