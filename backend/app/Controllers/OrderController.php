<?php

declare(strict_types=1);

namespace App\Controllers;

use App\Core\Auth;
use App\Core\Database;
use App\Core\HttpException;
use App\Core\Request;
use App\Core\Response;
use App\Core\Validator;
use App\Models\DiningTable;
use App\Models\Order;
use App\Models\OrderAdjustment;
use App\Models\Shift;
use App\Models\TableSession;
use App\Models\Product;
use App\Models\Voucher;

/**
 * Bán hàng đợt lõi: preview, tạo đơn khi thanh toán, xem chi tiết đơn
 * (api-contract đợt 5; D-25, D-26, D-28, D-31, D-33, D-38, D-54..D-58, D-61, D-66).
 */
final class OrderController
{
    /** GET /api/orders: danh sách đơn dành cho quản lý. */
    public function index(Request $request): void
    {
        $validator = new Validator($request->query);
        $shift = $validator->optionalString('shift_id', 10);
        $status = $validator->optionalString('status', 20);
        $code = $validator->optionalString('code', 20);
        if ($shift !== null && (!ctype_digit($shift) || (int) $shift < 1 || (int) $shift > 4294967295)) {
            $validator->fail('shift_id', 'Mã ca phải là số nguyên dương hợp lệ.');
        }
        if ($status !== null && !in_array($status, Order::STATUSES, true)) {
            $validator->fail('status', 'Trạng thái phải là paid hoặc cancelled.');
        }
        $validator->throwIfFailed();
        Response::json(Order::listForManagement($shift === null ? null : (int) $shift, $status, $code));
    }

    /** POST /api/orders/{id}/cancel: hủy cả đơn trong ca còn mở (D-75). */
    public function cancel(Request $request): void
    {
        $id = (int) $request->param('id');
        $validator = new Validator($request->json());
        $reason = $validator->string('reason', required: true, max: 255);
        $method = $validator->enum('refund_method', Order::PAYMENT_METHODS, required: true);
        $validator->throwIfFailed();
        $detail = $this->inOpenOrder($id, static function (array $order, int $shiftId, int $userId) use ($id, $reason, $method): array {
            Order::cancel($id, $shiftId, $userId, $reason, $method);
            return Order::findDetailed($id);
        });
        Response::json($detail);
    }

    public function cancelItem(Request $request): void
    {
        $id = (int) $request->param('id');
        $itemId = (int) $request->param('item_id');
        $validator = new Validator($request->json());
        $reason = $validator->string('reason', required: true, max: 255);
        $method = $validator->enum('refund_method', Order::PAYMENT_METHODS, required: true);
        $validator->throwIfFailed();

        $detail = $this->inOpenOrder($id, function (array $order, int $shiftId, int $userId) use ($id, $itemId, $reason, $method): array {
            $item = $this->adjustableItem($id, $itemId);
            $amount = OrderAdjustment::effectiveAmount($id, $order, $item);
            $time = (new \DateTimeImmutable())->format('Y-m-d H:i:s');
            OrderAdjustment::mark($itemId, 'cancelled', $userId, $reason, $time);
            if ($amount > 0) {
                OrderAdjustment::recordPayment($id, $itemId, $shiftId, $userId, 'refund', $method, $amount, null, $reason, $time);
            }
            return Order::findDetailed($id);
        });
        Response::json($detail);
    }

