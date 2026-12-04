<?php
declare(strict_types=1);

function setup_workforce(PDO $db, bool $demo): void
{
    $dir = dirname(__DIR__) . '/database/';
    $db->exec(file_get_contents($dir . 'workforce.sql'));
    if (!$demo) return;
    $tables = [
        'employees' => 'id,full_name,phone,position,employed,started_on,ended_on,identity_no,address,bank,bank_account',
        'rates' => 'employee_id,effective_on,hourly_rate',
        'templates' => 'id,name,starts,ends,barista,waiter,cashier',
        'assignments' => 'id,work_date,template_id,employee_id',
        'leave_days' => 'employee_id,work_date',
        'attendance' => 'id,employee_id,clock_in,clock_out,confirmed',
        'limits' => 'setting_name,amount',
    ];
    $db->beginTransaction();
    try {
        $inserted = $db->exec("INSERT IGNORE INTO hr_imports(version) VALUES ('son-hung-134cd76')");
        if ($inserted) {
            $data = json_decode(file_get_contents($dir . 'workforce-demo.json'), true, flags: JSON_THROW_ON_ERROR);
            foreach ($tables as $table => $columns) {
                if ($db->query("SELECT 1 FROM hr_$table LIMIT 1")->fetchColumn()) {
                    throw new RuntimeException('Chỉ nhập bộ demo vào các bảng nhân sự trống.');
                }
                $marks = implode(',', array_fill(0, count(explode(',', $columns)), '?'));
                $stmt = $db->prepare("INSERT INTO hr_$table ($columns) VALUES ($marks)");
                foreach ($data[$table] as $row) $stmt->execute($row);
            }
        }
        $db->commit();
    } catch (Throwable $error) {
        $db->rollBack();
        throw $error;
    }
}
