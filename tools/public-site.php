<?php
declare(strict_types=1);

$site = $root . '/old-version';
if ($path === '/brunivo') {
    header('Location: /brunivo/');
    return true;
}
if ($path === '/' || $path === '/index.html') {
    $intro = $site . '/app/Views/intro/index.html';
    if (!is_file($intro)) {
        return false;
    }
    header('Content-Type: text/html; charset=utf-8');
    if (($_SERVER['REQUEST_METHOD'] ?? 'GET') !== 'HEAD') {
        $html = file_get_contents($intro);
        $homeLink = '<div class="staff-entry intro-home"><a href="/brunivo/" lang="vi">Vào trang chủ SmartCoffee</a></div>';
        if (($_GET['experience'] ?? null) !== '3d') {
            $html = str_replace(
                ['<body>', '<script type="module" crossorigin src="./assets/index-Dq-uEGHq.js"></script>'],
                ['<body class="intro-splash">', ''],
                $html
            );
            $exploreLink = '<div class="staff-entry intro-explore"><a href="/?experience=3d" lang="vi">Khám phá 3D</a></div>';
        } else {
            $exploreLink = '';
        }
        $html = preg_replace(
            '~(<button id="btn-loader-enter"[^>]*>[^<]*</button>)~',
            '$1' . $homeLink . $exploreLink,
            $html,
            1
        );
        echo str_replace(
            ['</head>', '<div class="header-buttons">', 'data-home-url="../../../brunivo/index.html"'],
            ['<link rel="stylesheet" href="/frontend/shared/staff-entry.css"></head>',
                '<div class="header-buttons">' . $homeLink, 'data-home-url="/brunivo/"'],
            $html
        );
    }
    return true;
}

$route = rawurldecode($path);
if (str_starts_with($route, '/brunivo/assets/')) {
    $directory = $site . '/public/assets/website';
    $relative = substr($route, strlen('/brunivo/assets/'));
} elseif (str_starts_with($route, '/assets/')) {
    $directory = $site . '/public/assets/intro';
    $relative = substr($route, strlen('/assets/'));
} elseif (preg_match('~^/[\w-]+\.(?:jpg|png)$~D', $route)) {
    $directory = $site . '/public/assets/intro/images';
    $relative = substr($route, 1);
} elseif (str_starts_with($route, '/brunivo/')) {
    $directory = $site . '/app/Views/brunivo';
    $relative = substr($route, strlen('/brunivo/')) ?: 'index.html';
} else {
    return false;
}
if (str_contains($relative, "\0")) {
    return false;
}
$file = realpath($directory . '/' . $relative);
$base = realpath($directory);
if ($file === false || $base === false || !str_starts_with($file, $base . DIRECTORY_SEPARATOR) || !is_file($file)) {
    return false;
}

$types = [
    'html' => 'text/html; charset=utf-8', 'css' => 'text/css; charset=utf-8',
    'js' => 'text/javascript; charset=utf-8', 'json' => 'application/json',
    'webp' => 'image/webp', 'png' => 'image/png', 'jpg' => 'image/jpeg',
    'jpeg' => 'image/jpeg', 'svg' => 'image/svg+xml', 'ico' => 'image/x-icon',
    'woff2' => 'font/woff2', 'woff' => 'font/woff', 'ttf' => 'font/ttf',
    'mp3' => 'audio/mpeg', 'ogg' => 'audio/ogg', 'mp4' => 'video/mp4', 'webm' => 'video/webm',
    'glb' => 'model/gltf-binary', 'gltf' => 'model/gltf+json', 'wasm' => 'application/wasm',
];
$ext = strtolower(pathinfo($file, PATHINFO_EXTENSION));
// Ba tệp Mulish của intro có định dạng WOFF2 và tên không có phần mở rộng.
if (in_array($route, ['/assets/fonts/mulish-0', '/assets/fonts/mulish-1', '/assets/fonts/mulish-2'], true)) {
    $ext = 'woff2';
}
if (!isset($types[$ext])) {
    return false;
}
header('Content-Type: ' . $types[$ext]);
if (($_SERVER['REQUEST_METHOD'] ?? 'GET') === 'HEAD') {
    return true;
}
if ($ext === 'html' && $directory === $site . '/app/Views/brunivo') {
    $html = file_get_contents($file);
    $link = '<div class="staff-entry"><a href="/frontend/login/" lang="vi">Đăng nhập nhân viên</a></div>';
    $html = str_replace(
        ['<div class="nav-button-block">', '<div class="off-canvas-link-inner">', '</head>'],
        ['<div class="staff-desktop">' . $link . '</div><div class="nav-button-block">',
            '<div class="staff-mobile">' . $link . '</div><div class="off-canvas-link-inner">',
            '<link rel="stylesheet" href="/frontend/shared/staff-entry.css"></head>'],
        $html
    );
    echo $html;
} else {
    header('Content-Length: ' . filesize($file));
    readfile($file);
}
return true;
