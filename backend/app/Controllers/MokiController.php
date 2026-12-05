<?php
declare(strict_types=1);
namespace App\Controllers;

use App\Core\{Auth,Database as DB,HttpException,Request,Response,Validator};

final class MokiController
{
    private function snapshot(): array
    {
        $queries = [
            'nhan_vien'=>"SELECT id,full_name,CASE position WHEN 'barista' THEN 'pha_che' WHEN 'cashier' THEN 'thu_ngan' ELSE 'phuc_vu' END,IF(employed,'dang_lam','nghi'),started_on,ended_on,'',IF(TRIM(phone)<>'','1',''),IF(TRIM(identity_no)<>'','1',''),IF(TRIM(address)<>'','1',''),IF(TRIM(bank)<>'','1',''),IF(TRIM(bank_account)<>'','1','') FROM hr_employees",
            'don_gia'=>'SELECT employee_id,hourly_rate,effective_on FROM hr_rates',
            'ca_mau'=>"SELECT id,name,TIME_FORMAT(starts,'%H:%i'),TIME_FORMAT(ends,'%H:%i'),barista,waiter,cashier FROM hr_templates",
            'lich_ca'=>'SELECT id,work_date,template_id,employee_id FROM hr_assignments',
            'ca_lam'=>"SELECT id,employee_id,DATE_FORMAT(clock_in,'%Y-%m-%dT%H:%i:%s+07:00'),DATE_FORMAT(clock_out,'%Y-%m-%dT%H:%i:%s+07:00'),'may',IF(confirmed,DATE_FORMAT(clock_out,'%Y-%m-%dT%H:%i:%s+07:00'),NULL) FROM hr_attendance",
            'don_off'=>"SELECT employee_id,work_date,'','da_duyet',work_date FROM hr_leave_days",
            'cai_dat'=>'SELECT setting_name,amount FROM hr_limits',
        ];
        return DB::transaction(static function () use ($queries) {
            $snapshot = [];
            foreach ($queries as $key=>$sql) $snapshot[$key]=DB::query($sql)->fetchAll(\PDO::FETCH_NUM);
            return $snapshot;
        });
    }

    private function run(array $request): \Generator
    {
        $request['manager']=Auth::id();
        $request['snapshot']=$this->snapshot();
        $process=proc_open([getenv('MOKI_PYTHON') ?: 'python','-B','-X','utf8','worker.py'],
            [['pipe','r'],['pipe','w'],['file','php://stderr','a']],$pipes,dirname(__DIR__,2).'/moki');
        if (!is_resource($process)) throw new \RuntimeException('Không khởi động được Moki.');
        try {
            fwrite($pipes[0],json_encode($request,JSON_THROW_ON_ERROR));
            fclose($pipes[0]);
            $received=false;
            while (($line=fgets($pipes[1]))!==false) {
                $received=true;
                yield json_decode($line,true,512,JSON_THROW_ON_ERROR);
            }
            if (!$received) yield ['loai'=>'loi','noi_dung'=>'Không chạy được Moki. Kiểm tra Python và openpyxl trên máy chủ.'];
        } finally {
            foreach ($pipes as $pipe) if (is_resource($pipe)) fclose($pipe);
            proc_close($process);
        }
    }

    public function history(Request $r): void
    {
        $rows=DB::fetchAll('SELECT id,role AS vai_tro,content AS noi_dung,workspace,created_at AS tao_luc FROM moki_messages WHERE manager_id=? ORDER BY id',[Auth::id()]);
        foreach ($rows as &$row) if ($row['workspace']) $row['workspace']=json_decode($row['workspace'],true);
        Response::json($rows);
    }

    public function clear(Request $r): void
    {
        DB::query('DELETE FROM moki_messages WHERE manager_id=?',[Auth::id()]);
        Response::json(['ok'=>true]);
    }

    public function workspace(Request $r): void
    {
        $v=new Validator($r->json());
        $tool=$v->string('tool',required:true,max:64);
        $v->throwIfFailed();
        $args=$r->input('tham_so',[]);
        if (!is_array($args)) throw HttpException::validation(['tham_so'=>'Tham số không hợp lệ.']);
        foreach ($this->run(['mode'=>'workspace','tool'=>$tool,'args'=>(object)$args]) as $event) {
            if (isset($event['loai'])) throw HttpException::validation(['tool'=>$event['noi_dung']]);
            Response::json($event);
        }
    }

    public function chat(Request $r): void
    {
        $v=new Validator($r->json());
        $question=$v->string('cau_hoi',required:true,max:1000);
        $v->throwIfFailed();
        $id=Auth::id();
        DB::query("INSERT INTO moki_messages(manager_id,role,content) VALUES(?,'user',?)",[$id,$question]);
        $history=array_reverse(DB::fetchAll('SELECT role,content,followup AS hoi_lai FROM moki_messages WHERE manager_id=? ORDER BY id DESC LIMIT 20',[$id]));
        header('Content-Type: application/x-ndjson; charset=utf-8');
        header('Cache-Control: no-store');
        set_time_limit(0);
        foreach ($this->run(['mode'=>'chat','history'=>$history]) as $event) {
            if ($event['loai']==='xong') {
                $ws=$event['workspace']??null;
                DB::query("INSERT INTO moki_messages(manager_id,role,content,workspace,followup) VALUES(?,'assistant',?,?,?)",[$id,$event['noi_dung'],$ws?json_encode($ws,JSON_THROW_ON_ERROR):null,(int)($event['hoi_lai']??false)]);
                $event['id']=(int)DB::connection()->lastInsertId();
            }
            echo json_encode($event,JSON_UNESCAPED_UNICODE|JSON_THROW_ON_ERROR)."\n";
            if (ob_get_level()) ob_flush();
            flush();
        }
    }
}
