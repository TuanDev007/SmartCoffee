<?php

declare(strict_types=1);

namespace App\Models;

use App\Core\Database;

final class OrderAdjustment
{
    public static function lockItem(int $orderId, int $itemId): ?array
    {
        return Database::fetch(
            'SELECT id, status, unit_price, quantity, replaces_item_id FROM order_items WHERE order_id = ? AND id = ? FOR UPDATE',
            [$orderId, $itemId]
        );
    }

    public static function effectiveAmount(int $orderId, array $order, array $item): int
    {
        $lineTotal = (int) $item['unit_price'] * (int) $item['quantity'];
        $discount = (int) $order['discount'];
        if ($item['replaces_item_id'] !== null || $discount === 0) {
            return $lineTotal;
        }

        // Giá và số lượng của các dòng gốc được giữ nguyên kể cả sau hủy/đổi.
        $originals = Database::fetchAll(
            'SELECT id, unit_price * quantity AS line_total,
                    (CAST(unit_price AS DECIMAL(22,0)) * quantity * ?) DIV ? AS discount_share
             FROM order_items WHERE order_id = ? AND replaces_item_id IS NULL ORDER BY id DESC',
            [$discount, (int) $order['subtotal'], $orderId]
        );
        $remaining = $discount - (int) array_sum(array_column($originals, 'discount_share'));
        foreach ($originals as $original) {
            $baseShare = (int) $original['discount_share'];
            $extraShare = min($remaining, (int) $original['line_total'] - $baseShare);
            if ((int) $original['id'] === (int) $item['id']) {
                return $lineTotal - $baseShare - $extraShare;
            }
            $remaining -= $extraShare;
        }
        throw new \LogicException('Không tìm thấy dòng món gốc để phân bổ giảm giá.');
    }

    public static function mark(int $itemId, string $status, int $userId, string $reason, string $time): void
    {
        Database::query(
            'UPDATE order_items SET status = ?, cancelled_by = ?, cancelled_at = ?, cancel_reason = ? WHERE id = ?',
            [$status, $userId, $time, $reason, $itemId]
        );
    }

    public static function addReplacement(int $orderId, int $itemId, array $newItem): void
    {
        Database::query(
            "INSERT INTO order_items (order_id, product_id, product_name, unit_price, quantity, sweetness,
                                      bitterness, ice, note, status, replaces_item_id)
             VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'waiting', ?)",
            [$orderId, $newItem['product_id'], $newItem['product_name'], $newItem['unit_price'], $newItem['quantity'],
                $newItem['sweetness'], $newItem['bitterness'], $newItem['ice'], $newItem['note'], $itemId]
        );
    }

    public static function recordPayment(
        int $orderId, int $itemId, int $shiftId, int $userId, string $type,
        string $method, int $amount, ?int $received, string $reason, string $time
    ): void {
        Database::query(
            'INSERT INTO payment_transactions (order_id, order_item_id, shift_id, handled_by, type, method,
                                               amount, received_amount, reason, created_at)
             VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
            [$orderId, $itemId, $shiftId, $userId, $type, $method, $amount, $received, $reason, $time]
        );
    }
}
