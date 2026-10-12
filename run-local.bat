@echo off
rem Локальный запуск справочника и карты (решение 12.10.2026: пока работаем локально, без VPS).
rem 1) склеивает тайлы из частей, если их ещё нет или они устарели; 2) собирает сайт; 3) открывает браузер и запускает сервер.
rem Маршруты (Valhalla) локально не запускаются — кнопка маршрута скрыта, пока в site\assets\js\config.js пустой адрес.
chcp 65001 >nul
cd /d "%~dp0"
python pipeline\split_tiles.py join || goto :err
python site\build-scripts\build_all.py || goto :err
start "" http://127.0.0.1:8080/ru/
echo Сервер: http://127.0.0.1:8080/ru/  (остановить — Ctrl+C)
python site\build-scripts\devserver.py site 8080
goto :eof
:err
echo Ошибка — см. сообщения выше.
pause