    public function replaceItem(Request $request): void
    {
        $id = (int) $request->param('id');
        $itemId = (int) $request->param('item_id');
        $payload = $request->json();
        $validator = new Validator($payload);
        $reason = $validator->string('reason', required: true, max: 255);
        $method = $validator->enum('settlement_method', Order::PAYMENT_METHODS);
        $received = $validator->int('received_amount', min: 0, max: 4294967295);
        $validator->throwIfFailed();

        $entry = $payload['new_item'] ?? null;
        if (!is_array($entry) || (array_is_list($entry) && $entry !== [])) {
            throw HttpException::validation(['new_item' => 'Thiếu thông tin món thay thế.']);
        }
        try {
            $newItem = $this->validateItem($entry);
        } catch (HttpException $error) {
            $fields = [];
            foreach ($error->fields as $key => $message) {
                $fields["new_item.{$key}"] = $message;
            }
            throw HttpException::validation($fields);
        }

        $detail = $this->inOpenOrder($id, function (array $order, int $shiftId, int $userId) use (
            $id, $itemId, $reason, $method, $received, $newItem
        ): array {
            $item = $this->adjustableItem($id, $itemId);
            $replacement = $this->resolveItems([$newItem], 'new_item')['items'][0];
            if ($replacement['line_total'] > 4294967295) {
                throw HttpException::validation(['new_item.quantity' => 'Thành tiền món thay thế vượt giới hạn lưu trữ.']);
            }
            $diff = $replacement['line_total'] - OrderAdjustment::effectiveAmount($id, $order, $item);
            if ($diff !== 0 && $method === null) {
                throw HttpException::validation(['settlement_method' => 'Chọn phương thức thu thêm hoặc hoàn tiền.']);
            }
            $cashIn = $diff > 0 && $method === 'cash';
            if ($cashIn && ($received === null || $received < $diff)) {
                throw new HttpException(422, 'INSUFFICIENT_CASH', 'Tiền khách đưa chưa đủ khoản cần thu thêm.');
            }
            $type = $diff > 0 ? 'extra_charge' : ($diff < 0 ? 'refund' : 'none');
            $time = (new \DateTimeImmutable())->format('Y-m-d H:i:s');
            OrderAdjustment::mark($itemId, 'replaced', $userId, $reason, $time);
            OrderAdjustment::addReplacement($id, $itemId, $replacement);
            if ($diff !== 0) {
                OrderAdjustment::recordPayment(
                    $id, $itemId, $shiftId, $userId, $type, $method, abs($diff), $cashIn ? $received : null, $reason, $time
                );
            }
            $detail = Order::findDetailed($id);
            $detail['settlement'] = [
                'type' => $type, 'amount' => abs($diff), 'change' => $cashIn ? $received - $diff : null,
            ];
            return $detail;
        });
        Response::json($detail);
    }

    private function inOpenOrder(int $id, callable $action): array
    {
        $userId = (int) Auth::id();
        return Database::transaction(static function () use ($id, $userId, $action): array {
            $openShiftId = Shift::lockCurrent();
            $order = Order::lockForCancellation($id);
            if ($order === null) {
                throw HttpException::notFound('Không tìm thấy đơn.');
            }
            if ($order['status'] !== 'paid') {
                throw HttpException::conflict('ORDER_ALREADY_CANCELLED', 'Đơn này đã được hủy.');
            }
            $shiftId = (int) $order['shift_id'];
            if ($shiftId !== $openShiftId) {
                throw HttpException::conflict('SHIFT_ALREADY_CLOSED', 'Ca của đơn đã kết, không thể điều chỉnh đơn.');
            }
            return $action($order, $shiftId, $userId);
        });
    }

    private function adjustableItem(int $orderId, int $itemId): array
    {
        $item = OrderAdjustment::lockItem($orderId, $itemId);
        if ($item === null) {
            throw HttpException::notFound('Không tìm thấy món trong đơn.');
        }
        if (in_array($item['status'], ['cancelled', 'replaced'], true)) {
            throw HttpException::conflict('ITEM_ALREADY_PROCESSED', 'Món này đã được hủy hoặc đổi.');
        }
        return $item;
    }

    /** POST /api/orders/preview: tính tiền nháp, không lưu gì. */
    public function preview(Request $request): void
    {
        $payload = $this->validateOrderPayload($request->json(), requirePayment: false);

        if ($payload['order_type'] === 'dine_in') {
            $this->requireActiveTable((int) $payload['table_id']);
        }

        $resolved = $this->resolveItems($payload['items']);

        $voucher = null;
        $voucherError = null;
        $discount = 0;
        if ($payload['voucher_code'] !== null) {
            $found = Voucher::findByCode($payload['voucher_code']);
            $err = Voucher::validateForUse($found, new \DateTimeImmutable());
            if ($err !== null) {
                $voucherError = $err;
            } else {
                $voucher = Voucher::presentBrief($found);
                $discount = Voucher::computeDiscount($found, $resolved['subtotal']);
            }
        }

        $out = [
            'subtotal' => $resolved['subtotal'],
            'discount' => $discount,
            'total'    => $resolved['subtotal'] - $discount,
            'voucher'  => $voucher,
            'items'    => array_map(static fn (array $item): array => [
                'product_id'   => $item['product_id'],
                'product_name' => $item['product_name'],
                'unit_price'   => $item['unit_price'],
                'quantity'     => $item['quantity'],
                'line_total'   => $item['line_total'],
            ], $resolved['items']),
        ];
        if ($voucherError !== null) {
            $out['voucher_error'] = $voucherError;
        }
        Response::json($out);
    }

