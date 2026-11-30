@echo off
chcp 65001 >nul
echo Desliga a coleta automatica do OndeCompro de Maringa NESTE PC
echo (a nuvem do GitHub passa a fazer sozinha).
echo.
schtasks /Change /TN "OndeCompro Maringa" /DISABLE
if errorlevel 1 (
  echo Nao achei a tarefa "OndeCompro Maringa" neste PC, ou o Windows pediu permissao.
  echo Se pedir, clique com o botao direito neste arquivo e escolha "Executar como administrador".
) else (
  echo Tarefa desligada. Para religar um dia: schtasks /Change /TN "OndeCompro Maringa" /ENABLE
)
pause
