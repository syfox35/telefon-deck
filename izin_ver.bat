@echo off
rem Telefon Deck icin Windows Guvenlik Duvari izni.
rem Sadece 8765 portunu, sadece ev agindaki cihazlara acar.

net session >nul 2>&1
if %errorlevel% neq 0 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

echo Izin veriliyor, biraz bekle...

rem Python icin daha once konmus engel varsa kaldir
powershell -NoProfile -Command "Get-NetFirewallApplicationFilter | Where-Object { $_.Program -like '*python*' } | Get-NetFirewallRule | Where-Object { $_.Direction -eq 'Inbound' -and $_.Action -eq 'Block' } | Remove-NetFirewallRule"

netsh advfirewall firewall delete rule name="Telefon Deck" >nul 2>&1
netsh advfirewall firewall add rule name="Telefon Deck" dir=in action=allow protocol=TCP localport=8765 remoteip=localsubnet profile=any

if %errorlevel% equ 0 (
    echo TAMAM. Simdi telefondan tekrar dene.
) else (
    echo Bir sorun oldu. Bu pencerede yazani bana gonder.
)
pause
