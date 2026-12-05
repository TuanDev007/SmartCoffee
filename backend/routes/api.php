<?php

declare(strict_types=1);

/*
 * Danh sách endpoint. Chỉ thêm endpoint đã được duyệt trong docs/api-contract.md.
 *
 * @var App\Core\Router $router
 */

use App\Controllers\AuthController;
use App\Controllers\CategoryController;
use App\Controllers\HealthController;
use App\Controllers\InvoiceController;
use App\Controllers\MenuController;
use App\Controllers\OrderController;
use App\Controllers\ProductController;
use App\Controllers\RevenueReportController;
use App\Controllers\ServiceController;
use App\Controllers\ShiftController;
use App\Controllers\TableController;
use App\Controllers\UserController;
use App\Controllers\VoucherController;
use App\Controllers\WorkforceController;

// Đợt 1: Nền
$router->get('/api/health', [HealthController::class, 'show'], ['auth' => false]);

// Đợt 2: Đăng nhập và tài khoản
$router->post('/api/auth/login', [AuthController::class, 'login'], ['auth' => false]);
$router->post('/api/auth/logout', [AuthController::class, 'logout']);
$router->get('/api/auth/me', [AuthController::class, 'me']);

$router->get('/api/users', [UserController::class, 'index'], ['roles' => ['admin']]);
$router->post('/api/users', [UserController::class, 'store'], ['roles' => ['admin']]);
$router->patch('/api/users/{id}', [UserController::class, 'update'], ['roles' => ['admin']]);

// Đợt 3: Thực đơn và bàn
$router->get('/api/menu', [MenuController::class, 'index'], ['roles' => ['waiter', 'cashier', 'barista', 'manager']]);

$router->get('/api/categories', [CategoryController::class, 'index'], ['roles' => ['manager']]);
$router->post('/api/categories', [CategoryController::class, 'store'], ['roles' => ['manager']]);
$router->patch('/api/categories/{id}', [CategoryController::class, 'update'], ['roles' => ['manager']]);

$router->get('/api/products', [ProductController::class, 'index'], ['roles' => ['manager']]);
$router->post('/api/products', [ProductController::class, 'store'], ['roles' => ['manager']]);
$router->patch('/api/products/{id}', [ProductController::class, 'update'], ['roles' => ['manager']]);

$router->get('/api/tables', [TableController::class, 'index'], ['roles' => ['waiter', 'cashier', 'manager']]);
$router->post('/api/table-areas', [TableController::class, 'storeArea'], ['roles' => ['manager']]);
$router->patch('/api/table-areas/{id}', [TableController::class, 'updateArea'], ['roles' => ['manager']]);
$router->post('/api/tables', [TableController::class, 'store'], ['roles' => ['manager']]);
$router->patch('/api/tables/{id}', [TableController::class, 'update'], ['roles' => ['manager']]);

// Đợt 4: Ca thu ngân
$router->get('/api/shifts/current', [ShiftController::class, 'current'], ['roles' => ['manager', 'cashier', 'waiter', 'barista']]);
$router->post('/api/shifts', [ShiftController::class, 'open'], ['roles' => ['cashier']]);
$router->get('/api/shifts', [ShiftController::class, 'index'], ['roles' => ['cashier']]);
$router->get('/api/shifts/{id}/summary', [ShiftController::class, 'summary'], ['roles' => ['cashier']]);
$router->post('/api/shifts/{id}/close', [ShiftController::class, 'close'], ['roles' => ['cashier']]);

// Đợt 5: Bán hàng (đợt lõi)
$router->post('/api/orders/preview', [OrderController::class, 'preview'], ['roles' => ['waiter', 'cashier']]);
$router->post('/api/orders', [OrderController::class, 'store'], ['roles' => ['waiter', 'cashier']]);
$router->get('/api/orders/{id}', [OrderController::class, 'show'], ['roles' => ['waiter', 'cashier', 'manager']]);

// Đợt 6: Pha chế và vận hành bàn
$router->get('/api/barista/queue', [ServiceController::class, 'queue'], ['roles' => ['barista']]);
$router->patch('/api/order-items/{id}/status', [ServiceController::class, 'updateItemStatus'], ['roles' => ['barista', 'waiter']]);
$router->get('/api/tables/{id}/orders', [ServiceController::class, 'tableOrders'], ['roles' => ['waiter', 'manager']]);
$router->post('/api/tables/{id}/release', [ServiceController::class, 'releaseTable'], ['roles' => ['waiter']]);
$router->post('/api/tables/{id}/transfer', [ServiceController::class, 'transferTable'], ['roles' => ['waiter']]);

