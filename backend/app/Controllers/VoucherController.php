<?php

declare(strict_types=1);

namespace App\Controllers;

use App\Core\Auth;
use App\Core\Database;
use App\Core\HttpException;
use App\Core\Request;
use App\Core\Response;
use App\Core\Validator;
use App\Models\Voucher;

final class VoucherController
{
    private const UINT_MAX = 4294967295;

    public function index(Request $request): void
    {
        $active = match ($request->query['is_active'] ?? '') {
            '' => null,
            '1', 'true' => true,
            '0', 'false' => false,
            default => throw HttpException::validation(['is_active' => 'Chọn 1 hoặc 0.']),
        };
        Response::json(Voucher::all($active));
    }

    public function store(Request $request): void
    {
        $validator = new Validator($request->json());
        $type = $validator->enum('discount_type', ['percent', 'amount'], required: true);
        $data = [
            'code' => $validator->string('code', required: true, max: 30),
            'discount_type' => $type,
            'discount_value' => $validator->int('discount_value', required: true, min: 1, max: $type === 'percent' ? 100 : self::UINT_MAX),
            'expires_at' => $this->expiry($validator),
            'usage_limit' => $validator->int('usage_limit', required: true, min: 1, max: self::UINT_MAX),
        ];
        $validator->throwIfFailed();
        try {
            $id = Voucher::create($data, (int) Auth::id());
        } catch (\PDOException $error) {
            if ((int) ($error->errorInfo[1] ?? 0) === 1062) {
                throw HttpException::conflict('CODE_TAKEN', 'Mã voucher đã tồn tại.');
            }
            throw $error;
        }
        Response::json(Voucher::present(Voucher::find($id)), 201);
    }

    public function update(Request $request): void
    {
        $id = (int) $request->param('id');
        $validator = new Validator($request->json());
        $data = [];
        if ($validator->has('expires_at')) {
            $data['expires_at'] = $this->expiry($validator);
        }
        if ($validator->has('usage_limit')) {
            $data['usage_limit'] = $validator->int('usage_limit', required: true, min: 1, max: self::UINT_MAX);
        }
        if ($validator->has('is_active')) {
            $data['is_active'] = $validator->bool('is_active', required: true);
        }
        if ($data === []) {
            $validator->fail('_', 'Gửi ít nhất một trường: expires_at, usage_limit, is_active.');
        }
        $validator->throwIfFailed();

        $voucher = Database::transaction(static function () use ($id, $data): array {
            $current = Voucher::find($id, lock: true);
            if ($current === null) {
                throw HttpException::notFound('Không tìm thấy voucher.');
            }
            if (isset($data['usage_limit']) && $data['usage_limit'] < (int) $current['used_count']) {
                throw HttpException::validation(['usage_limit' => 'Số lượt tối đa phải ít nhất bằng số lượt đã dùng.']);
            }
            Voucher::update($id, $data);
            return Voucher::present(array_replace($current, $data));
        });
        Response::json($voucher);
    }

    private function expiry(Validator $validator): ?string
    {
        $value = $validator->string('expires_at', required: true, max: 25);
        if ($value === null) {
            return null;
        }
        $format = '/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-](?:0\d|1[0-4]):[0-5]\d)$/D';
        $time = preg_match($format, $value) ? \DateTimeImmutable::createFromFormat(DATE_ATOM, $value) : false;
        if ($time === false || \DateTimeImmutable::getLastErrors() !== false) {
            $validator->fail('expires_at', 'Nhập thời hạn theo ISO 8601 có múi giờ.');
            return null;
        }
        $local = $time->setTimezone(new \DateTimeZone('Asia/Ho_Chi_Minh'));
        if ((int) $local->format('Y') < 1000 || (int) $local->format('Y') > 9999) {
            $validator->fail('expires_at', 'Năm phải nằm trong khoảng từ 1000 đến 9999.');
            return null;
        }
        return $local->format('Y-m-d H:i:s');
    }
}
