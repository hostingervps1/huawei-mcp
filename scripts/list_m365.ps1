Get-ChildItem 'C:\m365_brain' -Recurse -File | Where-Object {$_.FullName -notmatch '__pycache__'} | Select-Object FullName | Sort-Object FullName | Format-Table -AutoSize
