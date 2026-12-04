import { describe, expect, it } from "vitest";
import {
  countPlaceholderLiteralsIndependently,
  countPostbackCallersIndependently,
  placeholderGroup,
  readDataKeyAssignments,
  readLookupValues,
  readPlaceholderLiterals,
  readPostbackCalls,
  readTemplatePlaceholders,
} from "../../tools/inventory/parse-notices.ts";

const billingFixture = `<?php
class Sublyticsbilling {
  public function transaction_postback($transaction) {
    $url = $offer_cycle->transaction_postback_url;
    $find = ['{transaction_id}', '{billing_city}', '{billingcity}'];
    for($i=1;$i<=20;$i++){ $t = "tracking$i"; $find[] = "{".$t."}"; }
    list($a, $b) = $this->postback_request($url, "Transaction");
  }
  public function order_postback($order, $url, $type) {
    list($a, $b) = $this->postback_request($url, "Order");
  }
  // public function retired() { $this->postback_request('{old}', 'x'); }
  private function postback_request($url, $type) { return [1, 2]; }
  public function message() { return "Hello {customer_first_name}"; }
}
`;

describe("placeholders", () => {
  it("reads whole-string placeholders only, ignoring comments and placeholders inside text", () => {
    expect([...readPlaceholderLiterals(billingFixture)]).toEqual([
      ["transaction_id", 1],
      ["billing_city", 1],
      ["billingcity", 1],
    ]);
    expect(countPlaceholderLiteralsIndependently(billingFixture)).toBe(3);
  });

  it("groups spelling variants and reads template placeholders", () => {
    expect(placeholderGroup("billing_city")).toBe(placeholderGroup("billingcity"));
    expect([...readTemplatePlaceholders("<p>Hi {customer_first_name}, {referral_url}</p>")]).toEqual(["customer_first_name", "referral_url"]);
  });

  it("finds placeholders supplied as data keys", () => {
    const found = readDataKeyAssignments("<?php $data = ['old_shipping_city' => $a]; $reward['referral_url'] = $u; if ($x['other'] == 1) {}", new Set(["old_shipping_city", "referral_url", "other"]));
    expect([...found].sort()).toEqual(["old_shipping_city", "referral_url"]);
  });
});

describe("postbacks", () => {
  const calls = readPostbackCalls(billingFixture);

  it("lists senders with the URL setting they read and the placeholders they replace", () => {
    expect(calls.map((call) => [call.function, call.urlSettings.join(" "), call.placeholders.length])).toEqual([
      ["transaction_postback", "transaction_postback_url", 3],
      ["order_postback", "", 0],
    ]);
  });

  it("is caught by the independent count when a parser drops a sender", () => {
    expect(countPostbackCallersIndependently(billingFixture)).toBe(2);
    expect(calls.length - 1).not.toBe(countPostbackCallersIndependently(billingFixture));
  });
});

describe("lookup tables", () => {
  it("reads id and name pairs from the schema dump", () => {
    expect([...readLookupValues("INSERT INTO `notification_methods` VALUES\n(1,'Email'),\n(2,'Text');", "notification_methods")]).toEqual([
      [1, "Email"],
      [2, "Text"],
    ]);
  });
});
