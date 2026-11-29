<?php

declare(strict_types=1);

namespace App\Models;

use App\Core\Database;
use App\Core\Format;

/** Bảng orders, order_items, payment_transactions và invoices (api-contract đợt 5). */
final class Order
{
    public const ORDER_TYPES = ['dine_in', 'takeaway'];
    public const STATUSES = ['paid', 'cancelled'];
    public const PAYMENT_METHODS = ['cash', 'transfer'];
    public const SWEETNESS_VALUES = ['less', 'normal', 'more'];
    public const BITTERNESS_VALUES = ['less', 'normal', 'more'];
    public const ICE_VALUES = ['none', 'less', 'normal', 'more'];
    private const NET_AMOUNT = "COALESCE(SUM(CASE WHEN type = 'refund' THEN -CAST(amount AS SIGNED) ELSE amount END), 0)";

    public static function findByClientRequestId(string $clientRequestId): ?array
    {
        return Database::fetch(
            'SELECT id, created_by FROM orders WHERE client_request_id = ?',
            [$clientRequestId]
        );
    }

    public static function forTableSession(int $sessionId): array
    {
        $orders = Database::fetchAll(
            'SELECT o.id, u.role FROM orders o JOIN users u ON u.id = o.created_by
             WHERE o.table_session_id = ? ORDER BY o.paid_at, o.id', [$sessionId]
        );
        return array_map(static fn (array $order): array => self::findDetailed((int) $order['id']) + ['seller_role' => $order['role']], $orders);
    }

    public static function listForManagement(?int $shiftId, ?string $status, ?string $code): array
    {
        $conditions = [$shiftId === null ? 's.open_flag = 1' : 'o.shift_id = ?'];
        $params = $shiftId === null ? [] : [$shiftId];
        if ($status !== null) {
            $conditions[] = 'o.status = ?';
            $params[] = $status;
        }
        if ($code !== null) {
            $conditions[] = 'LOCATE(?, o.code) > 0';
            $params[] = $code;
        }
        $rows = Database::fetchAll(
            "SELECT o.id, o.code, o.order_type, o.shift_id, o.status, o.subtotal, o.discount, o.total, o.paid_at,
                    t.id AS table_id, t.code AS table_code,
                    (SELECT COUNT(*) FROM order_items oi WHERE oi.order_id = o.id) AS item_count,
                    (SELECT " . self::NET_AMOUNT . "
                       FROM payment_transactions p WHERE p.order_id = o.id) AS net_amount
             FROM orders o JOIN shifts s ON s.id = o.shift_id
             LEFT JOIN table_sessions ts ON ts.id = o.table_session_id
             LEFT JOIN dining_tables t ON t.id = ts.table_id
             WHERE " . implode(' AND ', $conditions) . ' ORDER BY o.paid_at DESC, o.id DESC',
            $params
        );
        return array_map(static fn (array $row): array => [
            'id' => (int) $row['id'],
            'code' => $row['code'],
            'order_type' => $row['order_type'],
            'table' => $row['table_id'] === null ? null : ['id' => (int) $row['table_id'], 'code' => $row['table_code']],
            'shift_id' => (int) $row['shift_id'],
            'status' => $row['status'],
            'subtotal' => (int) $row['subtotal'],
            'discount' => (int) $row['discount'],
            'total' => (int) $row['total'],
            'net_amount' => (int) $row['net_amount'],
            'paid_at' => Format::datetime($row['paid_at']),
            'item_count' => (int) $row['item_count'],
        ], $rows);
    }

    public static function moveTableSession(int $sourceSessionId, int $targetSessionId): int
    {
        return Database::query(
            'UPDATE orders SET table_session_id = ? WHERE table_session_id = ?',
            [$targetSessionId, $sourceSessionId]
        )->rowCount();
    }

