<?php

declare(strict_types=1);

namespace App\Models;

use App\Core\Database;

final class TableSession
{
    public static function current(int $tableId, bool $lock = false): ?array
    {
        return Database::fetch(
            'SELECT id, started_at FROM table_sessions WHERE open_table_id = ?' . ($lock ? ' FOR UPDATE' : ''),
            [$tableId]
        );
    }

    public static function open(int $tableId, int $userId, string $time): int
    {
        Database::query(
            'INSERT INTO table_sessions (table_id, started_at, started_by) VALUES (?, ?, ?)',
            [$tableId, $time, $userId]
        );
        return (int) Database::connection()->lastInsertId();
    }

    public static function close(int $sessionId, int $userId, string $time): void
    {
        Database::query(
            'UPDATE table_sessions SET ended_at = ?, ended_by = ? WHERE id = ?',
            [$time, $userId, $sessionId]
        );
    }
}
