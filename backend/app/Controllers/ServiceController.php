<?php

declare(strict_types=1);

namespace App\Controllers;

use App\Core\Auth;
use App\Core\Database;
use App\Core\Format;
use App\Core\HttpException;
use App\Core\Request;
use App\Core\Response;
use App\Core\Validator;
use App\Models\DiningTable;
use App\Models\Order;
use App\Models\OrderItem;
use App\Models\TableSession;

final class ServiceController
{
    public function queue(Request $request): void
    {
        Response::json(OrderItem::queue());
    }

    public function updateItemStatus(Request $request): void
    {
        $validator = new Validator($request->json());
        $target = $validator->enum('status', ['preparing', 'done', 'served'], required: true);
        $validator->throwIfFailed();
        $id = (int) $request->param('id');
        $item = Database::transaction(function () use ($id, $target): array {
            $current = OrderItem::lockStatus($id);
            if ($current === null) {
                throw HttpException::notFound('Không tìm thấy món trong đơn.');
            }
            if (Auth::role() !== ($target === 'served' ? 'waiter' : 'barista')) {
                throw HttpException::forbidden('Bạn không có quyền chuyển món sang trạng thái này.');
            }
            $previous = ['preparing' => 'waiting', 'done' => 'preparing', 'served' => 'done'];
            if ($current !== $previous[$target]) {
                throw HttpException::conflict('INVALID_STATUS_TRANSITION', 'Món không ở trạng thái cho phép thao tác này.');
            }
            return OrderItem::transition($id, $target, (int) Auth::id());
        });
        Response::json($item);
    }

    public function tableOrders(Request $request): void
    {
        $id = (int) $request->param('id');
        $result = Database::transaction(static function () use ($id): array {
            $table = DiningTable::find($id);
            if ($table === null) {
                throw HttpException::notFound('Không tìm thấy bàn.');
            }
            $session = TableSession::current($id);
            return [
                'table' => ['id' => $id, 'code' => $table['code'], 'status' => $session === null ? 'empty' : 'occupied'],
                'session' => $session === null ? null : [
                    'id' => (int) $session['id'],
                    'started_at' => Format::datetime($session['started_at']),
                ],
                'orders' => $session === null ? [] : Order::forTableSession((int) $session['id']),
            ];
        });
        Response::json($result);
    }

    public function releaseTable(Request $request): void
    {
        $id = (int) $request->param('id');
        $endedAt = Database::transaction(static function () use ($id): string {
            if (DiningTable::lock($id) === null) {
                throw HttpException::notFound('Không tìm thấy bàn.');
            }
            $session = TableSession::current($id, lock: true);
            if ($session === null) {
                throw HttpException::conflict('TABLE_ALREADY_EMPTY', 'Bàn đang trống.');
            }
            $time = (new \DateTimeImmutable())->format('Y-m-d H:i:s');
            TableSession::close((int) $session['id'], (int) Auth::id(), $time);
            return $time;
        });
        Response::json(['table_id' => $id, 'status' => 'empty', 'ended_at' => Format::datetime($endedAt)]);
    }

    public function transferTable(Request $request): void
    {
        $sourceId = (int) $request->param('id');
        $validator = new Validator($request->json());
        $targetId = $validator->int('target_table_id', required: true, min: 1);
        $validator->throwIfFailed();
        $result = Database::transaction(static function () use ($sourceId, $targetId): array {
            $first = DiningTable::lock(min($sourceId, $targetId));
            $second = $sourceId === $targetId ? $first : DiningTable::lock(max($sourceId, $targetId));
            if ($first === null || $second === null) {
                throw HttpException::notFound('Không tìm thấy bàn nguồn hoặc bàn đích.');
            }
            $target = $targetId > $sourceId ? $second : $first;
            if ($sourceId === $targetId || !$target['is_active']) {
                throw HttpException::validation(['target_table_id' => 'Bàn đích phải đang sử dụng và khác bàn nguồn.']);
            }
            $source = TableSession::current($sourceId, lock: true);
            if ($source === null) {
                throw HttpException::conflict('SOURCE_TABLE_EMPTY', 'Bàn nguồn đang trống.');
            }
            $destination = TableSession::current($targetId, lock: true);
            $userId = (int) Auth::id();
            $time = (new \DateTimeImmutable())->format('Y-m-d H:i:s');
            $targetSessionId = $destination === null
                ? TableSession::open($targetId, $userId, $time)
                : (int) $destination['id'];
            $moved = Order::moveTableSession((int) $source['id'], $targetSessionId);
            TableSession::close((int) $source['id'], $userId, $time);
            return [
                'from_table_id' => $sourceId,
                'to_table_id' => $targetId,
                'target_session_id' => $targetSessionId,
                'moved_orders' => $moved,
            ];
        });
        Response::json($result);
    }
}
