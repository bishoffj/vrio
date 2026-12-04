import { describe, expect, it } from "vitest";
import {
  applyMoneyChanges,
  countMoneyTypeWords,
  moneyColumnRole,
  readDumpMoneyColumns,
  readMigrationMoneyChanges,
  readMovementTypes,
  readMovementTypeUses,
} from "../../tools/inventory/parse-money.ts";

const dumpFixture = `
CREATE TABLE \`offers_cycle\` (
  \`offer_cycle_id\` int(11) NOT NULL AUTO_INCREMENT,
  \`offer_cycle_price\` float NOT NULL,
  \`offer_cycle_shipping_price\` decimal(10,2) DEFAULT '0.00',
  \`currency_rate\` decimal(14,12) DEFAULT NULL,
  PRIMARY KEY (\`offer_cycle_id\`)
) ENGINE=InnoDB;
INSERT INTO \`transaction_type\` VALUES
(1,'Sale'),
(2,'Refund');
`;

const migrationFixture = `<?php
class Migration_x {
  public function up() {
    $this->db->query("ALTER TABLE offers_cycle MODIFY COLUMN offer_cycle_price DECIMAL(10,2);");
    $fields = ['item_cost DECIMAL(10,2)'];
    $this->dbforge->add_column('items', $fields);
    // $this->db->query("ALTER TABLE items ADD retired FLOAT(10,2)");
    $column = ['column_type' => 'float', 'column_formula' => 'return (float)str_replace([\\'$\\'], \\'\\', $v->total);'];
    $sql = "SELECT CAST(total AS DECIMAL(10,2))";
    $base_fields = ['gift_card_total DECIMAL(10,2)', 'gift_card_code VARCHAR(20)'];
    $revision_table = array_merge($revision_fields, $base_fields);
    $this->dbforge->add_field($revision_table);
    $this->dbforge->create_table('gift_cards_revision');
    $this->dbforge->add_field($base_fields);
    $this->dbforge->create_table('gift_cards');
    $this->dbforge->create_table('unrelated_table');
  }
}
`;

describe("money columns", () => {
  const base = readDumpMoneyColumns(dumpFixture);

  it("reads decimal and float columns with nullability and default", () => {
    expect(base.map((column) => [column.column, column.type, column.nullable, column.defaultValue])).toEqual([
      ["offer_cycle_price", "FLOAT", false, ""],
      ["offer_cycle_shipping_price", "DECIMAL(10,2)", true, "'0.00'"],
      ["currency_rate", "DECIMAL(14,12)", true, "NULL"],
    ]);
  });

  it("finds the table before or after the column, and accounts for every type word", () => {
    const parsed = readMigrationMoneyChanges("20200101000000_x.php", migrationFixture);
    expect(parsed.changes.map((change) => [change.table, change.column, change.type])).toEqual([
      ["offers_cycle", "offer_cycle_price", "DECIMAL(10,2)"],
      ["items", "item_cost", "DECIMAL(10,2)"],
      ["gift_cards_revision", "gift_card_total", "DECIMAL(10,2)"],
      ["gift_cards", "gift_card_total", "DECIMAL(10,2)"],
    ]);
    expect(parsed.casts).toBe(2);
    expect(parsed.displayTypes).toBe(1);
    expect(parsed.definitions + parsed.casts + parsed.displayTypes).toBe(countMoneyTypeWords(migrationFixture));
  });

  it("is caught by the independent count when a parser drops a column", () => {
    const parsed = readMigrationMoneyChanges("20200101000000_x.php", migrationFixture);
    expect(parsed.definitions - 1 + parsed.casts + parsed.displayTypes).not.toBe(countMoneyTypeWords(migrationFixture));
  });

  it("replays migrations in order on top of the dump", () => {
    const final = applyMoneyChanges(base, readMigrationMoneyChanges("20200101000000_x.php", migrationFixture).changes);
    expect(final.find((column) => column.column === "offer_cycle_price")?.type).toBe("DECIMAL(10,2)");
    expect(final.find((column) => column.column === "item_cost")?.origin).toBe("added 20200101000000_x.php");
  });

  it("tells rates and percentages from amounts", () => {
    expect(moneyColumnRole("currency_rate", "DECIMAL(14,12)")).toBe("rate or percentage");
    expect(moneyColumnRole("merchant_processing_perc", "FLOAT(10,2)")).toBe("rate or percentage");
    expect(moneyColumnRole("transaction_total", "DECIMAL(10,2)")).toBe("amount");
  });
});

describe("movement types", () => {
  it("reads types from the dump and migrations, and tells writes from reads", () => {
    const types = readMovementTypes(dumpFixture, ["$x = ['transaction_type_id' => 10, 'transaction_type_name' => 'Returned Check'];"]);
    expect([...types]).toEqual([
      [1, "Sale"],
      [2, "Refund"],
      [10, "Returned Check"],
    ]);
    const uses = readMovementTypeUses("models/Transaction_m.php", "<?php function refund(){ $row = ['transaction_type_id' => 2]; if($t->transaction_type_id == 1){} }");
    expect(uses.map((use) => [use.enclosingFunction, use.typeId, use.role])).toEqual([
      ["refund", 2, "assigns or filters"],
      ["refund", 1, "compares"],
    ]);
  });
});