    public static function lockForCancellation(int $id): ?array
    {
        return Database::fetch('SELECT shift_id, status, subtotal, discount FROM orders WHERE id = ? FOR UPDATE', [$id]);
    }

    /** Gọi trong transaction sau khi đã khóa ca và đơn. */
    public static function cancel(int $id, int $shiftId, int $userId, string $reason, string $method): void
    {
        $row = Database::fetch(
            'SELECT ' . self::NET_AMOUNT . ' AS net_amount FROM payment_transactions WHERE order_id = ?',
            [$id]
        );
        $refund = (int) $row['net_amount'];
        $time = (new \DateTimeImmutable())->format('Y-m-d H:i:s');
        Database::query(
            "UPDATE orders SET status = 'cancelled', cancelled_by = ?, cancelled_at = ?, cancel_reason = ? WHERE id = ?",
            [$userId, $time, $reason, $id]
        );
        Database::query(
            "UPDATE order_items SET status = 'cancelled', cancelled_by = ?, cancelled_at = ?, cancel_reason = ?
             WHERE order_id = ? AND status NOT IN ('cancelled', 'replaced')",
            [$userId, $time, $reason, $id]
        );
        if ($refund > 0) {
            Database::query(
                "INSERT INTO payment_transactions (order_id, shift_id, type, method, amount, handled_by, reason, created_at)
                 VALUES (?, ?, 'refund', ?, ?, ?, ?, ?)",
                [$id, $shiftId, $method, $refund, $userId, $reason, $time]
            );
        }
    }

    /** Sinh mã đơn (SC-ddmm-NNN) hoặc số hóa đơn (HD-ddmm-NNN). */
    public static function nextCode(string $prefix, string $table, string $column): string
    {
        $allowed = ['orders' => 'code', 'invoices' => 'invoice_no'];
        if (($allowed[$table] ?? null) !== $column) {
            throw new \InvalidArgumentException('Invalid code sequence target.');
        }
        $now = new \DateTimeImmutable();
        $dayPrefix = $prefix . $now->format('dm') . '-';
        $row = Database::fetch(
            "SELECT COALESCE(MAX(CAST(SUBSTRING({$column}, ?) AS UNSIGNED)), 0) AS max_seq FROM {$table} WHERE {$column} LIKE ?",
            [strlen($dayPrefix) + 1, $dayPrefix . '%']
        );
        $next = (int) ($row['max_seq'] ?? 0) + 1;
        return $dayPrefix . str_pad((string) $next, 3, '0', STR_PAD_LEFT);
    }