// Đợt 7: Danh sách đơn và voucher (D-74)
$router->get('/api/orders', [OrderController::class, 'index'], ['roles' => ['manager']]);
$router->post('/api/orders/{id}/cancel', [OrderController::class, 'cancel'], ['roles' => ['manager']]);
$router->post('/api/orders/{id}/items/{item_id}/cancel', [OrderController::class, 'cancelItem'], ['roles' => ['manager']]);
$router->post('/api/orders/{id}/items/{item_id}/replace', [OrderController::class, 'replaceItem'], ['roles' => ['manager']]);
$router->get('/api/vouchers', [VoucherController::class, 'index'], ['roles' => ['manager']]);
$router->post('/api/vouchers', [VoucherController::class, 'store'], ['roles' => ['manager']]);
$router->patch('/api/vouchers/{id}', [VoucherController::class, 'update'], ['roles' => ['manager']]);

// Đợt 8: Hóa đơn
$router->get('/api/orders/{id}/invoice', [InvoiceController::class, 'show'], ['roles' => ['waiter', 'cashier', 'manager']]);
$router->post('/api/orders/{id}/invoice/print', [InvoiceController::class, 'recordPrint'], ['roles' => ['waiter', 'cashier', 'manager']]);

// Đợt 9: Báo cáo doanh thu (D-80)
$router->get('/api/reports/revenue', [RevenueReportController::class, 'show'], ['roles' => ['manager']]);

// Đợt 10: Tài khoản nhân viên vận hành (D-81, D-82)
$router->get('/api/management/staff', [UserController::class, 'staffDirectory'], ['roles' => ['manager']]);
$router->patch('/api/management/staff/{id}', [UserController::class, 'renameStaff'], ['roles' => ['manager']]);

$router->get('/api/management/employees', [WorkforceController::class, 'employees'], ['roles' => ['manager']]);
$router->get('/api/management/employees/{id}', [WorkforceController::class, 'profile'], ['roles' => ['manager']]);
$router->post('/api/management/employees', [WorkforceController::class, 'save'], ['roles' => ['manager']]);
$router->patch('/api/management/employees/{id}', [WorkforceController::class, 'save'], ['roles' => ['manager']]);
$router->get('/api/management/schedule', [WorkforceController::class, 'week'], ['roles' => ['manager']]);
$router->get('/api/management/schedule/review', [WorkforceController::class, 'review'], ['roles' => ['manager']]);
$router->post('/api/management/assignments', [WorkforceController::class, 'assign'], ['roles' => ['manager']]);
$router->delete('/api/management/assignments/{id}', [WorkforceController::class, 'remove'], ['roles' => ['manager']]);
$router->post('/api/management/templates', [WorkforceController::class, 'template'], ['roles' => ['manager']]);
$router->get('/api/management/settings', [\App\Controllers\WorkforceSettingsController::class, 'show'], ['roles' => ['manager']]);
$router->patch('/api/management/settings', [\App\Controllers\WorkforceSettingsController::class, 'update'], ['roles' => ['manager']]);
$router->post('/api/management/counter/unlock', [\App\Controllers\WorkforceSettingsController::class, 'unlock'], ['roles' => ['manager']]);
$router->post('/api/management/employees/{id}/pin', [\App\Controllers\WorkforceSettingsController::class, 'issuePin'], ['roles' => ['manager']]);
$router->post('/api/management/password', [\App\Controllers\WorkforceSettingsController::class, 'password'], ['roles' => ['manager']]);
$router->get('/api/ai/lich-su', [\App\Controllers\MokiController::class,'history'], ['roles'=>['manager']]);
$router->delete('/api/ai/lich-su', [\App\Controllers\MokiController::class,'clear'], ['roles'=>['manager']]);
$router->post('/api/ai/chat', [\App\Controllers\MokiController::class,'chat'], ['roles'=>['manager']]);
$router->post('/api/ai/workspace', [\App\Controllers\MokiController::class,'workspace'], ['roles'=>['manager']]);
