import { describe, expect, it } from "vitest";
import {
  countApiEventsIndependently,
  countForwardAssignmentsIndependently,
  isMoneyLikeField,
  readForwardAssignments,
  readSchemaFields,
  readTemplateRoutes,
  requiredLibraries,
  sublyticsEndpointOf,
} from "../../tools/inventory/parse-vrio-api.ts";

const templateFixture = `Resources:
  OrderFunction:
    Type: AWS::Serverless::Function
    Properties:
      Handler: src/orders.lambdaHandler
      Events:
        GetOrder:
          Type: Api
          Properties:
            Path: /orders/{order_id}
            Method: get
        PostProcess:
          Type: Api # comment
          Properties:
            Path: /orders/{order_id}/process
            Method: POST
  OrderLogGroup:
    Type: AWS::Logs::LogGroup
  LambdaRole:
    Type: AWS::IAM::Role
    Properties:
      Path: /
`;

const handlerFixture = `const order = require("../lib/order");
function handleOrder(event, parameters) {
  if (event?.httpMethod === "PUT" || event?.httpMethod === "PATCH") {
    parameters.settings.url = "/order/doUpdate";
  } else if (event.resource === "/orders/{order_id}") {
    parameters.settings.url = "/order/view/" + encodeURIComponent(id);
  }
}
function handleOrders(event, parameters) {
  if (event.httpMethod === "POST") {
    parameters.settings.url = "/order/doAdd";
  } else {
    parameters.settings.url = "/order/index";
  }
  // parameters.settings.url = "/order/retired";
  return api.request(parameters.settings.url);
}
function handleOrderPost(event, parameters) {
  if (event.resource === "/orders/{order_id}/process") {
    parameters.settings.url = "/order/doProcess";
  } else if (event.httpMethod === "DELETE") {
    parameters.settings.url = "/order/doDelete";
  }
}
`;

describe("vrio-api routes", () => {
  it("reads routes with their function, handler, path and method", () => {
    expect(readTemplateRoutes(templateFixture).map((route) => [route.function, route.handler, route.method, route.path])).toEqual([
      ["OrderFunction", "src/orders.lambdaHandler", "GET", "/orders/{order_id}"],
      ["OrderFunction", "src/orders.lambdaHandler", "POST", "/orders/{order_id}/process"],
    ]);
    expect(countApiEventsIndependently(templateFixture)).toBe(2);
  });

  it("reads where each handler forwards, from the nearest condition only", () => {
    expect(readForwardAssignments("src/orders.js", handlerFixture).map((assignment) => [assignment.url, assignment.resource, assignment.method])).toEqual([
      ["/order/doUpdate", "", "PUT"],
      ["/order/view", "/orders/{order_id}", ""],
      ["/order/doAdd", "", "POST"],
      ["/order/index", "", ""],
      ["/order/doProcess", "/orders/{order_id}/process", ""],
      ["/order/doDelete", "", "DELETE"],
    ]);
  });

  it("is caught by the independent count when a parser drops an assignment, and ignores reads and comments", () => {
    expect(countForwardAssignmentsIndependently(handlerFixture)).toBe(6);
    expect(readForwardAssignments("src/orders.js", handlerFixture).length - 1).not.toBe(countForwardAssignmentsIndependently(handlerFixture));
  });

  it("follows required libraries and maps URLs to legacy endpoints", () => {
    expect(requiredLibraries(handlerFixture)).toEqual(["lib/order.js"]);
    expect(sublyticsEndpointOf("/order/view")).toBe("order/view");
    expect(sublyticsEndpointOf("/order_offer")).toBe("order_offer/index");
  });
});

describe("vrio-api schemas", () => {
  const schema = JSON.stringify({
    type: "object",
    required: ["order_id"],
    allOf: [{ properties: { success: { type: "boolean" } } }],
    properties: {
      order_id: { type: "integer" },
      offers: { type: "array", items: { type: "object", properties: { offer_price: { type: "string" } } } },
    },
  });

  it("reads field paths through allOf and arrays, with type and required", () => {
    expect(readSchemaFields(schema).map((field) => [field.path, field.type, field.required])).toEqual([
      ["success", "boolean", false],
      ["order_id", "integer", true],
      ["offers", "array", false],
      ["offers[].offer_price", "string", false],
    ]);
  });

  it("tells amount fields from look-alikes", () => {
    expect(isMoneyLikeField("offers[].offer_price", "string")).toBe(true);
    expect(isMoneyLikeField("line_item_tax_usd", "string")).toBe(true);
    expect(isMoneyLikeField("shipping_profile_code", "string")).toBe(false);
    expect(isMoneyLikeField("shipping_profile_active", "boolean")).toBe(false);
    expect(isMoneyLikeField("free_shipping", "boolean")).toBe(false);
  });
});
