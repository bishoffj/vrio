import { describe, expect, it } from "vitest";
import { countJobsIndependently, indexFunctionOutputs, readFunctionOutputs, readJobs, traceCalls } from "../../tools/inventory/parse-batch.ts";

const batchFixture = `<?php
class Batch extends MY_Controller {
  public function process() {
    if ($company->batch_process_running) { return; }
    $this->company_m->edit(1, ['batch_process_running' => 1]);
    $this->sublyticsbilling->process($transaction);
    $this->_notify();
    $x = '{'; // a brace in a string
  }
  function pause() {
    $this->curl->create($url);
  }
  // public function retired() {}
  private function _notify() {}
  protected function helper() {}
  public function __construct() {}
}
`;

describe("batch jobs", () => {
  const jobs = readJobs("Batch", batchFixture);

  it("lists public jobs with lock flags, calls and outside calls, ignoring comments and private helpers", () => {
    expect(jobs.map((job) => job.method)).toEqual(["process", "pause"]);
    expect(jobs[0]).toMatchObject({
      lockFlags: ["batch_process_running"],
      calls: ["company_m::edit", "sublyticsbilling::process", "self::_notify"],
      external: [],
    });
    expect(jobs[1]).toMatchObject({ calls: ["curl::create"], external: ["http"] });
  });

  it("is caught by the independent count when a parser drops a job", () => {
    expect(countJobsIndependently(batchFixture)).toBe(2);
    expect(jobs.length - 1).not.toBe(countJobsIndependently(batchFixture));
  });

  it("indexes every function's outputs by file and name, including notice slots", () => {
    const index = indexFunctionOutputs("application/libraries/connection/Sublyticsbilling.php", `<?php class S {
      public function process($t) { $id = $offer->cancel_responder_id; $this->_ci->responder_m->send($id); }
    }`);
    expect(index.get("application/libraries/connection/Sublyticsbilling.php::process")).toMatchObject({
      calls: ["responder_m::send"],
      noticeSlots: ["cancel_responder_id"],
    });
  });

  it("recognises email, sms and AWS calls", () => {
    expect(readFunctionOutputs("$this->sendgrid->send($m); $this->twilio->sms($n); $this->s3->put($f);").external).toEqual(["email", "sms", "aws"]);
  });
});

describe("call tracing", () => {
  const outputs = (calls: string[]) => ({ calls, lockFlags: [], noticeSlots: [], external: [] });
  const index = new Map([
    ["lib/Billing.php::process", outputs(["self::charge", "order_m::save"])],
    ["lib/Billing.php::charge", outputs(["self::process", "responder_m::send"])],
    ["models/Order_m.php::save", outputs([])],
    ["models/Responder_m.php::send", outputs(["mailer_m::deliver"])],
    ["models/Mailer_m.php::deliver", outputs([])],
  ]);
  const files = new Map([
    ["billing", "lib/Billing.php"],
    ["order_m", "models/Order_m.php"],
    ["responder_m", "models/Responder_m.php"],
    ["mailer_m", "models/Mailer_m.php"],
  ]);

  it("follows object and same-class calls breadth first to the depth limit, once each", () => {
    const traced = traceCalls("controllers/Batch.php::process", ["billing::process", "load::model", "ghost::run"], index, files, new Set(["load"]), 3);
    expect(traced.reached).toEqual(["lib/Billing.php::process", "lib/Billing.php::charge", "models/Order_m.php::save", "models/Responder_m.php::send"]);
    expect(traced.notFollowed).toEqual(["ghost::run"]);
  });

  it("goes one level further when allowed", () => {
    const traced = traceCalls("controllers/Batch.php::process", ["billing::process"], index, files, new Set(), 4);
    expect(traced.reached).toContain("models/Mailer_m.php::deliver");
  });
});
