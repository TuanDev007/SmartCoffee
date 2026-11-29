<?php

declare(strict_types=1);

namespace App\Controllers;

use App\Core\Database;
use App\Core\HttpException;
use App\Core\Request;
use App\Core\Response;
use App\Models\Invoice;
use App\Models\Order;

final class InvoiceController
{
    public function show(Request $request): void
    {
        $orderId = (int) $request->param('id');
        $detail = Database::transaction(static function () use ($orderId): array {
            $invoice = Invoice::find($orderId);
            if ($invoice === null) {
                throw HttpException::notFound('Không tìm thấy hóa đơn.');
            }
            $store = Invoice::storeSettings();
            if ($store === null) {
                throw HttpException::notFound('Chưa có thông tin cửa hàng để lập hóa đơn.');
            }
            return ['store_settings' => $store, 'invoice' => $invoice, 'order' => Order::findDetailed($orderId)];
        });
        Response::json($detail);
    }

    public function recordPrint(Request $request): void
    {
        $orderId = (int) $request->param('id');
        $result = Database::transaction(static function () use ($orderId): array {
            return Invoice::recordPrint($orderId) ?? throw HttpException::notFound('Không tìm thấy hóa đơn.');
        });
        Response::json($result);
    }
}
