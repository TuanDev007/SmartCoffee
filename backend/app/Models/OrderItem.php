<?php

declare(strict_types=1);

namespace App\Models;

use App\Core\Database;
use App\Core\Format;

final class OrderItem
{
    private const DETAILS = 'SELECT oi.id, oi.order_id, oi.product_name, oi.quantity, oi.sweetness,
                                    oi.bitterness, oi.ice, oi.note, oi.status, oi.created_at, oi.served_at,
                                    o.code AS order_code, o.order_type, t.id AS table_id, t.code AS table_code
                             FROM order_items oi
                             JOIN orders o ON o.id = oi.order_id
                             LEFT JOIN table_sessions s ON s.id = o.table_session_id
                             LEFT JOIN dining_tables t ON t.id = s.table_id';

    public static function queue(): array
    {
        $rows = Database::fetchAll(self::DETAILS .
            " WHERE oi.status IN ('waiting', 'preparing') AND o.status = 'paid' ORDER BY oi.created_at, oi.id");
        return array_map([self::class, 'present'], $rows);
    }

    public static function lockStatus(int $id): ?string
    {
        return Database::fetch('SELECT status FROM order_items WHERE id = ? FOR UPDATE', [$id])['status'] ?? null;
    }

    public static function transition(int $id, string $status, int $userId): array
    {
        $time = (new \DateTimeImmutable())->format('Y-m-d H:i:s');
        match ($status) {
            'preparing' => Database::query("UPDATE order_items SET status = 'preparing' WHERE id = ?", [$id]),
            'done' => Database::query("UPDATE order_items SET status = 'done', prepared_by = ? WHERE id = ?", [$userId, $id]),
            'served' => Database::query("UPDATE order_items SET status = 'served', served_by = ?, served_at = ? WHERE id = ?", [$userId, $time, $id]),
        };
        return self::present(Database::fetch(self::DETAILS . ' WHERE oi.id = ?', [$id]));
    }

    private static function present(array $row): array
    {
        $row['id'] = (int) $row['id'];
        $row['order_id'] = (int) $row['order_id'];
        $row['quantity'] = (int) $row['quantity'];
        $row['table'] = $row['table_id'] === null ? null : ['id' => (int) $row['table_id'], 'code' => $row['table_code']];
        $row['created_at'] = Format::datetime($row['created_at']);
        $row['served_at'] = Format::datetime($row['served_at']);
        unset($row['table_id'], $row['table_code']);
        return $row;
    }
}
