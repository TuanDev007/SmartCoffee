<?php
declare(strict_types=1);

namespace App\Controllers;

use App\Core\{HttpException,Request,Response,Validator};
use App\Models\{Workforce,ScheduleReview};

final class WorkforceController
{
    private function date(mixed $value): string
    {
        $date = is_string($value) ? \DateTimeImmutable::createFromFormat('!Y-m-d',$value) : false;
        if (!$date || $date->format('Y-m-d') !== $value || $value < '1001-01-01' || $value > '9998-12-31') {
            throw HttpException::validation(['date'=>'Ngày phải có dạng YYYY-MM-DD.']);
        }
        return $value;
    }

    public function employees(Request $r): void { Response::json(Workforce::employees()); }
    public function profile(Request $r): void { Response::json(Workforce::profile((int)$r->param('id'))); }

    public function save(Request $r): void
    {
        $id = $r->param('id');
        $v = new Validator($r->json());
        $name = $v->string('full_name',required:true,max:120);
        $position = $v->enum('position',['barista','waiter','cashier'],true);
        $phone = $v->optionalString('phone',32) ?? '';
        $identity = $v->optionalString('identity_no',12) ?? '';
        $address = $v->optionalString('address',255) ?? '';
        $bank = $v->optionalString('bank',120) ?? '';
        $account = $v->optionalString('bank_account',64) ?? '';
        if ($identity !== '' && !preg_match('/^[0-9]{12}$/D',$identity)) $v->fail('identity_no','CCCD phải gồm 12 chữ số.');
        if ($account !== '' && !ctype_digit($account)) $v->fail('bank_account','Số tài khoản chỉ gồm chữ số.');
        $rate = $v->int('hourly_rate',required:true,min:0,max:2147483647);
        $active = $id === null ? true : $v->bool('employed',true);
        $v->throwIfFailed();
        $end = $active ? null : $this->date($r->input('ended_on'));
        $result = Workforce::save($id === null ? null : (int)$id, [$name,$phone,$position,$identity,$address,$bank,$account], $active,$end,$rate);
        Response::json(['id'=>$result], $id === null ? 201 : 200);
    }

    public function template(Request $r): void
    {
        $v = new Validator($r->json());
        $name = $v->string('name',required:true,max:100);
        $clock = '/^(?:[01][0-9]|2[0-3]):[0-5][0-9]$/D';
        $start = $v->string('starts',required:true,pattern:$clock);
        $end = $v->string('ends',required:true,pattern:$clock);
        if ($start === $end) $v->fail('ends','Giờ kết thúc phải khác giờ bắt đầu.');
        $counts = [];
        foreach (['barista','waiter','cashier'] as $role) $counts[] = $v->int($role,required:true,min:0,max:999);
        $v->throwIfFailed();
        Response::json(['id'=>Workforce::createTemplate([$name,$start,$end,...$counts])],201);
    }

    public function week(Request $r): void { Response::json(Workforce::week($this->date($r->query['date'] ?? date('Y-m-d')))); }
    public function review(Request $r): void { Response::json(ScheduleReview::week($this->date($r->query['date'] ?? date('Y-m-d')))); }
    public function assign(Request $r): void
    {
        $v = new Validator($r->json());
        $employee = $v->int('employee_id',required:true,min:1);
        $template = $v->int('template_id',required:true,min:1);
        $v->throwIfFailed();
        Response::json(['id'=>Workforce::assign($this->date($r->input('work_date')),$template,$employee)],201);
    }
    public function remove(Request $r): void { Workforce::remove((int)$r->param('id')); Response::json(['removed'=>true]); }
}