    public static function findDetailed(int $id): ?array
    {
        $order = Database::fetch(
            'SELECT o.id, o.code, o.order_type, o.table_session_id, o.shift_id, o.created_by, o.status,
                    o.subtotal, o.voucher_id, o.discount, o.total, o.paid_at,
                    o.cancelled_at, o.cancel_reason,
                    dt.id AS table_id, dt.code AS table_code,
                    v.code AS voucher_code, v.discount_type, v.discount_value,
                    i.invoice_no,
                    cb.full_name AS created_by_name, cb.staff_code AS created_by_code,
                    cab.full_name AS cancelled_by_name
             FROM orders o
             LEFT JOIN table_sessions ts ON ts.id = o.table_session_id
             LEFT JOIN dining_tables dt ON dt.id = ts.table_id
             LEFT JOIN vouchers v ON v.id = o.voucher_id
             LEFT JOIN invoices i ON i.order_id = o.id
             JOIN users cb ON cb.id = o.created_by
             LEFT JOIN users cab ON cab.id = o.cancelled_by
             WHERE o.id = ?',
            [$id]
        );
        if ($order === null) {
            return null;
        }

        $itemRows = Database::fetchAll(
            'SELECT id, product_id, product_name, unit_price, quantity,
                    sweetness, bitterness, ice, note, status,
                    replaces_item_id, cancel_reason, cancelled_at, served_at, created_at
             FROM order_items
             WHERE order_id = ?
             ORDER BY id',
            [$id]
        );

        $txRows = Database::fetchAll(
            'SELECT pt.id, pt.type, pt.method, pt.amount, pt.received_amount, pt.order_item_id,
                    pt.reason, pt.created_at,
                    u.full_name, u.staff_code, u.role
             FROM payment_transactions pt
             JOIN users u ON u.id = pt.handled_by
             WHERE pt.order_id = ?
             ORDER BY pt.id',
            [$id]
        );

        $payment = null;
        $transactions = [];
        foreach ($txRows as $tx) {
            $amount = (int) $tx['amount'];
            $received = $tx['received_amount'] === null ? null : (int) $tx['received_amount'];
            $item = [
                'id'              => (int) $tx['id'],
                'type'            => $tx['type'],
                'method'          => $tx['method'],
                'amount'          => $amount,
                'received_amount' => $received,
                'order_item_id'   => $tx['order_item_id'] === null ? null : (int) $tx['order_item_id'],
                'handled_by'      => [
                    'full_name'  => $tx['full_name'],
                    'staff_code' => $tx['staff_code'],
                    'role'       => $tx['role'],
                ],
                'reason'     => $tx['reason'],
                'created_at' => Format::datetime((string) $tx['created_at']),
            ];
            $transactions[] = $item;

            if ($tx['type'] === 'payment') {
                $payment = [
                    'method'          => $tx['method'],
                    'amount'          => $amount,
                    'received_amount' => $received,
                    'change'          => $received !== null ? $received - $amount : null,
                ];
            }
        }

        return [
            'id'         => (int) $order['id'],
            'code'       => $order['code'],
            'order_type' => $order['order_type'],
            'status'     => $order['status'],
            'shift_id'   => (int) $order['shift_id'],
            'table'      => $order['table_id'] !== null ? [
                'id'   => (int) $order['table_id'],
                'code' => $order['table_code'],
            ] : null,
            'voucher'    => $order['voucher_code'] !== null ? [
                'code'           => $order['voucher_code'],
                'discount_type'  => $order['discount_type'],
                'discount_value' => (int) $order['discount_value'],
            ] : null,
            'subtotal'      => (int) $order['subtotal'],
            'discount'      => (int) $order['discount'],
            'total'         => (int) $order['total'],
            'payment'       => $payment,
            'invoice_no'    => $order['invoice_no'],
            'paid_at'       => Format::datetime((string) $order['paid_at']),
            'created_by'    => [
                'id'         => (int) $order['created_by'],
                'full_name'  => $order['created_by_name'],
                'staff_code' => $order['created_by_code'],
            ],
            'cancel_reason' => $order['cancel_reason'],
            'cancelled_at'  => Format::datetime($order['cancelled_at'] === null ? null : (string) $order['cancelled_at']),
            'cancelled_by'  => $order['cancelled_by_name'],
            'items'         => array_map(static fn (array $r): array => [
                'id'               => (int) $r['id'],
                'product_id'       => (int) $r['product_id'],
                'product_name'     => $r['product_name'],
                'unit_price'       => (int) $r['unit_price'],
                'quantity'         => (int) $r['quantity'],
                'sweetness'        => $r['sweetness'],
                'bitterness'       => $r['bitterness'],
                'ice'              => $r['ice'],
                'note'             => $r['note'],
                'status'           => $r['status'],
                'replaces_item_id' => $r['replaces_item_id'] === null ? null : (int) $r['replaces_item_id'],
                'cancel_reason'    => $r['cancel_reason'],
                'cancelled_at'     => Format::datetime($r['cancelled_at'] === null ? null : (string) $r['cancelled_at']),
                'served_at'        => Format::datetime($r['served_at'] === null ? null : (string) $r['served_at']),
                'created_at'       => Format::datetime((string) $r['created_at']),
            ], $itemRows),
            'transactions' => $transactions,
        ];
    }
}