    /** POST /api/orders: thanh toán xong tạo đơn, món, tiền, lượt bàn, hóa đơn trong 1 transaction */
    public function store(Request $request): void
    {
        $payload = $this->validateOrderPayload($request->json(), requirePayment: true);
        $userId = (int) Auth::id();
        $role = (string) Auth::role();
        $clientRequestId = $payload['client_request_id'];
        $existing = $this->existingOrder($clientRequestId, $userId);
        if ($existing !== null) {
            Response::json($existing, 200);
            return;
        }

        try {
            $outcome = Database::transaction(function () use ($payload, $userId, $role, $clientRequestId): array {
                // Giữ khóa ca trước lần đọc nhất quán đầu tiên để thấy giao dịch vừa hoàn tất.
                $shiftId = Shift::lockCurrent();
                $existing = $this->existingOrder($clientRequestId, $userId);
                if ($existing !== null) {
                    return ['status' => 200, 'order' => $existing];
                }

                // 1. Có ca mở (D-38)
                if ($shiftId === null) {
                    throw HttpException::conflict('NO_OPEN_SHIFT', 'Chưa có ca thu ngân nào mở.');
                }

                // 2. Vai trò khớp loại đơn (D-54, D-55, D-61)
                if ($role !== 'cashier' && !($role === 'waiter' && $payload['order_type'] === 'dine_in')) {
                    throw new HttpException(403, 'ORDER_TYPE_NOT_ALLOWED', 'Vai trò của bạn không được tạo loại đơn này.');
                }

                // 3. Bàn tồn tại & đang bật; món tồn tại & available (D-58)
                if ($payload['order_type'] === 'dine_in') {
                    $this->requireActiveTable((int) $payload['table_id'], lock: true);
                }
                $resolved = $this->resolveItems($payload['items']);
                $subtotal = $resolved['subtotal'];

                // 4. Voucher (nếu có)
                $voucher = null;
                $discount = 0;
                $now = new \DateTimeImmutable();
                if ($payload['voucher_code'] !== null) {
                    $voucher = Voucher::findByCode($payload['voucher_code'], forUpdate: true);
                    $err = Voucher::validateForUse($voucher, $now);
                    if ($err !== null) {
                        throw new HttpException(422, $err, Voucher::errorMessage($err));
                    }
                    $discount = Voucher::computeDiscount($voucher, $subtotal);
                }

                // 5. Tính tiền
                $total = $subtotal - $discount;

                // 6. Kiểm tra tiền mặt khách đưa
                $payment = $payload['payment'];
                if ($payment['method'] === 'cash' && $payment['received_amount'] < $total) {
                    throw new HttpException(422, 'INSUFFICIENT_CASH', 'Tiền khách đưa chưa đủ tổng thanh toán.');
                }

                // 7. Mở hoặc lấy lượt bàn đang mở cho dine_in (D-28, D-31)
                $nowStr = $now->format('Y-m-d H:i:s');
                $tableSessionId = null;
                if ($payload['order_type'] === 'dine_in') {
                    $tableId = (int) $payload['table_id'];
                    $session = TableSession::current($tableId, lock: true);
                    if ($role === 'cashier' && $session !== null) {
                        throw HttpException::conflict('TABLE_OCCUPIED', 'Bàn vừa có khách. Hãy chọn bàn trống khác.');
                    }
                    $tableSessionId = $session === null
                        ? TableSession::open($tableId, $userId, $nowStr)
                        : (int) $session['id'];
                }

                // 8. Lưu đơn, món, giao dịch tiền, hóa đơn, tăng lượt dùng voucher
                $orderCode = Order::nextCode('SC-', 'orders', 'code');
                Database::query(
                    "INSERT INTO orders (code, client_request_id, order_type, table_session_id, shift_id, created_by, status, subtotal, voucher_id, discount, total, paid_at)
                     VALUES (?, ?, ?, ?, ?, ?, 'paid', ?, ?, ?, ?, ?)",
                    [
                        $orderCode,
                        $clientRequestId,
                        $payload['order_type'],
                        $tableSessionId,
                        $shiftId,
                        $userId,
                        $subtotal,
                        $voucher !== null ? (int) $voucher['id'] : null,
                        $discount,
                        $total,
                        $nowStr,
                    ]
                );
                $orderId = (int) Database::connection()->lastInsertId();

                foreach ($resolved['items'] as $item) {
                    Database::query(
                        "INSERT INTO order_items (order_id, product_id, product_name, unit_price, quantity, sweetness, bitterness, ice, note, status)
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'waiting')",
                        [
                            $orderId,
                            $item['product_id'],
                            $item['product_name'],
                            $item['unit_price'],
                            $item['quantity'],
                            $item['sweetness'],
                            $item['bitterness'],
                            $item['ice'],
                            $item['note'],
                        ]
                    );
                }

                if ($total > 0) {
                    Database::query(
                        "INSERT INTO payment_transactions (order_id, shift_id, type, method, amount, received_amount, handled_by, created_at)
                         VALUES (?, ?, 'payment', ?, ?, ?, ?, ?)",
                        [
                            $orderId,
                            $shiftId,
                            $payment['method'],
                            $total,
                            $payment['method'] === 'cash' ? $payment['received_amount'] : null,
                            $userId,
                            $nowStr,
                        ]
                    );
                }

                $invoiceNo = Order::nextCode('HD-', 'invoices', 'invoice_no');
                Database::query(
                    'INSERT INTO invoices (order_id, invoice_no, total, issued_by, issued_at, print_count) VALUES (?, ?, ?, ?, ?, 0)',
                    [$orderId, $invoiceNo, $total, $userId, $nowStr]
                );

                if ($voucher !== null) {
                    Voucher::incrementUsedCount((int) $voucher['id']);
                }

                return ['status' => 201, 'order' => Order::findDetailed($orderId)];
            });
        } catch (\PDOException $e) {
            if ($e->getCode() === '23000') {
                $existing = $this->existingOrder($clientRequestId, $userId);
                if ($existing !== null) {
                    Response::json($existing, 200);
                    return;
                }
            }
            throw $e;
        }

