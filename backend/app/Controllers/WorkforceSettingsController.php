<?php
declare(strict_types=1);

namespace App\Controllers;

use App\Models\User;
use App\Core\{Auth, Database, HttpException, Request, Response, Validator};

final class WorkforceSettingsController
{
    private const MINIMUM = [
        'lech_gio_tuan'=>1, 'gio_toi_da_ngay'=>1, 'phut_tre_cho_phep'=>1,
        'phut_vao_som'=>0, 'gio_qua_han_ra_ca'=>1, 'phut_mien_xac_nhan_ra'=>0,
        'ngay_bao_het_han_may'=>1, 'so_ngay_off_thang'=>1, 'ngay_bao_truoc_off'=>1,
        'phu_cap_dem'=>0,
    ];

    private function settings(): array
    {
        return [
            'limits'=>array_intersect_key(array_column(Database::fetchAll('SELECT setting_name,amount FROM hr_limits'),'amount','setting_name'),self::MINIMUM),
            'email'=>Database::fetch('SELECT email FROM hr_notification_settings WHERE id=1')['email'],
            'counter'=>Database::fetch('SELECT failed_attempts,GREATEST(0,CAST(locked_until AS SIGNED)-UNIX_TIMESTAMP()) AS seconds_locked FROM hr_counter_state WHERE id=1'),
            'account'=>User::brief(Auth::user()),
            'devices'=>Database::fetchAll('SELECT id,device_name,activated_at,last_used_at FROM hr_counter_devices ORDER BY id'),
        ];
    }

    public function show(Request $request): void
    {
        Response::json($this->settings());
    }

    public function update(Request $request): void
    {
        $data = $request->json();
        $validator = new Validator($data);
        $values = [];
        foreach (self::MINIMUM as $key=>$min) {
            if ($validator->has($key)) $values[$key] = $validator->int($key,true,$min,2147483647);
        }
        $email = $data['email'] ?? null;
        if (array_key_exists('email',$data) && (!is_string($email) || strlen($email)>254 || ($email!=='' && !filter_var($email,FILTER_VALIDATE_EMAIL)))) {
            $validator->fail('email','Email không hợp lệ.');
        }
        if (isset($values['phu_cap_dem']) && $values['phu_cap_dem']<30 && ($data['confirm_night_rate'] ?? false)!==true) {
            $validator->fail('phu_cap_dem','Cần xác nhận mức phụ cấp dưới 30%.');
        }
        if ((!$values && $email===null) || array_diff_key($data,self::MINIMUM,['email'=>true,'confirm_night_rate'=>true])) {
            $validator->fail('settings','Dữ liệu cài đặt không hợp lệ.');
        }
        $validator->throwIfFailed();
        $result = Database::transaction(function () use ($values,$email) {
            ksort($values);
            foreach ($values as $key=>$value) Database::query('UPDATE hr_limits SET amount=? WHERE setting_name=?',[$value,$key]);
            if ($email!==null) Database::query('UPDATE hr_notification_settings SET email=? WHERE id=1',[$email]);
            return $this->settings();
        });
        Response::json($result);
    }

    public function unlock(Request $request): void
    {
        Database::query('UPDATE hr_counter_state SET locked_until=0, failed_attempts=0 WHERE id=1');
        Response::json(['unlocked'=>true]);
    }

    public function issuePin(Request $request): void
    {
        $employee = (int)$request->param('id');
        $pin = Database::transaction(static function () use ($employee) {
            Database::fetch('SELECT id FROM hr_counter_state WHERE id=1 FOR UPDATE');
            $person = Database::fetch('SELECT employed FROM hr_employees WHERE id=? FOR UPDATE',[$employee]);
            if (!$person) throw HttpException::notFound('Không tìm thấy nhân viên.');
            if (!$person['employed']) throw HttpException::conflict('INACTIVE_EMPLOYEE','Nhân viên đã nghỉ việc.');
            $hashes = array_column(Database::fetchAll('SELECT pin_hash FROM hr_counter_pins'),'pin_hash');
            for ($attempt=0; $attempt<32; $attempt++) {
                $candidate = sprintf('%04d',random_int(0,9999));
                foreach ($hashes as $hash) if (password_verify($candidate,$hash)) continue 2;
                Database::query('INSERT INTO hr_counter_pins(employee_id,pin_hash) VALUES(?,?) ON DUPLICATE KEY UPDATE pin_hash=VALUES(pin_hash)',
                    [$employee,password_hash($candidate,PASSWORD_DEFAULT)]);
                return $candidate;
            }
            throw HttpException::conflict('PIN_UNAVAILABLE','Chưa cấp được PIN. Vui lòng thử lại.');
        });
        header('Cache-Control: no-store');
        Response::json(['pin'=>$pin]);
    }

    public function password(Request $request): void
    {
        $v = new Validator($request->json());
        $current = $v->raw('current_password',true,1,255);
        $new = $v->raw('new_password',true,8,72);
        $v->throwIfFailed();
        if (strlen($new)>72 || str_contains($new,chr(0))) throw HttpException::validation(['new_password'=>'Mật khẩu mới không hợp lệ.']);
        Database::transaction(static function () use ($current,$new) {
            $id = Auth::id();
            $row = Database::fetch('SELECT password_hash FROM users WHERE id=? FOR UPDATE',[$id]);
            if (!$row || !password_verify($current,$row['password_hash'])) throw HttpException::validation(['current_password'=>'Mật khẩu hiện tại chưa đúng.']);
            User::update($id,['password'=>$new]);
        });
        Response::json(['changed'=>true]);
    }
}
