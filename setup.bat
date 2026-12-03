@echo off
rem Smart Cafe mini: cai dat va chay tren localhost (Windows). Bam dup file nay.
rem Khong tu cai Python/Node, khong can quyen admin, khong tai model AI, khong ghi de database.
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ============================================
echo   Smart Cafe mini - cai dat va chay localhost
echo ============================================
echo.

rem ---------- 1. Kiem tra Python 3.10+ ----------
set "PY="
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1 && set "PY=py -3"
if not defined PY (
  python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1 && set "PY=python"
)
if not defined PY (
  echo [LỖI] Không tìm thấy Python 3.10 trở lên.
  echo   Cài Python từ https://www.python.org/downloads/ ^(tick "Add python.exe to PATH"^),
  echo   rồi mở lại file setup.bat.
  goto :loi
)
for /f "delims=" %%v in ('%PY% --version') do echo [OK] %%v

rem ---------- 2. Kiem tra Node.js 20+ va npm ----------
node -e "process.exit(Number(process.versions.node.split('.')[0]) >= 20 ? 0 : 1)" >nul 2>&1
if errorlevel 1 (
  echo [LỖI] Cần Node.js 20 trở lên ^(kèm npm^).
  echo   Cài bản LTS từ https://nodejs.org/ rồi mở lại file setup.bat.
  goto :loi
)
call npm --version >nul 2>&1
if errorlevel 1 (
  echo [LỖI] Không chạy được npm. Cài lại Node.js bản LTS từ https://nodejs.org/
  goto :loi
)
for /f "delims=" %%v in ('node --version') do echo [OK] Node.js %%v

rem ---------- 3. Backend: moi truong ao + thu vien ----------
if not exist "backend\.venv\Scripts\python.exe" (
  echo.
  echo Đang tạo môi trường ảo backend\.venv ...
  %PY% -m venv backend\.venv
  if errorlevel 1 goto :loi
)
echo.
echo Đang cài thư viện backend ^(backend\requirements.txt^) ...
backend\.venv\Scripts\python -m pip install --disable-pip-version-check -q -r backend\requirements.txt
if errorlevel 1 goto :loi
echo [OK] Thư viện backend

rem ---------- 4. Frontend: thu vien theo package-lock.json ----------
echo.
echo Đang cài thư viện frontend ^(npm ci^) ...
pushd frontend
call npm ci --no-audit --no-fund
if errorlevel 1 (
  popd
  goto :loi
)
popd
echo [OK] Thư viện frontend

rem ---------- 5. Database va .env ----------
echo.
rem Da co cafe.db thi dung nguyen, tuyet doi khong ghi de. Chua co thi lay lai ban demo da commit trong Git.
if exist "backend\cafe.db" (
  echo [OK] Dùng database có sẵn backend\cafe.db ^(không ghi đè^)
  goto :xong_db
)
git ls-files --error-unmatch backend/cafe.db >nul 2>&1
if errorlevel 1 goto :khong_co_db
git checkout HEAD -- backend/cafe.db
if errorlevel 1 goto :khong_co_db
echo [OK] Chưa có backend\cafe.db: đã lấy database demo đã commit trong Git
goto :xong_db
:khong_co_db
echo [CHÚ Ý] Chưa có backend\cafe.db và không lấy được bản trong Git ^(thiếu Git hoặc không phải bản clone^).
echo   Tải lại repo bằng git clone, hoặc tạo dữ liệu giả: backend\.venv\Scripts\python backend\seed.py
:xong_db
rem App hien khong doc file .env: cau hinh AI (MOKI_MODEL, OLLAMA_URL) co gia tri mac dinh trong code.

rem ---------- 6. Moki (AI) la phan tuy chon ----------
echo.
where ollama >nul 2>&1
if errorlevel 1 (
  echo [TÙY CHỌN] Chưa có Ollama: app vẫn chạy, chỉ trợ lý Moki chưa trả lời được.
  echo   Muốn dùng Moki: cài Ollama từ https://ollama.com/download
  echo   rồi tự chạy: ollama pull qwen3:8b   ^(tải khoảng 5 GB^)
) else (
  echo [OK] Có Ollama. Nếu chưa có model thì tự chạy: ollama pull qwen3:8b   ^(khoảng 5 GB^)
)

rem ---------- 7. Chay backend va frontend o 2 cua so rieng ----------
echo.
echo Đang mở backend ^(cổng 8000^) và frontend ^(cổng 5173^) ở 2 cửa sổ riêng ...
start "Smart Cafe - backend" /D "%~dp0backend" cmd /k .venv\Scripts\python -m uvicorn main:app --port 8000
start "Smart Cafe - frontend" /D "%~dp0frontend" cmd /k npm run dev

echo.
echo ============================================
echo   Mở trình duyệt: http://localhost:5173
echo   Tài khoản demo: admin01 / 123456
echo   Tắt app: đóng 2 cửa sổ "Smart Cafe - backend" và "Smart Cafe - frontend".
echo ============================================
echo.
pause
exit /b 0

:loi
echo.
echo Cài đặt chưa xong. Sửa lỗi ở trên rồi bấm đúp setup.bat lần nữa.
pause
exit /b 1
