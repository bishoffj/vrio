import { describe, expect, it } from "vitest";
import {
  controllerAndMethodOf,
  countAllowlistEntriesIndependently,
  countSpecOperationsIndependently,
  readLegacyAllowlist,
  readSpecOperations,
} from "../../tools/inventory/parse-api.ts";

const apiFixture = `<?php
class Api extends MY_Controller {
  private $legacy_endpoints = [
    'campaign' => ['index' => ['post'], 'view' => ['get']],
    'order_offer' => ['docancel' => ['post'], 'doadd' => ['api_token', 'post']],
    // 'retired' => ['index' => ['post']],
  ];
  private $legacy_aliases = ['subscription' => 'order_offer'];
}
`;

const constantsFixture = `<?php
define('LEGACY_API_ALLOWED_SUBDOMAINS', [
  'aspire', 'demo',
  // 'gone',
]);
`;

const specFixture = JSON.stringify({
  swagger: "2.0",
  parameters: { userId: { name: "user_id", in: "query", required: true } },
  paths: {
    "/subscription/doCancel": {
      post: { operationId: "cancel", parameters: [{ $ref: "#/parameters/userId" }, { name: "order_offer_id", in: "formData", required: true }], responses: { "200": { schema: { $ref: "#/definitions/CancelResponse" } } } },
    },
    "/campaign/view/{campaign_id}": {
      get: { parameters: [{ name: "campaign_id", in: "path", required: true }], responses: { "200": { schema: { $ref: "#/definitions/CampaignViewResponse" } } } },
    },
    "/authenticate": { post: { responses: {} } },
  },
  definitions: {
    BaseSuccessResponse: { type: "object", properties: { success: { type: "boolean" }, message: { type: "string" } } },
    CancelResponse: { allOf: [{ $ref: "#/definitions/BaseSuccessResponse" }] },
    CampaignViewResponse: {
      allOf: [
        { $ref: "#/definitions/BaseSuccessResponse" },
        { type: "object", properties: { data: { type: "object", properties: { campaign: { $ref: "#/definitions/Campaign" } } } } },
      ],
    },
    Campaign: { type: "object", properties: { id: { type: "integer" }, campaign_name: { type: "string" } } },
  },
});

describe("legacy allowlist", () => {
  const allowlist = readLegacyAllowlist(apiFixture, constantsFixture);

  it("reads endpoints with their verbs, aliases and allowed subdomains, ignoring comments", () => {
    expect([...allowlist.endpoints]).toEqual([
      ["campaign/index", ["post"]],
      ["campaign/view", ["get"]],
      ["order_offer/docancel", ["post"]],
      ["order_offer/doadd", ["api_token", "post"]],
    ]);
    expect([...allowlist.aliases]).toEqual([["subscription", "order_offer"]]);
    expect(allowlist.subdomains).toEqual(["aspire", "demo"]);
  });

  it("is caught by the independent count when a parser drops an entry", () => {
    expect(countAllowlistEntriesIndependently(apiFixture)).toBe(4);
    expect(allowlist.endpoints.size - 1).not.toBe(countAllowlistEntriesIndependently(apiFixture));
  });
});

describe("published specification", () => {
  const operations = readSpecOperations(specFixture, new Map([["subscription", "order_offer"]]));

  it("maps paths to controller and method through aliases, and resolves shared parameters", () => {
    expect(operations.map((operation) => [operation.path, operation.verb, operation.controller, operation.method])).toEqual([
      ["/subscription/doCancel", "post", "order_offer", "docancel"],
      ["/campaign/view/{campaign_id}", "get", "campaign", "view"],
      ["/authenticate", "post", "api", "authenticate"],
    ]);
    expect(operations[0]?.parameters).toEqual(["user_id (query, required)", "order_offer_id (formData, required)"]);
    expect(operations[0]?.requestFields).toEqual(["order_offer_id"]);
  });

  it("reads response fields through allOf and into the data record", () => {
    expect(operations[1]?.responseFields).toEqual(["success", "message", "data", "data.campaign.id", "data.campaign.campaign_name"]);
    expect(operations[0]?.responseFields).toEqual(["success", "message"]);
  });

  it("counts operations independently", () => {
    expect(countSpecOperationsIndependently(specFixture)).toBe(3);
  });

  it("defaults the method to index", () => {
    expect(controllerAndMethodOf("/campaign", new Map())).toEqual({ controller: "campaign", method: "index" });
  });
});
