@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"
title TradingLab MNQ
set "BASE=%~dp0"
set "PYTHONUTF8=1"
if not exist "%BASE%salidas" mkdir "%BASE%salidas"
set "LOGBAT=%BASE%salidas\error_lanzador.log"

echo ================================================================
echo   TradingLab MNQ - laboratorio de estrategias intradia
echo   Carpeta: %BASE%
echo ================================================================

rem ---- 1. Buscar Python 3.9 o superior
set "PY="
py -3 -c "import sys; sys.exit(0 if sys.version_info>=(3,9) else 1)" >nul 2>&1
if not errorlevel 1 set "PY=py -3"
if defined PY goto :hay_python
python -c "import sys; sys.exit(0 if sys.version_info>=(3,9) else 1)" >nul 2>&1
if not errorlevel 1 set "PY=python"
if defined PY goto :hay_python
echo No se encontro Python 3.9 o superior.> "%LOGBAT%"
echo.
echo ERROR: no se encontro Python 3.9 o superior.
echo Instalalo desde https://www.python.org/downloads/ marcando "Add python.exe to PATH"
echo y vuelve a hacer doble clic en INICIAR_WINDOWS.bat
goto :fin_error

:hay_python
echo Python encontrado: %PY%

rem ---- 2. Entorno virtual propio de esta carpeta
if exist "%BASE%.venv\Scripts\python.exe" goto :hay_venv
echo Creando entorno virtual en .venv ...
%PY% -m venv "%BASE%.venv" > "%BASE%salidas\instalacion.log" 2>&1
if errorlevel 1 (
  echo No se pudo crear el entorno virtual. Revisa salidas\instalacion.log> "%LOGBAT%"
  echo ERROR: no se pudo crear el entorno virtual. Detalle en salidas\instalacion.log
  goto :fin_error
)
:hay_venv
set "VPY=%BASE%.venv\Scripts\python.exe"

rem ---- 3. Dependencias
"%VPY%" -c "import pandas, numpy, pyarrow" >nul 2>&1
if not errorlevel 1 goto :deps_ok
echo Instalando dependencias - la primera vez tarda unos minutos ...
"%VPY%" -m pip install --disable-pip-version-check -r "%BASE%requirements.txt" >> "%BASE%salidas\instalacion.log" 2>&1
"%VPY%" -c "import pandas, numpy" >nul 2>&1
if errorlevel 1 (
  echo Fallo la instalacion de pandas/numpy. Revisa salidas\instalacion.log> "%LOGBAT%"
  echo ERROR: no se pudieron instalar las dependencias. Comprueba la conexion a internet.
  echo Detalle en salidas\instalacion.log
  goto :fin_error
)
"%VPY%" -c "import pyarrow" >nul 2>&1
if errorlevel 1 echo AVISO: pyarrow no se instalo; los archivos Parquet no se podran leer. Usa CSV o la demo sintetica.
:deps_ok

rem ---- 4. Menu (o argumento directo: INICIAR_WINDOWS.bat demo)
set "OP=%~1"
if /i "%OP%"=="demo" set "OP=1"
if /i "%OP%"=="sintetica" set "OP=2"
if /i "%OP%"=="pruebas" set "OP=5"
if not "%OP%"=="" goto :ejecutar
:menu
echo.
echo   1. Demo completa con datos reales incluidos - recomendado
echo   2. Demo con datos sinteticos - DEMOSTRACION
echo   3. Importar los archivos de datos\entrada y generar cobertura.csv
echo   4. Ciclo de investigacion - sin tocar el periodo final bloqueado
echo   5. Ejecutar las pruebas automaticas
echo   6. Salir
set "OP="
set /p "OP=Elige una opcion y pulsa Enter [1]: "
if "%OP%"=="" set "OP=1"

:ejecutar
if "%OP%"=="1" "%VPY%" -m tradinglab demo
if "%OP%"=="2" "%VPY%" -m tradinglab demo-sintetica
if "%OP%"=="3" "%VPY%" -m tradinglab importar "%BASE%datos\entrada"
if "%OP%"=="4" "%VPY%" -m tradinglab investigar
if "%OP%"=="5" "%VPY%" -m tradinglab pruebas
if "%OP%"=="6" goto :fin
if errorlevel 1 goto :fallo_python

echo.
if "%OP%"=="1" call :mostrar "%BASE%salidas"
if "%OP%"=="2" call :mostrar "%BASE%salidas\demo_sintetica"
if "%OP%"=="3" echo Cobertura: "%BASE%salidas\cobertura.csv"
if "%OP%"=="4" echo Resultados: "%BASE%salidas\investigacion"
echo.
pause
goto :fin

:mostrar
echo Informe HTML:      "%~1\informe.html"
echo Operaciones (CSV): "%~1\operaciones.csv"
if exist "%~1\informe.html" start "" "%~1\informe.html"
exit /b 0

:fallo_python
echo.
echo Ha ocurrido un error. El mensaje esta arriba y el detalle tecnico en:
echo   "%BASE%salidas\ultimo_error.log"
goto :fin_error

:fin_error
echo.
pause
exit /b 1

:fin
endlocal
exit /b 0
