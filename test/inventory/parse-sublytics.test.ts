import { describe, expect, it } from "vitest";
import {
  countFieldKeys,
  fieldKindOf,
  findCountMismatches,
  listFieldDefinitions,
  listRoutableMethods,
  type FieldDefinition,
} from "../../tools/inventory/parse-sublytics.ts";

const controllerFixture = `<?php
class Offer extends MY_Controller {
  function __construct() {
    $this->add_api_method("index", ["post"]);
    $this->add_api_method("view", ["get", "post"]);
  }
  public function index() {
    $data->page = 'config/index/index';
  }
  function view($offer_id = NULL) {
    $data->page = IS_VRIO ? 'structure_vrio/view' : 'offer/view';
  }
  public function doDelete() {
    echo json_encode([]);
  }
  private function get_timeframe($type) {}
  protected function helper() {}
  public function _remap() {}
  // public function commented_out() {}
}
`;

const fieldsFixture = `<?php
class Fields {
  public function offer() {
    return [
      [
        'field' => 'offer_name',
        'input_type' => 'text',
        'name' => 'Offer Name',
        'desc' => 'the <b>name</b> shown to customers',
        'editable' => TRUE,
        'admin_only' => FALSE,
        'required' => TRUE,
      ],
      [
        'field' => 'offer_secret_flag',
        'input_type' => 'select',
        'name' => 'Internal Flag',
        'admin_only' => TRUE,
        'required' => FALSE,
      ],
    ];
  }
  public function item() {
    $x = ['field' => $dynamic, 'name' => 'Computed'];
    return $x;
  }
}
`;

const listColumnsFixture = `<?php
class Search_fields {
  public function sale($linked = false) {
    $fields = [
      [
        'field' => 'sale_id',
        'name' => "Sale ID",
        'admin_only' => FALSE,
        'default' => TRUE, // should it default on index page
        'display' => TRUE,
        'query' => 'transactions.transaction_id',
      ],
      [
        'name' => 'Customer',
        'field' => 'customer_name',
        'admin_only' => FALSE,
        'default' => check_subdomain(['cliks']), // tenant-specific
        'display' => !$linked,
        'value' => $this->options(['query' => 'not a column key']),
        'query' => 'CONCAT(customers.first_name," ",customers.last_name)',
        'export' => 'CONCAT(customers.first_name," ",customers.last_name)',
      ],
      /*[
        'field' => 'transaction_type_id',
        'name' => "Type",
        'default' => TRUE,
        'display' => TRUE,
      ],*/
      // ['field' => 'old_column', 'display' => FALSE, 'default' => FALSE],
      [
        'field' => 'avatar', // 'accept' => "image/*",
        'name' => 'Avatar',
        'accept' => "image/*",
        'default' => FALSE,
        'display' => FALSE,
      ],
    ];
  }
}
`;

const listColumnsFile = "application/libraries/config/fields/Search_fields.php";

describe("listRoutableMethods", () => {
  it("lists public methods that the old CRM routes to, with their API verbs", () => {
    const methods = listRoutableMethods("Offer", controllerFixture);
    expect(methods.map((entry) => entry.method)).toEqual(["index", "view", "doDelete"]);
    expect(methods.map((entry) => entry.pages)).toEqual([
      ["config/index/index"],
      ["offer/view", "structure_vrio/view"],
      [],
    ]);
    expect(methods.find((entry) => entry.method === "view")?.applicationProgrammingInterfaceVerbs).toEqual([
      "get",
      "post",
    ]);
  });
});

