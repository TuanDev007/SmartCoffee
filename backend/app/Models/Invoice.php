<?php

declare(strict_types=1);

namespace App\Models;

use App\Core\Database;
use App\Core\Format;

final class Invoice
{
    public static function find(int $orderId): ?array
    {
        $row = Database::fetch(
            'SELECT i.invoice_no, i.issued_at, i.print_count, i.last_printed_at,
                    u.id AS issuer_id, u.full_name, u.staff_code
             FROM invoices i JOIN users u ON u.id = i.issued_by WHERE i.order_id = ?',
            [$orderId]
        );
        return $row === null ? null : self::printDetails($row) + [
            'issued_at' => Format::datetime($row['issued_at']),
            'issued_by' => [
                'id' => (int) $row['issuer_id'],
                'full_name' => $row['full_name'],
                'staff_code' => $row['staff_code'],
            ],
        ];
    }

    public static function storeSettings(): ?array
    {
        return Database::fetch('SELECT store_name, address, phone, wifi_info, bill_footer FROM store_settings WHERE id = 1');
    }

    public static function recordPrint(int $orderId): ?array
    {
        $updated = Database::query(
            'UPDATE invoices SET print_count = print_count + 1, last_printed_at = NOW() WHERE order_id = ?',
            [$orderId]
        );
        if ($updated->rowCount() === 0) {
            return null;
        }
        return self::printDetails(Database::fetch(
            'SELECT invoice_no, print_count, last_printed_at FROM invoices WHERE order_id = ?',
            [$orderId]
        ));
    }

    public static function forShift(int $shiftId): array
    {
        $rows = Database::fetchAll(
            'SELECT o.id AS order_id, o.code AS order_code, o.status, i.invoice_no, i.total, i.issued_at,
                    i.print_count, i.last_printed_at
             FROM invoices i JOIN orders o ON o.id = i.order_id
             WHERE o.shift_id = ? ORDER BY i.issued_at DESC, i.id DESC',
            [$shiftId]
        );
        return array_map(static fn (array $row): array => self::printDetails($row) + [
            'order_id' => (int) $row['order_id'],
            'order_code' => $row['order_code'],
            'status' => $row['status'],
            'total' => (int) $row['total'],
            'issued_at' => Format::datetime($row['issued_at']),
        ], $rows);
    }

    private static function printDetails(array $row): array
    {
        return [
            'invoice_no' => $row['invoice_no'],
            'print_count' => (int) $row['print_count'],
            'last_printed_at' => Format::datetime($row['last_printed_at']),
        ];
    }
}