        Response::json($outcome['order'], $outcome['status']);
    }

    private function existingOrder(string $clientRequestId, int $userId): ?array
    {
        $existing = Order::findByClientRequestId($clientRequestId);
        if ($existing === null) {
            return null;
        }
        if ((int) $existing['created_by'] !== $userId) {
            throw HttpException::conflict('REQUEST_ID_CONFLICT', 'Mã yêu cầu thanh toán đã được tài khoản khác sử dụng.');
        }
        return Order::findDetailed((int) $existing['id']);
    }

    /** GET /api/orders/{id}: chi tiết đơn */
    public function show(Request $request): void
    {
        $order = Order::findDetailed((int) $request->param('id'));
        if ($order === null) {
            throw HttpException::notFound('Không tìm thấy đơn hàng.');
        }
        Response::json($order);
    }

    /** Kiểm tra định dạng request chung cho preview và tạo đơn. */
    private function validateOrderPayload(array $data, bool $requirePayment): array
    {
        $fields = [];

        $clientRequestId = null;
        if ($requirePayment) {
            $vReq = new Validator($data);
            $clientRequestId = $vReq->string('client_request_id', required: true, min: 1, max: 64);
            try {
                $vReq->throwIfFailed();
            } catch (HttpException $e) {
                $fields += $e->fields;
            }
        }

        $v = new Validator($data);
        $orderType = $v->enum('order_type', Order::ORDER_TYPES, required: true);
        $voucherCode = $v->optionalString('voucher_code', 30);

        $tableId = null;
        if ($orderType === 'dine_in') {
            $tableId = $v->int('table_id', required: true, min: 1);
        } elseif ($orderType === 'takeaway' && $v->has('table_id') && $data['table_id'] !== null) {
            $v->fail('table_id', 'Đơn mang đi không gắn bàn.');
        }

        try {
            $v->throwIfFailed();
        } catch (HttpException $e) {
            $fields += $e->fields;
        }

        $items = [];
        $rawItems = $data['items'] ?? null;
        if (!is_array($rawItems) || !array_is_list($rawItems) || $rawItems === []) {
            $fields['items'] = 'Chọn ít nhất một món.';
        } else {
            foreach ($rawItems as $idx => $rawItem) {
                if (!is_array($rawItem) || (array_is_list($rawItem) && $rawItem !== [])) {
                    $fields["items.{$idx}"] = 'Thông tin món không hợp lệ.';
                    continue;
                }
                try {
                    $items[] = $this->validateItem($rawItem);
                } catch (HttpException $e) {
                    foreach ($e->fields as $k => $msg) {
                        $fields["items.{$idx}.{$k}"] = $msg;
                    }
                }
            }
        }

        $payment = null;
        if ($requirePayment) {
            $rawPayment = $data['payment'] ?? null;
            if (!is_array($rawPayment) || (array_is_list($rawPayment) && $rawPayment !== [])) {
                $fields['payment'] = 'Thiếu thông tin thanh toán.';
            } else {
                $pv = new Validator($rawPayment);
                $method = $pv->enum('method', Order::PAYMENT_METHODS, required: true);
                $received = null;
                if ($method === 'cash') {
                    $received = $pv->int('received_amount', required: true, min: 0, max: 1000000000);
                } elseif ($method === 'transfer' && $pv->has('received_amount') && $rawPayment['received_amount'] !== null) {
                    $pv->fail('received_amount', 'Chuyển khoản không nhập tiền khách đưa.');
                }
                try {
                    $pv->throwIfFailed();
                    $payment = ['method' => $method, 'received_amount' => $received];
                } catch (HttpException $e) {
                    foreach ($e->fields as $k => $msg) {
                        $fields["payment.{$k}"] = $msg;
                    }
                }
            }
        }

        if ($fields !== []) {
            throw HttpException::validation($fields);
        }

        return [
            'client_request_id' => $clientRequestId,
            'order_type'        => $orderType,
            'table_id'          => $tableId,
            'voucher_code'      => $voucherCode,
            'items'             => $items,
            'payment'           => $payment,
        ];
    }

    private function requireActiveTable(int $tableId, bool $lock = false): void
    {
        $table = $lock ? DiningTable::lock($tableId) : DiningTable::find($tableId);
        if ($table === null) {
            throw HttpException::notFound('Không tìm thấy bàn.');
        }
        if (!(bool) $table['is_active']) {
            throw HttpException::conflict('TABLE_UNAVAILABLE', 'Bàn đang ngừng sử dụng.');
        }
    }

    private function validateItem(array $raw): array
    {
        $validator = new Validator($raw);
        $item = [
            'product_id' => $validator->int('product_id', required: true, min: 1),
            'quantity' => $validator->int('quantity', required: true, min: 1, max: 99),
            'sweetness' => $validator->enum('sweetness', Order::SWEETNESS_VALUES),
            'bitterness' => $validator->enum('bitterness', Order::BITTERNESS_VALUES),
            'ice' => $validator->enum('ice', Order::ICE_VALUES),
            'note' => $validator->optionalString('note', 255),
        ];
        $validator->throwIfFailed();
        return $item;
    }

    /** Nạp sản phẩm từ DB, kiểm trạng thái available + cờ tùy chỉnh và tính thành tiền. */
    private function resolveItems(array $items, ?string $field = null): array
    {
        $resolved = [];
        $subtotal = 0;

        foreach ($items as $idx => $item) {
            $prefix = $field ?? "items.{$idx}";
            $pid = (int) $item['product_id'];
            $product = Product::find($pid);
            if ($product === null || $product['status'] !== 'available') {
                throw HttpException::conflict(
                    'PRODUCT_UNAVAILABLE',
                    $product === null ? 'Món không tồn tại.' : "Món \"{$product['name']}\" hiện không bán.",
                    ['product_id' => $pid]
                );
            }

            if (!$product['has_sweetness'] && $item['sweetness'] !== null) {
                throw HttpException::validation(["{$prefix}.sweetness" => "Món {$product['name']} không tùy chỉnh độ ngọt."]);
            }
            if (!$product['has_bitterness'] && $item['bitterness'] !== null) {
                throw HttpException::validation(["{$prefix}.bitterness" => "Món {$product['name']} không tùy chỉnh độ đắng."]);
            }
            if (!$product['has_ice'] && $item['ice'] !== null) {
                throw HttpException::validation(["{$prefix}.ice" => "Món {$product['name']} không tùy chỉnh đá."]);
            }

            $unitPrice = (int) $product['price'];
            $qty = (int) $item['quantity'];
            $lineTotal = $unitPrice * $qty;
            $subtotal += $lineTotal;

            $resolved[] = [
                'product_id'   => $pid,
                'product_name' => $product['name'],
                'unit_price'   => $unitPrice,
                'quantity'     => $qty,
                'line_total'   => $lineTotal,
                'sweetness'    => $item['sweetness'],
                'bitterness'   => $item['bitterness'],
                'ice'          => $item['ice'],
                'note'         => $item['note'],
            ];
        }

        return ['subtotal' => $subtotal, 'items' => $resolved];
    }
}
