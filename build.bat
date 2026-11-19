@echo off
rem Builds build\practice_mode.dll (32-bit, release) with Visual Studio 2022's x86 tools, against dmc4_hook's plugin_sdk
rem and ImGui (the hook's checkout: DMC4_HOOK, default D:\dmc4_hook). Install: copy it into the game folder's plugins\.
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars32.bat" >nul 2>&1
if errorlevel 1 call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars32.bat" >nul 2>&1
cd /d %~dp0
if "%DMC4_HOOK%"=="" set DMC4_HOOK=D:\dmc4_hook
set IMGUI=%DMC4_HOOK%\dependencies\imgui
if not exist build mkdir build
cl /nologo /LD /O2 /MT /EHsc /std:c++20 /W3 /DIMGUI_DISABLE_OBSOLETE_FUNCTIONS /I"%DMC4_HOOK%\plugin_sdk\include" /I"%IMGUI%" src\practice_mode.cpp src\training.cpp src\practice_menu.cpp src\props.cpp src\stand_still.cpp "%IMGUI%\imgui.cpp" "%IMGUI%\imgui_draw.cpp" "%IMGUI%\imgui_widgets.cpp" "%IMGUI%\imgui_tables.cpp" /Fobuild\ /Febuild\practice_mode.dll
echo build exit %errorlevel%
