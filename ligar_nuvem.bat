@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ===============================================================
echo  Liga o robo de precos de Maringa na nuvem (GitHub)
echo  Ele vai coletar sozinho as 7h, 12h e 18h, sem usar este PC.
echo ===============================================================
echo.
echo PASSO 1: a chave do Gemini (para ler os encartes)
echo Vai abrir a pagina de segredos do GitHub. Nela:
echo   - em "Name" escreva:  GEMINI_API_KEY
echo   - em "Secret" cole a chave do Gemini (a mesma do seu chaves.env)
echo   - clique em "Add secret"
echo A chave fica guardada so no GitHub, ninguem consegue ler depois.
echo (Se ja colocou a chave no app de Maringa antes, pode pular.)
echo.
pause
start "" "https://github.com/jpjao26-debug/ondecompro-maringa/settings/secrets/actions/new"
echo.
echo Quando tiver clicado em "Add secret", volte aqui.
pause
echo.
echo PASSO 2: enviando o robo para o GitHub...
if not exist ".github\workflows" mkdir ".github\workflows"
copy /y "nuvem\robo.yml" ".github\workflows\robo.yml" >nul
if exist ".github\workflows\teste_nuvem.yml" del /q ".github\workflows\teste_nuvem.yml"
git add -A
git diff --cached --name-only | findstr /i /l "chaves.env navegador_robo .env" >nul
if not errorlevel 1 (
  echo ATENCAO: um arquivo secreto ia ser enviado. Parei sem enviar nada.
  git reset -q
  pause
  exit /b 1
)
git commit -q -m "Robo de precos na nuvem"
git push -q
if errorlevel 1 (
  git pull -q --rebase --autostash
  git push -q
)
if errorlevel 1 (
  echo Nao consegui enviar. Mande um print desta janela.
  pause
  exit /b 1
)
echo.
echo Pronto! A primeira coleta na nuvem ja comecou (leva uns 40 a 60 minutos).
echo Vou abrir a pagina onde da para acompanhar.
start "" "https://github.com/jpjao26-debug/ondecompro-maringa/actions"
pause
