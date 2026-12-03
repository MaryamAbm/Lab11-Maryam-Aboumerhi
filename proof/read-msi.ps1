$path = $env:LAB11_MSI
$installer = New-Object -ComObject WindowsInstaller.Installer
$db = $installer.OpenDatabase($path, 0)
$view = $db.OpenView('SELECT `Property`, `Value` FROM `Property`')
$view.Execute() | Out-Null
while ($rec = $view.Fetch()) {
  Write-Output ($rec.StringData(1) + '=' + $rec.StringData(2))
}
