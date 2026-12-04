<?php
declare(strict_types=1);

namespace App\Models;

use App\Core\Database as DB;
use App\Core\HttpException;

final class Workforce
{
    public static function employees(): array
    {
        return DB::fetchAll("SELECT e.id,full_name,phone,position,employed,started_on,ended_on,
            (SELECT hourly_rate FROM hr_rates WHERE employee_id=e.id AND effective_on<=CURDATE()
             ORDER BY effective_on DESC LIMIT 1) AS hourly_rate
            FROM hr_employees e ORDER BY employed DESC,full_name,id");
    }

    public static function profile(int $id): array
    {
        $row = DB::fetch('SELECT * FROM hr_employees WHERE id=?', [$id]);
        if (!$row) throw HttpException::notFound('Không tìm thấy hồ sơ.');
        $row['rates'] = DB::fetchAll('SELECT effective_on,hourly_rate FROM hr_rates WHERE employee_id=? ORDER BY effective_on DESC', [$id]);
        return $row;
    }

    public static function save(?int $id, array $fields, bool $employed, ?string $end, int $rate): int
    {
        return DB::transaction(function ($db) use ($id, $fields, $employed, $end, $rate) {
            if ($id === null) {
                DB::query('INSERT INTO hr_employees(full_name,phone,position,identity_no,address,bank,bank_account,employed,started_on)
                    VALUES(?,?,?,?,?,?,?,1,CURDATE())', $fields);
                $id = (int)$db->lastInsertId();
            } else {
                $old = DB::fetch('SELECT started_on FROM hr_employees WHERE id=? FOR UPDATE', [$id]);
                if (!$old) throw HttpException::notFound('Không tìm thấy hồ sơ.');
                if (!$employed) {
                    $last = DB::fetch('SELECT DATE(MAX(COALESCE(clock_out,clock_in))) AS day FROM hr_attendance WHERE employee_id=?', [$id]);
                    if (!$end || $end < max($old['started_on'], $last['day'] ?? '') || $end > date('Y-m-d')) {
                        throw HttpException::validation(['ended_on'=>'Ngày làm cuối không hợp lệ.']);
                    }
                }
                DB::query('UPDATE hr_employees SET full_name=?,phone=?,position=?,identity_no=?,address=?,bank=?,bank_account=?,employed=?,ended_on=? WHERE id=?',
                    [...$fields,(int)$employed,$employed ? null : $end,$id]);
            }
            $existing = DB::fetch('SELECT hourly_rate FROM hr_rates WHERE employee_id=? AND effective_on<=CURDATE() ORDER BY effective_on DESC LIMIT 1', [$id]);
            if (!$existing || (int)$existing['hourly_rate'] !== $rate) {
                DB::query('INSERT INTO hr_rates(employee_id,effective_on,hourly_rate) VALUES(?,CURDATE(),?)
                    ON DUPLICATE KEY UPDATE hourly_rate=VALUES(hourly_rate)', [$id,$rate]);
            }
            return $id;
        });
    }

    public static function createTemplate(array $fields): int
    {
        DB::query('INSERT INTO hr_templates(name,starts,ends,barista,waiter,cashier) VALUES(?,?,?,?,?,?)',$fields);
        return (int) DB::connection()->lastInsertId();
    }

    public static function week(string $date): array
    {
        $start = new \DateTimeImmutable($date);
        $monday = $start->modify('monday this week');
        $sunday = $monday->modify('+6 days');
        return [
            'monday'=>$monday->format('Y-m-d'), 'sunday'=>$sunday->format('Y-m-d'),
            'templates'=>DB::fetchAll('SELECT * FROM hr_templates ORDER BY starts,id'),
            'assignments'=>self::assignments($monday->format('Y-m-d'), $sunday->format('Y-m-d')),
        ];
    }

    public static function assignments(string $from, string $to): array
    {
        return DB::fetchAll('SELECT a.*,e.full_name,e.position FROM hr_assignments a JOIN hr_employees e ON e.id=a.employee_id
            WHERE work_date BETWEEN ? AND ? ORDER BY work_date,template_id,full_name,a.id', [$from,$to]);
    }

    public static function assign(string $date, int $template, int $employee): int
    {
        return DB::transaction(function ($db) use ($date,$template,$employee) {
            $person = DB::fetch('SELECT employed FROM hr_employees WHERE id=? FOR UPDATE', [$employee]);
            if (!$person) throw HttpException::notFound('Không tìm thấy nhân viên.');
            if (!$person['employed']) throw HttpException::conflict('INACTIVE_EMPLOYEE','Nhân viên đã nghỉ việc.');
            if (!DB::fetch('SELECT id FROM hr_templates WHERE id=?', [$template])) throw HttpException::notFound('Không tìm thấy ca mẫu.');
            if (DB::fetch('SELECT employee_id FROM hr_leave_days WHERE employee_id=? AND work_date=?', [$employee,$date])) {
                throw HttpException::conflict('APPROVED_LEAVE','Nhân viên đã được duyệt nghỉ ngày này.');
            }
            if (DB::fetch('SELECT id FROM hr_assignments WHERE work_date=? AND template_id=? AND employee_id=?', [$date,$template,$employee])) {
                throw HttpException::conflict('ALREADY_ASSIGNED','Nhân viên đã có trong ca này.');
            }
            DB::query('INSERT INTO hr_assignments(work_date,template_id,employee_id) VALUES(?,?,?)', [$date,$template,$employee]);
            return (int)$db->lastInsertId();
        });
    }

    public static function remove(int $id): void
    {
        if (!DB::query('DELETE FROM hr_assignments WHERE id=?', [$id])->rowCount()) throw HttpException::notFound('Không tìm thấy lượt phân ca.');
    }
}
