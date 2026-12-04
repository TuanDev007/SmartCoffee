<?php
declare(strict_types=1);

$root = dirname(__DIR__);
if (PHP_SAPI === 'cli-server') {
    $path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
    if (str_starts_with($path, '/api/')) {
        $_SERVER['SCRIPT_NAME'] = '/index.php';
        require $root . '/backend/public/index.php';
        return;
    }
    if (preg_match('~^/frontend/(?:[\w-]+/)*(?:[\w-]+\.(?:html|css|js|svg|png|jpg|webp|woff2))?$~D', $path)) {
        return false;
    }
    if (require __DIR__ . '/public-site.php') {
        return;
    }
    http_response_code(404);
    return;
}
if (PHP_SAPI !== 'cli') { http_response_code(404); return; }

try {
    if (PHP_VERSION_ID < 80100 || !extension_loaded('pdo_mysql') || !extension_loaded('mbstring')) {
        throw new RuntimeException('Cần PHP 8.1+ với pdo_mysql và mbstring.');
    }
    require $root . '/backend/app/Core/Config.php';
    $db = App\Core\Config::load($root . '/backend/config')['db'];
    $connect = static function (string $dsn) use ($db): PDO {
        $max_attempts = 8;
        for ($attempt = 1; ; $attempt++) {
            try {
                return new PDO($dsn, $db['username'], $db['password'], [
                    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
                    PDO::ATTR_TIMEOUT => 2,
                ]);
            } catch (PDOException $error) {
                if (!in_array((int) ($error->errorInfo[1] ?? 0), [2002, 2003], true)) {
                    throw $error;
                }
                if ($attempt === $max_attempts) {
                    $endpoint = '';
                    if (preg_match('/(?:^mysql:|;)host=([a-zA-Z0-9._:\[\]-]+)(?:;|$)/', $dsn, $host)) {
                        $port = preg_match('/(?:^mysql:|;)port=([0-9]+)(?:;|$)/', $dsn, $match) ? $match[1] : '3306';
                        $endpoint = " tại {$host[1]}:{$port}";
                    }
                    throw new RuntimeException(
                        "Không kết nối được MySQL/MariaDB$endpoint. Bật dịch vụ và kiểm tra địa chỉ, cổng trong backend/config/config.php."
                    );
                }
                if ($attempt === 1) {
                    echo "Đang chờ MySQL/MariaDB sẵn sàng...\n";
                }
                sleep(1);
            }
        }
    };
    $new_store = false;
    $seed = file_get_contents($root . '/database/smartcoffee_v2.sql');
    preg_match_all('/^CREATE TABLE (\w+) /m', $seed, $tables);
    try {
        $pdo = $connect($db['dsn']);
    } catch (PDOException $e) {
        if (($e->errorInfo[1] ?? null) !== 1049 ||
            !preg_match('/(?:^mysql:|;)dbname=([A-Za-z0-9_]+)(?:;|$)/', $db['dsn'], $name)) {
            throw $e;
        }
        // Only import after exclusive creation succeeds. Never execute the seed's DROP/USE preamble.
        $start = strpos($seed, 'CREATE TABLE store_settings (');
        if ($start === false || !$tables[1]) { throw new RuntimeException('Script database không hợp lệ.'); }
        $admin = $connect(preg_replace('/\bdbname=[^;]+;?/', '', $db['dsn']));
        $admin->exec("CREATE DATABASE `{$name[1]}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci");
        $pdo = $connect($db['dsn']);
        $pdo->exec(substr($seed, $start));
        $new_store = true;
        echo "Đã tạo database và nạp dữ liệu mẫu.\n";
    }
    $existing = $pdo->query('SHOW TABLES')->fetchAll(PDO::FETCH_COLUMN);
    if (!$tables[1] || array_diff($tables[1], $existing)) {
        throw new RuntimeException('Database đã tồn tại nhưng thiếu bảng. Hãy kiểm tra config.php hoặc chọn tên database mới để chạy demo.');
    }
    require __DIR__ . "/workforce-setup.php";
    setup_workforce($pdo, $new_store || in_array("--workforce-demo", $argv, true));
    echo "Database SmartCoffee sẵn sàng.\n";
} catch (Throwable $e) {
    fwrite(STDERR, $e->getMessage() . PHP_EOL);
    exit(1);
}
