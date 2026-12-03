import { randomUUID } from "node:crypto";
import { mkdir, writeFile } from "node:fs/promises";
import {
  CreateTableCommand,
  DeleteTableCommand,
  DynamoDBClient,
  GetItemCommand,
  PutItemCommand,
} from "@aws-sdk/client-dynamodb";
import pg from "pg";
import { describe, expect, it } from "vitest";
import { localStackSettings } from "./local-stack-settings.js";

const startupAllowanceInMilliseconds = 30_000;
const closedPortPostgres = "postgres://vrio:vrio-local-only@127.0.0.1:1/vrio";
const closedPortDynamodb = "http://127.0.0.1:1";

async function retryUntilDeadline<Result>(attempt: () => Promise<Result>): Promise<Result> {
  const deadline = Date.now() + startupAllowanceInMilliseconds;
  for (;;) {
    try {
      return await attempt();
    } catch (error: unknown) {
      if (Date.now() > deadline) {
        throw error;
      }
      await new Promise((resolve) => setTimeout(resolve, 500));
    }
  }
}

async function roundTripPostgres(connectionString: string): Promise<string> {
  const client = new pg.Client({ connectionString, connectionTimeoutMillis: 2_000 });
  await client.connect();
  try {
    await client.query(
      "create temporary table smoke_check (identifier text primary key, amount_in_minor_units bigint not null)",
    );
    await client.query("insert into smoke_check values ($1, $2)", ["first", "5000"]);
    const stored = await client.query<{ amount_in_minor_units: string }>(
      "select amount_in_minor_units from smoke_check where identifier = $1",
      ["first"],
    );
    if (stored.rows[0]?.amount_in_minor_units !== "5000") {
      throw new Error("Postgres did not return the row it was given");
    }
    const version = await client.query<{ server_version: string }>("show server_version");
    const serverVersion = version.rows[0]?.server_version;
    if (serverVersion === undefined) {
      throw new Error("Postgres returned no server version");
    }
    return serverVersion;
  } finally {
    await client.end();
  }
}

async function roundTripDynamodb(endpoint: string): Promise<void> {
  const client = new DynamoDBClient({
    endpoint,
    region: "local",
    credentials: { accessKeyId: "local", secretAccessKey: "local" },
    maxAttempts: 1,
    requestHandler: { connectionTimeout: 2_000, requestTimeout: 5_000 },
  });
  const tableName = `smoke-check-${randomUUID()}`;
  try {
    await client.send(
      new CreateTableCommand({
        TableName: tableName,
        BillingMode: "PAY_PER_REQUEST",
        AttributeDefinitions: [{ AttributeName: "identifier", AttributeType: "S" }],
        KeySchema: [{ AttributeName: "identifier", KeyType: "HASH" }],
      }),
    );
    await client.send(
      new PutItemCommand({
        TableName: tableName,
        Item: { identifier: { S: "first" }, amountInMinorUnits: { N: "5000" } },
      }),
    );
    const stored = await client.send(
      new GetItemCommand({
        TableName: tableName,
        Key: { identifier: { S: "first" } },
        ConsistentRead: true,
      }),
    );
    if (stored.Item?.amountInMinorUnits?.N !== "5000") {
      throw new Error("DynamoDB Local did not return the item it was given");
    }
    await client.send(new DeleteTableCommand({ TableName: tableName }));
  } finally {
    client.destroy();
  }
}

describe("local stack", () => {
  it("round-trips a row through Postgres and an item through DynamoDB Local", async () => {
    const postgresVersion = await retryUntilDeadline(() =>
      roundTripPostgres(localStackSettings.postgresConnectionString),
    );
    await retryUntilDeadline(() => roundTripDynamodb(localStackSettings.dynamodbEndpoint));

    expect(postgresVersion.startsWith("18.")).toBe(true);

    await mkdir("_diag", { recursive: true });
    await writeFile(
      "_diag/local-stack-smoke.json",
      JSON.stringify(
        {
          checkedAt: new Date().toISOString(),
          postgresServerVersion: postgresVersion,
          dynamodbEndpoint: localStackSettings.dynamodbEndpoint,
          dynamodbRoundTrip: "passed",
        },
        null,
        2,
      ),
    );
  });

  it("fails when pointed at a port where nothing listens, so a pass above means it looked", async () => {
    await expect(roundTripPostgres(closedPortPostgres)).rejects.toThrow();
    await expect(roundTripDynamodb(closedPortDynamodb)).rejects.toThrow();
  });
});
