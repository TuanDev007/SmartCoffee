<?php

declare(strict_types=1);

namespace App\Models;

use App\Core\Database;
use App\Core\Format;

/** Bảng vouchers (mã giảm giá; D-43, D-48, D-57). */
final class Voucher
{
    private const COLUMNS = 'id, code, discount_type, discount_value, expires_at, usage_limit, used_count, is_active, created_at';

    public static function all(?bool $active): array
    {
        $rows = Database::fetchAll(
            'SELECT ' . self::COLUMNS . ' FROM vouchers' . ($active === null ? '' : ' WHERE is_active = ?') .
            ' ORDER BY created_at DESC, id DESC',
            $active === null ? [] : [(int) $active]
        );
        return array_map([self::class, 'present'], $rows);
    }

    public static function find(int $id, bool $lock = false): ?array
    {
        return Database::fetch(
            'SELECT ' . self::COLUMNS . ' FROM vouchers WHERE id = ?' . ($lock ? ' FOR UPDATE' : ''),
            [$id]
        );
    }

    public static function create(array $data, int $userId): int
    {
        Database::query(
            'INSERT INTO vouchers (code, discount_type, discount_value, expires_at, usage_limit, created_by)
             VALUES (?, ?, ?, ?, ?, ?)',
            [$data['code'], $data['discount_type'], $data['discount_value'], $data['expires_at'], $data['usage_limit'], $userId]
        );
        return (int) Database::connection()->lastInsertId();
    }

    public static function update(int $id, array $data): void
    {
        $map = ['expires_at' => 'expires_at', 'usage_limit' => 'usage_limit', 'is_active' => 'is_active'];
        [$sets, $params] = Sql::sets($map, $data);
        $params[] = $id;
        Database::query("UPDATE vouchers SET {$sets} WHERE id = ?", $params);
    }

    public static function present(array $row): array
    {
        return ['id' => (int) $row['id']] + self::presentBrief($row) + [
            'expires_at' => Format::datetime($row['expires_at']),
            'usage_limit' => (int) $row['usage_limit'],
            'used_count' => (int) $row['used_count'],
            'is_active' => (bool) $row['is_active'],
            'created_at' => Format::datetime($row['created_at']),
        ];
    }

    public static function findByCode(string $code, bool $forUpdate = false): ?array
    {
        $sql = 'SELECT id, code, discount_type, discount_value, expires_at, usage_limit, used_count, is_active
                FROM vouchers
                WHERE code = ?' . ($forUpdate ? ' FOR UPDATE' : '');
        return Database::fetch($sql, [$code]);
    }

    /** Trả về null nếu dùng được; ngược lại trả mã lỗi: VOUCHER_INVALID | VOUCHER_EXPIRED | VOUCHER_USED_UP. */
    public static function validateForUse(?array $voucher, \DateTimeImmutable $now): ?string
    {
        if ($voucher === null || !(bool) $voucher['is_active']) {
            return 'VOUCHER_INVALID';
        }
        if (new \DateTimeImmutable((string) $voucher['expires_at']) < $now) {
            return 'VOUCHER_EXPIRED';
        }
        if ((int) $voucher['used_count'] >= (int) $voucher['usage_limit']) {
            return 'VOUCHER_USED_UP';
        }
        return null;
    }

    public static function computeDiscount(array $voucher, int $subtotal): int
    {
        $value = (int) $voucher['discount_value'];
        if ($voucher['discount_type'] === 'percent') {
            return (int) floor($subtotal * $value / 100);
        }
        return min($value, $subtotal);
    }

    public static function incrementUsedCount(int $id): void
    {
        Database::query('UPDATE vouchers SET used_count = used_count + 1 WHERE id = ?', [$id]);
    }

    public static function presentBrief(array $v): array
    {
        return [
            'code'           => $v['code'],
            'discount_type'  => $v['discount_type'],
            'discount_value' => (int) $v['discount_value'],
        ];
    }

    public static function errorMessage(string $code): string
    {
        return match ($code) {
            'VOUCHER_EXPIRED' => 'Voucher đã hết hạn sử dụng.',
            'VOUCHER_USED_UP' => 'Voucher đã hết lượt sử dụng.',
            default           => 'Mã voucher không hợp lệ hoặc đã tắt.',
        };
    }
}
