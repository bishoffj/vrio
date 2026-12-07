"""PAR-OFF-019 and PAR-OFF-020: the date rules, called directly in the old code.

Today's date cannot be moved in the running app, so this calls the old system's own
set_timeframe() (application/helpers/timeframe_helper.php, loaded unchanged inside the web
container) with chosen start dates and a timeframe object built in memory (its $temp argument).

019 (a) "+1 month" from 31 Jan; then from the result, the way the scheduler passes the day of
    month (from the date counted from, because the billing day is not stored at signup), and with
    the billing day 31 stored. (b) "day 31 of next month" and "last day (99) of next month" from 15 Jan.
020 quarter and year rules given a start date (read: they ignore it and use today); the
    "this week <day>" rule (read: only Sunday steps back a week, 145).
"""
import json
import subprocess

import oldsys as o

PHP = r'''<?php
define('BASEPATH', '/var/www/html/system/');
class L { function model($m) {} }
class CI { public $load; function __construct() { $this->load = new L(); } }
$__ci = new CI();
function &get_instance() { global $__ci; return $__ci; }
function log_message($a, $b) {}
function has_sublytics_billing() { return true; }
require '/var/www/html/application/helpers/timeframe_helper.php';
$fields = ['timeframe_type','timeframe_operator','timeframe_number','timeframe_operator_value','timeframe_operator_end',
 'timeframe_number_end','timeframe_operator_value_end','timeframe_weekday_operator','timeframe_weekday_day',
 'timeframe_monthday_operator','timeframe_monthday_operator_value','timeframe_monthday_day','timeframe_weekday_operator_end',
 'timeframe_weekday_day_end','timeframe_monthday_operator_end','timeframe_monthday_operator_value_end','timeframe_monthday_day_end',
 'timeframe_quarter_operator','timeframe_quarter_day','timeframe_quarter_operator_end','timeframe_quarter_day_end',
 'timeframe_year_operator','timeframe_year_day','timeframe_year_operator_end','timeframe_year_day_end',
 'timeframe_value','timeframe_value_end','timeframe_name'];
function tf($set) { global $fields; $t = new stdClass(); foreach ($fields as $f) $t->$f = null; $t->timeframe_type = 1; $t->timeframe_name = 'probe';
  foreach ($set as $k => $v) $t->{'timeframe_'.$k} = $v; return $t; }
function run_case($set, $start, $dom) { $r = set_timeframe(null, $start, $dom, false, false, false, tf($set)); return $r['dates']['date_begin']; }
$plus1m = ['value' => 1, 'operator' => 2, 'number' => 1, 'operator_value' => 2];
$out = [
 'today' => date('Y-m-d'),
 '019a_jan31' => run_case($plus1m, '2027-01-31', null),
 '019a_feb28_dom28' => run_case($plus1m, '2027-02-28', 28),
 '019a_feb28_dom31' => run_case($plus1m, '2027-02-28', 31),
 '019b_next_month_day31' => run_case(['value' => 3, 'monthday_operator' => 3, 'monthday_day' => 31], '2027-01-15', null),
 '019b_next_month_day99' => run_case(['value' => 3, 'monthday_operator' => 3, 'monthday_day' => 99], '2027-01-15', null),
 '020_next_quarter_day1_from_2027-05-15' => run_case(['value' => 4, 'quarter_operator' => 3, 'quarter_day' => 1], '2027-05-15', null),
 '020_next_year_day1_from_2028-06-01' => run_case(['value' => 5, 'year_operator' => 3, 'year_day' => 1], '2028-06-01', null),
 '020_this_week_wednesday_from_wed_2027-01-13' => run_case(['value' => 2, 'weekday_operator' => 1, 'weekday_day' => 3], '2027-01-13', null),
 '020_this_week_saturday_from_wed_2027-01-13' => run_case(['value' => 2, 'weekday_operator' => 1, 'weekday_day' => 6], '2027-01-13', null),
 '020_this_week_sunday_from_wed_2027-01-13' => run_case(['value' => 2, 'weekday_operator' => 1, 'weekday_day' => 0], '2027-01-13', null),
];
echo json_encode($out);
'''


def run():
    proc = subprocess.run(["docker", "exec", "-i", "sublytics-web-crm2", "php"], input=PHP,
                          capture_output=True, text=True)
    result = {"scenario": "PAR-OFF-019 / PAR-OFF-020", "stderr": proc.stderr[-2000:]}
    try:
        out = json.loads(proc.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        result["verdict"] = "ERROR: harness output " + proc.stdout[-500:] + " " + proc.stderr[-500:]
        return result
    result["dates"] = out
    result["verdict"] = "RECORDED: " + "; ".join(f"{k} = {v}" for k, v in out.items())
    return result
