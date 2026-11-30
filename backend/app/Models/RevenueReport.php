<?php

declare(strict_types=1);

namespace App\Models;

use App\Core\Database;
use DateTimeImmutable;

final class RevenueReport
{
    public static function totals(DateTimeImmutable $start, DateTimeImmutable $end): array
    {
        $totals = Database::fetch(
            "SELECT
                COALESCE(SUM(CASE WHEN type = 'payment' THEN amount ELSE 0 END), 0) AS sales,
                COALESCE(SUM(CASE WHEN type = 'extra_charge' THEN amount ELSE 0 END), 0) AS extra_charges,
                COALESCE(SUM(CASE WHEN type = 'refund' THEN amount ELSE 0 END), 0) AS refunds
             FROM payment_transactions
             WHERE created_at BETWEEN ? AND ?",
            [$start->format('Y-m-d 00:00:00'), $end->format('Y-m-d 23:59:59')]
        );

        $sales = (int) $totals['sales'];
        $extra_charges = (int) $totals['extra_charges'];
        $refunds = (int) $totals['refunds'];

        return [
            'sales' => $sales,
            'extra_charges' => $extra_charges,
            'refunds' => $refunds,
            'net_revenue' => $sales + $extra_charges - $refunds,
        ];
    }
}
