export interface LocalStackSettings {
  readonly postgresConnectionString: string;
  readonly dynamodbEndpoint: string;
}

function readSetting(name: string, localDefault: string): string {
  const value = process.env[name];
  return value === undefined || value === "" ? localDefault : value;
}

export const localStackSettings: LocalStackSettings = {
  postgresConnectionString: readSetting(
    "VRIO_POSTGRES_URL",
    "postgres://vrio:vrio-local-only@127.0.0.1:55432/vrio",
  ),
  dynamodbEndpoint: readSetting("VRIO_DYNAMODB_ENDPOINT", "http://127.0.0.1:58000"),
};
