<?php

declare(strict_types=1);

namespace App\Controllers;

use App\Core\Request;
use App\Core\Response;
use App\Core\Validator;
use App\Models\RevenueReport;
use DateTimeImmutable;
use DateTimeZone;

final class RevenueReportController
{
    public function show(Request $request): void
    {
        $validator = new Validator($request->query);
        $period = $validator->enum('period', ['day', 'week', 'month']) ?? 'day';
        $date = $validator->string('date', min: 10, max: 10, pattern: '/^[1-9][0-9]{3}-[0-9]{2}-[0-9]{2}$/D');
        $validator->throwIfFailed();

        $timezone = new DateTimeZone('Asia/Ho_Chi_Minh');
        $anchor = $date === null ? new DateTimeImmutable('today', $timezone)
            : DateTimeImmutable::createFromFormat('!Y-m-d', $date, $timezone);
        if ($anchor === false || ($date !== null && $anchor->format('Y-m-d') !== $date)) {
            $validator->fail('date', 'Chọn ngày hợp lệ theo định dạng YYYY-MM-DD.');
            $validator->throwIfFailed();
        }

        $start = match ($period) {
            'week' => $anchor->modify('monday this week'),
            'month' => $anchor->modify('first day of this month'),
            default => $anchor,
        };
        $end = match ($period) {
            'week' => $start->modify('+6 days'),
            'month' => $start->modify('last day of this month'),
            default => $start,
        };
        if (strlen($end->format('Y')) !== 4 || (int) $start->format('Y') < 1000) {
            $validator->fail('date', 'Kỳ báo cáo nằm ngoài phạm vi ngày được hỗ trợ.');
            $validator->throwIfFailed();
        }

        Response::json([
            'period' => $period,
            'date' => $anchor->format('Y-m-d'),
            'start_date' => $start->format('Y-m-d'),
            'end_date' => $end->format('Y-m-d'),
        ] + RevenueReport::totals($start, $end));
    }
}