describe("listFieldDefinitions", () => {
  it("reads every field definition with its label, type and flags", () => {
    const fields = listFieldDefinitions("Fields.php", fieldsFixture);
    expect(fields).toHaveLength(countFieldKeys(fieldsFixture));
    expect(fields.map((entry) => entry.field)).toEqual(["offer_name", "offer_secret_flag", "(computed)"]);
    expect(fields[0]).toMatchObject({
      enclosingFunction: "offer",
      displayName: "Offer Name",
      inputType: "text",
      required: "TRUE",
      adminOnly: "FALSE",
      description: "the name shown to customers",
    });
    expect(fields[1]).toMatchObject({ displayName: "Internal Flag", adminOnly: "TRUE" });
    expect(fields[2]).toMatchObject({ enclosingFunction: "item", displayName: "Computed" });
  });

  it("passes its own independent counts", () => {
    expect(findCountMismatches(fieldsFixture, listFieldDefinitions("Fields.php", fieldsFixture))).toEqual([]);
    expect(findCountMismatches(listColumnsFixture, listFieldDefinitions(listColumnsFile, listColumnsFixture))).toEqual([]);
  });

  it("is caught by the independent count when a parser drops a definition", () => {
    const droppingParser = (source: string) => listFieldDefinitions("Fields.php", source).slice(1);
    expect(findCountMismatches(fieldsFixture, droppingParser(fieldsFixture))).toContain(
      "field definitions: counted 3, parsed 2",
    );
  });
});

describe("list columns", () => {
  const columns = listFieldDefinitions(listColumnsFile, listColumnsFixture);

  it("reads the picker flags, keeping tenant-specific and computed expressions as written", () => {
    expect(columns.map((entry) => entry.field)).toEqual(["sale_id", "customer_name", "transaction_type_id", "old_column", "avatar"]);
    expect(columns[0]).toMatchObject({
      kind: "list column",
      commentedOut: false,
      displayName: "Sale ID",
      columnOffered: "TRUE",
      columnDefault: "TRUE",
      exportQuery: "",
      query: "transactions.transaction_id",
    });
    expect(columns[1]).toMatchObject({
      displayName: "Customer",
      columnOffered: "!$linked",
      columnDefault: "check_subdomain(['cliks'])",
      query: 'CONCAT(customers.first_name," ",customers.last_name)',
      exportQuery: 'CONCAT(customers.first_name," ",customers.last_name)',
    });
    expect(columns[4]).toMatchObject({ displayName: "Avatar", commentedOut: false, columnOffered: "FALSE" });
  });

  it("marks definitions inside block and line comments, and reads them", () => {
    expect(columns.map((entry) => entry.commentedOut)).toEqual([false, false, true, true, false]);
    expect(columns[2]).toMatchObject({ displayName: "Type", columnDefault: "TRUE", line: 24 });
    expect(columns[3]).toMatchObject({ columnOffered: "FALSE", line: 29 });
  });

  it("is caught by the independent count when a parser ignores comments", () => {
    const commentBlindParser = (source: string): FieldDefinition[] =>
      listFieldDefinitions(listColumnsFile, source).map((entry) => ({ ...entry, commentedOut: false }));
    expect(findCountMismatches(listColumnsFixture, commentBlindParser(listColumnsFixture))).toContain(
      "live field definitions: counted 3, parsed 5",
    );
  });

  it("is caught by the independent count when a parser loses a column key", () => {
    const keyLosingParser = (source: string): FieldDefinition[] =>
      listFieldDefinitions(listColumnsFile, source).map((entry) => ({
        ...entry,
        declaredKeys: entry.declaredKeys.filter((key) => key !== "display" || entry.field !== "customer_name"),
      }));
    expect(findCountMismatches(listColumnsFixture, keyLosingParser(listColumnsFixture))).toContain(
      "'display' on live definitions: counted 3, parsed 2",
    );
  });

  it("names the kind from the declaring file", () => {
    expect(fieldKindOf("application/libraries/config/Search.php")).toBe("search filter");
    expect(fieldKindOf(listColumnsFile)).toBe("list column");
    expect(fieldKindOf("application/libraries/config/Fields.php")).toBe("form field");
    expect(fieldKindOf("application/libraries/config/fields/Checkout_fields.php")).toBe("form field");
  });
});
