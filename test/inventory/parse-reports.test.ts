import { describe, expect, it } from "vitest";
import {
  applyDimensionChanges,
  findMissingDimensions,
  functionBody,
  readDimensionChanges,
  readDimensionDefinitions,
  readReportFile,
  type ReportMetric,
} from "../../tools/inventory/parse-reports.ts";
import { findRecordCountMismatches } from "../../tools/inventory/parse-sublytics.ts";

const reportFixture = `<?php
class Report_active_subscriptions {
  public function report() {
    $data = [
      'report_identifier' => '_act_sub',
      'report_title' => 'Active Subscriptions',
      'category_id' => 3,
      'report_model' => 'get_order_offers',
      'report_date_filter' => 'oo1.date_ordered',
      'report_active' => 1,
      'report_table' => json_encode(['order_offer_next_pending_transaction']),
    ];
  }
  public function filters() {
    $filters = [
      '_overall',
      '_offer', // Offer : comes from the order offer
      // '_retired_dimension',
      'tracking1',
      '_smonth',
    ];
    return $filters;
  }
  public function columns() {
    $columns = [
      [
        'column_select' => '_act_sub_total',
        'column_type' => 'int',
        'column_title' => 'Active Subscriptions',
        'column_query' => '"COUNT(*)"',
        'column_default' => 1,
        'column_formula' => null,
      ],
      /*[
        'column_select' => '_act_sub_old',
        'column_title' => 'Old',
      ],*/
      [
        'column_select' => '_act_sub_rate',
        'column_title' => 'Rate',
        'column_query' => '"SUM(IF(t1.status = 1, 1, 0))"',
        'column_formula' => '{_act_sub_total} / 100',
      ],
    ];
    return $columns;
  }
}
`;

const migrationFixture = `<?php
class Migration_reporting {
  public function up() {
    $data = [
      [
        'filter_name' => 'company_name',
        'filter_title' => 'Overall',
        'filter_url' => '_overall',
        'filter_group' => 'company.company_id',
        'filter_table' => 'company',
        'filter_global' => 1,
      ],
      [
        'filter_title' => 'Offer',
        'filter_url' => '_offer',
        'filter_group' => 'oo1.offer_id',
      ],
    ];
    $this->db->insert_batch('filters', $data);
  }
}
`;

describe("report definitions", () => {
  const parsed = readReportFile("libraries/report/Report_active_subscriptions.php", reportFixture);

  it("reads the report, its dimensions in order, and its metrics", () => {
    expect(parsed.mismatches).toEqual([]);
    expect(parsed.report).toMatchObject({
      identifier: "_act_sub",
      title: "Active Subscriptions",
      categoryId: "3",
      model: "get_order_offers",
      dimensions: ["_overall", "_offer", "tracking1", "_smonth"],
    });
    expect(parsed.metrics.map((metric) => [metric.select, metric.commentedOut])).toEqual([
      ["_act_sub_total", false],
      ["_act_sub_old", true],
      ["_act_sub_rate", false],
    ]);
    expect(parsed.metrics[0]).toMatchObject({ reportIdentifier: "_act_sub", type: "int", query: '"COUNT(*)"', isDefault: "1" });
    expect(parsed.metrics[2]).toMatchObject({ formula: "{_act_sub_total} / 100" });
  });

  it("does not take braces inside strings as the end of a function", () => {
    expect(functionBody("function a() { $x = '}'; $y = 1; } function b() {}", "a")).toBe(" $x = '}'; $y = 1; ");
  });

  it("is caught by the independent count when a parser drops a metric", () => {
    const dropped: ReportMetric[] = parsed.metrics.slice(1);
    expect(findRecordCountMismatches(reportFixture, dropped, "column_select")).toContain("'column_select' records: counted 3, parsed 2");
  });

  it("reports a missing report definition", () => {
    expect(readReportFile("x.php", "<?php class X { public function filters() { return []; } }").mismatches).toContain(
      "expected one live report definition, found 0",
    );
  });
});

describe("dimension catalog", () => {
  const parsed = readDimensionDefinitions("migrations/20191108120000_reporting.php", migrationFixture);

  it("reads dimension definitions from migrations", () => {
    expect(parsed.mismatches).toEqual([]);
    expect(parsed.definitions.map((definition) => [definition.url, definition.title, definition.groupExpression])).toEqual([
      ["_overall", "Overall", "company.company_id"],
      ["_offer", "Offer", "oo1.offer_id"],
    ]);
  });

  it("lists every report dimension that has no definition", () => {
    const report = readReportFile("r.php", reportFixture).report;
    const reports = report === undefined ? [] : [report];
    const catalog = new Set(parsed.definitions.map((definition) => definition.url));
    expect(findMissingDimensions(reports, catalog)).toEqual([
      { report: "_act_sub", dimension: "tracking1" },
      { report: "_act_sub", dimension: "_smonth" },
    ]);
    expect(findMissingDimensions(reports, new Set([...catalog, "tracking1", "_smonth"]))).toEqual([]);
  });
});

const changesFixture = `<?php
class Migration_vrio_249 extends CI_Migration {
  public function up() {
    $filter_add = [
      '_shipments' => ['_ship_state', '_ship_country'],
    ];
    foreach($filter_add as $k => $v){
      foreach($v as $a){
        $this->report_init->add_filter($k,$a);
      }
    }
    $filter_delete = $this->delete_filters();
    foreach($filter_delete as $k => $v){
      foreach($v as $a){
        $this->report_init->delete_filter($k,$a);
      }
    }
    $this->report_init->add_filter('_sub', 'tracking1');
    // $this->report_init->add_filter('_sub', '_retired');
    foreach($rows as $f){
      $this->report_init->add_filter('_stock_dispute',$f->filter_url);
    }
    $other = ['_shipments' => ['_not_this_one']];
    foreach($other as $i => $x){
      $this->report_init->add_filter($report, $dimension);
    }
  }
  private function delete_filters(){
    return [
      '_shipments' => ['_referrer'],
    ];
  }
}
`;

describe("dimension changes in migrations", () => {
  const parsed = readDimensionChanges("migrations/20200208000000_vrio_249.php", changesFixture);

  it("reads literal arrays, arrays returned by a method and literal calls, and counts what it cannot resolve", () => {
    expect(parsed.changes.map((change) => [change.action, change.report, change.dimension])).toEqual([
      ["add", "_shipments", "_ship_state"],
      ["add", "_shipments", "_ship_country"],
      ["delete", "_shipments", "_referrer"],
      ["add", "_sub", "tracking1"],
    ]);
    expect(parsed.calls).toBe(5);
    expect(parsed.unresolvedCalls).toBe(2);
  });

  it("applies additions and removals in order", () => {
    expect(applyDimensionChanges(["_overall", "_referrer"], "_shipments", parsed.changes)).toEqual([
      "_overall",
      "_ship_state",
      "_ship_country",
    ]);
    expect(applyDimensionChanges(["_overall"], "_other", parsed.changes)).toEqual(["_overall"]);
  });
});
