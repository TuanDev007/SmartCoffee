<?php
declare(strict_types=1);

namespace App\Models;

use App\Core\Database as DB;

final class ScheduleReview
{
    public static function week(string $date): array
    {
        $week = Workforce::week($date);
        $monday = $week['monday'];
        $sunday = $week['sunday'];
        $from = date('Y-m-d',strtotime("$monday -1 day"));
        $to = date('Y-m-d',strtotime("$sunday +1 day"));
        $templates = array_column($week['templates'],null,'id');
        $people = array_column(Workforce::employees(),null,'id');
        $limits = array_column(DB::fetchAll('SELECT * FROM hr_limits'),'amount','setting_name') + [
            'lech_gio_tuan'=>8,'gio_toi_da_ngay'=>8,'phut_tre_cho_phep'=>10
        ];
        $rates = [];
        foreach (DB::fetchAll('SELECT * FROM hr_rates ORDER BY effective_on') as $rate) {
            $rates[$rate['employee_id']][$rate['effective_on']] = $rate['hourly_rate'];
        }
        $groups = $hours = $coverage = $warnings = [];
        foreach (Workforce::assignments($from,$to) as $row) {
            $template = $templates[$row['template_id']];
            $day = $row['work_date'];
            $start = strtotime("$day ".$template['starts']);
            $end = strtotime("$day ".$template['ends']);
            if ($end <= $start) $end = strtotime('+1 day',$end);
            $employee = $row['employee_id'];
            $groups[$employee][] = $row + ['start'=>$start,'end'=>$end,'label'=>$template['name']];
            $key = $day.'-'.$template['id'].'-'.$row['position'];
            $coverage[$key] = ($coverage[$key] ?? 0) + 1;
            for ($part=$start; $part<$end; $part=$midnight) {
                $workDay = date('Y-m-d',$part);
                $midnight = strtotime("$workDay +1 day");
                if ($workDay >= $monday && $workDay <= $sunday) {
                    $hours[$employee][$workDay] = ($hours[$employee][$workDay] ?? 0) + (min($end,$midnight)-$part)/3600;
                }
            }
        }
        $positions = ['barista'=>'Pha chế','cashier'=>'Thu ngân','waiter'=>'Phục vụ'];
        $totals = [];
        foreach ($people as $id=>$person) {
            if ($person['employed']) $totals[$person['position']][$id] = array_sum($hours[$id] ?? []);
        }
        foreach ($totals as $position=>$values) {
            $delta = max($values)-min($values);
            if ($delta > $limits['lech_gio_tuan']) {
                $high = $people[array_search(max($values),$values)]['full_name'];
                $low = $people[array_search(min($values),$values)]['full_name'];
                $warnings[] = "{$positions[$position]}: $high và $low lệch $delta giờ/tuần.";
            }
        }
        $estimated = 0;
        foreach ($hours as $employee=>$days) {
            $history = $rates[$employee] ?? [];
            foreach ($days as $day=>$value) {
                if ($value > $limits['gio_toi_da_ngay']) $warnings[] = "$day · {$people[$employee]['full_name']}: $value giờ trong ngày.";
                $rate = reset($history) ?: 0;
                foreach ($history as $effective=>$amount) {
                    if ($effective > $day) break;
                    $rate = $amount;
                }
                $estimated += $rate*$value;
            }
        }
        for ($i=0;$i<7;$i++) {
            $day = date('Y-m-d',strtotime("$monday +$i days"));
            foreach ($templates as $template) {
                foreach ($positions as $code=>$label) {
                    $missing = $template[$code] - ($coverage[$day.'-'.$template['id'].'-'.$code] ?? 0);
                    if ($missing>0) $warnings[] = "$day · {$template['name']}: thiếu $missing $label.";
                }
            }
        }
        $attendance = DB::fetchAll('SELECT * FROM hr_attendance WHERE clock_in>=? AND clock_in<DATE_ADD(?,INTERVAL 1 DAY) ORDER BY clock_in',[$from,$to]);
        foreach ($groups as $employee=>$slots) {
            usort($slots,fn($a,$b)=>$a['start']<=>$b['start']);
            $matches = self::matchAttendance($slots,array_filter($attendance,fn($p)=>$p['employee_id']===$employee));
            foreach ($slots as $i=>$slot) {
                $day = $slot['work_date'];
                $label = "$day · {$slot['label']} · {$slot['full_name']}";
                for ($j=$i+1;isset($slots[$j]) && $slots[$j]['start']<$slot['end'];$j++) {
                    if ($slots[$j]['work_date'] >= $monday && $day <= $sunday) $warnings[] = "$label: trùng giờ với {$slots[$j]['label']}.";
                }
                if ($day<$monday || $day>$sunday || $slot['end']>time()) continue;
                $punch = $matches[$slot['id']] ?? null;
                if (!$punch) { $warnings[] = "$label: vắng ca."; continue; }
                $late = ($punch['in']-$slot['start'])/60;
                $early = $punch['out'] === null ? 0 : ($slot['end']-$punch['out'])/60;
                if ($late>$limits['phut_tre_cho_phep']) $warnings[] = "$label: đến trễ ".round($late)." phút.";
                if ($early>$limits['phut_tre_cho_phep']) $warnings[] = "$label: về sớm ".round($early)." phút.";
            }
        }
        return ['warnings'=>$warnings,'estimated_wages'=>(int)round($estimated)];
    }

    private static function matchAttendance(array $slots,array $attendance): array
    {
        $matches = [];
        foreach ($attendance as $row) {
            $in = strtotime($row['clock_in']);
            $out = $row['clock_out'] ? strtotime($row['clock_out']) : null;
            $first = null;
            foreach ($slots as $i=>$slot) {
                if ($slot['work_date']!==date('Y-m-d',$in) || $in >= $slot['end'] || ($out!==null && $out <= $slot['start'])) continue;
                if ($first===null || abs($in-$slot['start']) < abs($in-$slots[$first]['start'])) $first=$i;
            }
            if ($first===null) continue;
            $lastEnd = $slots[$first]['start'];
            foreach (array_slice($slots,$first) as $slot) {
                if ($slot['start']<$lastEnd) continue;
                if (($out!==null && $out<=$slot['start']) || ($slot['start']!==$lastEnd && !($row['confirmed'] && $slot['work_date']===$slots[$first]['work_date']))) break;
                $prev = $matches[$slot['id']] ?? null;
                if (!$prev || abs($prev['in']-$slot['start']) > abs($in-$slot['start'])) $matches[$slot['id']]=['in'=>$in,'out'=>$out];
                $lastEnd = $slot['end'];
                if ($out===null) break;
            }
        }
        return $matches;
    }
}
