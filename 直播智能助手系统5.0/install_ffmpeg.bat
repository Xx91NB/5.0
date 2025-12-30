@echo off
chcp 65001 > nul
cls

echo.
echo    ╔══════════════════════════════════════════════════════════╗
echo    ║         🚀 FFmpeg一键安装脚本                             ║
echo    ║      One-click FFmpeg Installation Script               ║
echo    ╚══════════════════════════════════════════════════════════╝
echo.
echo 📦 正在下载和安装FFmpeg...
echo.

REM 设置变量
set "DOWNLOAD_URL=https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
set "ZIP_FILE=ffmpeg-release-essentials.zip"
set "EXTRACT_DIR=ffmpeg_temp"
set "INSTALL_DIR=C:\ffmpeg"

echo 步骤1: 创建临时目录...
if not exist "%EXTRACT_DIR%" mkdir "%EXTRACT_DIR%"

echo 步骤2: 下载FFmpeg...
powershell -Command "& {Invoke-WebRequest -Uri '%DOWNLOAD_URL%' -OutFile '%ZIP_FILE%'}"
if %errorlevel% neq 0 (
    echo ❌ 下载失败，请检查网络连接
    pause
    exit /b 1
)

echo 步骤3: 解压文件...
powershell -Command "& {Expand-Archive -Path '%ZIP_FILE%' -DestinationPath '%EXTRACT_DIR%' -Force}"

echo 步骤4: 查找解压后的目录...
for /f "delims=" %%i in ('dir /b /ad "%EXTRACT_DIR%\*"') do set "FFMPEG_FOLDER=%EXTRACT_DIR%\%%i"

echo 步骤5: 复制文件到安装目录...
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
xcopy "%FFMPEG_FOLDER%\*" "%INSTALL_DIR%\" /E /Y

echo 步骤6: 添加到系统PATH...
setx PATH "%PATH%;%INSTALL_DIR%\bin" /M

echo 步骤7: 清理临时文件...
del "%ZIP_FILE%" 2>nul
rd /s /q "%EXTRACT_DIR%" 2>nul

echo.
echo ✅ FFmpeg安装完成!
echo.
echo 📍 安装目录: %INSTALL_DIR%
echo 📍 可执行文件: %INSTALL_DIR%\bin\ffmpeg.exe
echo.
echo 🔧 验证安装...
ffmpeg -version 2>nul && (
    echo ✅ FFmpeg已成功安装并可正常使用!
) || (
    echo ⚠️  FFmpeg已安装但可能需要重启命令行窗口
    echo    或者手动将 %INSTALL_DIR%\bin 添加到系统PATH
)

echo.
echo 🎬 现在可以正常运行视频处理系统了!
echo.
pause