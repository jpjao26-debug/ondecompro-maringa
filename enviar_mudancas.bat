@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Enviando as mudancas do OndeCompro em Maringa? para o GitHub...
git add -A
git diff --cached --name-only | findstr /i /l "chaves.env navegador_robo .env" >nul
if not errorlevel 1 (
  echo ATENCAO: um arquivo secreto ia ser enviado. Parei sem enviar nada.
  git reset -q
  pause
  exit /b 1
)
git commit -q -m "Atualiza o robo"
git pull -q --rebase --autostash
git push -q
if errorlevel 1 (
  echo Nao consegui enviar. Mande um print desta janela.
  pause
  exit /b 1
)
echo.
echo Pronto! A proxima coleta ja usa a versao nova.
echo Para rodar agora: na pagina que vai abrir, clique em "Robo de precos" e depois em "Run workflow".
start "" "https://github.com/jpjao26-debug/ondecompro-maringa/actions"
pause
