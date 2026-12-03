import { describe, expect, it } from "vitest";
import { countFieldKeys, listFieldDefinitions, listRoutableMethods } from "../../tools/inventory/parse-sublytics.ts";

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

  it("is caught by the independent count when a parser drops a definition", () => {
    const droppingParser = (source: string) => listFieldDefinitions("Fields.php", source).slice(1);
    expect(droppingParser(fieldsFixture).length).not.toBe(countFieldKeys(fieldsFixture));
  });
});
