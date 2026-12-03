@echo off
rem Smart Cafe mini: cai dat va chay tren localhost (Windows). Bam dup file nay.
rem Thieu Python/Node thi hoi truoc roi moi cai bang winget (nguon chinh thuc), khong tu dong y dieu khoan.
rem Khong tai model AI, khong ghi de database co san.
chcp 65001 >nul <nul
setlocal
cd /d "%~dp0"

echo ============================================
echo   Smart Cafe mini - cai dat va chay localhost
echo ============================================
echo.

rem ---------- 1. Phat hien du Python 3.10+ va Node.js 20+ (kem npm) truoc khi hoi ----------
set "PY="
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1 && set "PY=py -3"
if not defined PY (
  python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1 && set "PY=python"
)
set "CO_NODE="
node -e "process.exit(Number(process.versions.node.split('.')[0]) >= 20 ? 0 : 1)" >nul 2>&1 && call npm --version >nul 2>&1 && set "CO_NODE=1"

if defined PY (
  for /f "delims=" %%v in ('%PY% --version') do echo [OK] %%v
) else (
  echo [THIẾU] Python 3.10 trở lên
)
if defined CO_NODE (
  for /f "delims=" %%v in ('node --version') do echo [OK] Node.js %%v
) else (
  echo [THIẾU] Node.js 20 trở lên ^(kèm npm^)
)
if not defined PY goto :cai_runtime
if not defined CO_NODE goto :cai_runtime

rem ---------- 2. Backend: moi truong ao + thu vien ----------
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

rem ---------- 3. Frontend: thu vien theo package-lock.json ----------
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

rem ---------- 4. Database va .env ----------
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

rem ---------- 5. Moki (AI) la phan tuy chon ----------
echo.
where ollama >nul 2>&1
if errorlevel 1 (
  echo [TÙY CHỌN] Chưa có Ollama: app vẫn chạy, chỉ trợ lý Moki chưa trả lời được.
  echo   Muốn dùng Moki: cài Ollama từ https://ollama.com/download
  echo   rồi tự chạy: ollama pull qwen3:8b   ^(tải khoảng 5 GB^)
) else (
  echo [OK] Có Ollama. Nếu chưa có model thì tự chạy: ollama pull qwen3:8b   ^(khoảng 5 GB^)
)

rem ---------- 6. Chay backend va frontend o 2 cua so rieng ----------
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

rem ---------- Thieu Python va/hoac Node: hoi mot lan roi cai bang winget ----------
:cai_runtime
echo.
where winget >nul 2>&1
if errorlevel 1 (
  echo [DỪNG] Máy chưa có winget ^(trình cài gói của Windows, nằm trong "App Installer"^),
  echo   nên setup không tự cài được.
  goto :huong_dan_tay
)
echo Setup có thể cài phần còn thiếu bằng winget ^(nguồn chính thức của Microsoft^):
if not defined PY echo   - Python 3.13 ^(gói Python.Python.3.13, cài cho riêng tài khoản này, không cần quyền admin^)
if not defined CO_NODE echo   - Node.js LTS ^(gói OpenJS.NodeJS.LTS; trình cài có thể hiện hộp thoại xin quyền admin, bạn có thể từ chối^)
echo winget sẽ tự hỏi bạn đồng ý điều khoản của từng gói; setup không đồng ý thay bạn.
echo.
set "TRA_LOI="
set /p "TRA_LOI=Cài bằng winget ngay bây giờ? (C = có, K = không): "
if /i not "%TRA_LOI%"=="C" (
  echo [DỪNG] Bạn chọn không cài bằng winget.
  goto :huong_dan_tay
)
set "DA_CAI="
if defined PY goto :cai_node
echo.
echo Đang cài Python 3.13 bằng winget ...
call winget install --id Python.Python.3.13 -e --source winget --scope user
set "MA_LOI=%errorlevel%"
if not "%MA_LOI%"=="0" (
  echo [LỖI] winget chưa cài được Python ^(mã lỗi %MA_LOI%^).
  goto :huong_dan_tay
)
set "DA_CAI=Python"
:cai_node
if defined CO_NODE goto :cai_xong
echo.
echo Đang cài Node.js LTS bằng winget ...
call winget install --id OpenJS.NodeJS.LTS -e --source winget
set "MA_LOI=%errorlevel%"
if not "%MA_LOI%"=="0" (
  echo [LỖI] winget chưa cài được Node.js ^(mã lỗi %MA_LOI%^).
  goto :huong_dan_tay
)
:cai_xong
echo.
echo ============================================
echo   Đã cài xong. Cửa sổ này chưa nhận PATH mới,
echo   hãy ĐÓNG cửa sổ này rồi bấm đúp setup.bat MỘT LẦN NỮA để chạy tiếp.
echo ============================================
pause
exit /b 2

rem Dung sach: chua dung database, chua cai thu vien, chua mo server
:huong_dan_tay
if defined DA_CAI echo   ^(%DA_CAI% đã cài xong qua winget.^)
echo.
echo Cài tay từ trang chính thức rồi bấm đúp setup.bat lần nữa:
if not defined PY if not defined DA_CAI echo   - Python 3.10 trở lên: https://www.python.org/downloads/ ^(tick "Add python.exe to PATH"^)
if not defined CO_NODE echo   - Node.js bản LTS ^(20 trở lên^): https://nodejs.org/
echo Database backend\cafe.db không bị thay đổi.
goto :loi

:loi
echo.
echo Cài đặt chưa xong. Sửa lỗi ở trên rồi bấm đúp setup.bat lần nữa.
pause
exit /b 1
