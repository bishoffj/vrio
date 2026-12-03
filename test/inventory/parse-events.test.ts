import { describe, expect, it } from "vitest";
import {
  countProducerCalls,
  readEventReferences,
  readEventTypes,
  readResponderSlotAliases,
  readResponderSlotUses,
} from "../../tools/inventory/parse-events.ts";

const modelFixture = `<?php
class Push_event_m extends CI_Model {
  const EVENT_CUSTOMER_CREATED = 1;
  const EVENT_ORDER_OFFER_PAUSED = 42;
  // const EVENT_RETIRED = 99;
}
`;

const producerFixture = `<?php
class Order_m extends CI_Model {
  function change_status($order_offer_id, $status) {
    switch ($status) {
      case 9: $event = Push_event_m::EVENT_ORDER_OFFER_PAUSED; break;
    }
    $this->connect->store_push_event($customer_id, null, $event, ['order_offer_id' => $order_offer_id]);
  }
  function create_customer($customer_id) {
    $this->connect->store_push_event($customer_id, null, Push_event_m::EVENT_CUSTOMER_CREATED);
    // $this->connect->store_push_event($customer_id, null, Push_event_m::EVENT_CUSTOMER_CREATED);
    if ($type == Push_event_m::EVENT_CUSTOMER_CREATED) { return true; }
    $ignored = Push_event_m::EVENT_ORDER_OFFER_PAUSED;
  }
  function lookup() {
    $event = Push_event_m::EVENT_CUSTOMER_CREATED;
    return $event;
  }
}
`;

const connectorFixture = `<?php
class Webhookv2 {
  public function push_event($connection, $push_event, $data) {
    return $this->allowed_campaign($connection, $push_event);
  }
  private function allowed_campaign($connection, $push_event) {
    return in_array($push_event->push_event_type_id, [Push_event_m::EVENT_ORDER_OFFER_PAUSED]);
  }
}
`;

describe("events", () => {
  it("reads event types, ignoring commented ones", () => {
    expect(readEventTypes(modelFixture)).toEqual([
      { name: "EVENT_CUSTOMER_CREATED", id: 1 },
      { name: "EVENT_ORDER_OFFER_PAUSED", id: 42 },
    ]);
  });

  it("classes a constant passed to a producer, directly or through a variable, as produced", () => {
    const parsed = readEventReferences("models/Order_m.php", producerFixture, false);
    expect(parsed.references.map((reference) => [reference.enclosingFunction, reference.eventName, reference.role])).toEqual([
      ["change_status", "EVENT_ORDER_OFFER_PAUSED", "produce"],
      ["create_customer", "EVENT_CUSTOMER_CREATED", "produce"],
      ["create_customer", "EVENT_CUSTOMER_CREATED", "other"],
      ["create_customer", "EVENT_ORDER_OFFER_PAUSED", "other"],
      ["lookup", "EVENT_CUSTOMER_CREATED", "other"],
    ]);
    expect(parsed.producerCalls).toBe(2);
  });

  it("classes every event reference in a connector as consumed, including helper functions", () => {
    const parsed = readEventReferences("libraries/connection/Webhookv2.php", connectorFixture, true);
    expect(parsed.references.map((reference) => [reference.enclosingFunction, reference.role])).toEqual([["allowed_campaign", "consume"]]);
  });

  it("is caught by the independent count when a parser drops a producer call", () => {
    const parsed = readEventReferences("models/Order_m.php", producerFixture, false);
    expect(countProducerCalls(producerFixture)).toBe(2);
    expect(parsed.producerCalls - 1).not.toBe(countProducerCalls(producerFixture));
  });
});

describe("notice slots", () => {
  const source = `<?php
    $this->db->select('campaigns.deliver_responder_id as campaign_deliver_responder_id');
    if ($responder_id = $shipment->campaign_deliver_responder_id) {}
    $offer->refund_responder_id;
    $x = 'refund_responder_id';
  `;

  it("counts slot uses and resolves SQL aliases to the real slot", () => {
    expect([...readResponderSlotUses(source)]).toEqual([
      ["campaign_deliver_responder_id", 1],
      ["refund_responder_id", 2],
    ]);
    expect(readResponderSlotUses(source).has("deliver_responder_id")).toBe(false);
    expect([...readResponderSlotAliases(source)]).toEqual([["campaign_deliver_responder_id", "deliver_responder_id"]]);
  });
});
