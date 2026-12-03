import { describe, expect, it } from "vitest";
import { countExportCalls, listExportCalls, readDerivedFieldSets } from "../../tools/inventory/parse-exports.ts";

const controllerFixture = `<?php
class Transaction extends MY_Controller {
  public function index() {
    if(isset($_POST['export'])){
      $this->export->export($is_vrio ? 'charge' : 'transaction',$index_model,'transactions.transaction_id',$index_method,$filter,$data->search,'transactions.transaction_id');
    }
  }
  public function sales() {
    // $this->export->export('old_sales',$index_model,'id',$index_method,[],[]);
    $this->export->export('sale','sale_m','transactions.transaction_id','get_all_v4',[],$data->search,'transactions.transaction_id',TRUE,$this->search_fields->processing_new());
  }
}
`;

const fieldsFixture = `<?php
class Fields {
  public function charge(){
    $fields = $this->transaction();
    $remove = ['status_type_id','offer_name'];
    foreach($fields as $k => $v){ if(in_array($v['field'],$remove)){ unset($fields[$k]); } }
    return $fields;
  }
  function line_item(){
    $this->_ci->load->library('config/fields/search_fields');
    return $this->_ci->search_fields->line_item();
  }
  public function transaction(){
    return [['field' => 'transaction_id']];
  }
}
`;

describe("export calls", () => {
  const calls = listExportCalls("Transaction", controllerFixture);

  it("lists each live export call with its method and field source", () => {
    expect(calls.map((call) => [call.method, call.exportName, call.fieldSourceFile, call.fieldSourceFunction])).toEqual([
      ["index", "charge or transaction", "libraries/config/Fields.php", "transaction"],
      ["sales", "sale", "libraries/config/fields/Search_fields.php", "processing_new"],
    ]);
  });

  it("is caught by the independent count when a parser drops a call", () => {
    expect(countExportCalls(controllerFixture)).toBe(2);
    expect(calls.slice(1).length).not.toBe(countExportCalls(controllerFixture));
  });
});

describe("derived field sets", () => {
  const derived = readDerivedFieldSets(fieldsFixture);

  it("reads a base set minus a removed list, and a delegation to the list-column fields", () => {
    expect(derived.get("charge")).toEqual({
      base: "transaction",
      baseFile: "libraries/config/Fields.php",
      removed: ["status_type_id", "offer_name"],
    });
    expect(derived.get("line_item")).toEqual({
      base: "line_item",
      baseFile: "libraries/config/fields/Search_fields.php",
      removed: [],
    });
    expect(derived.has("transaction")).toBe(false);
  });
});
