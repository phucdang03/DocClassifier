import type { Confirm, Plan, LibraryItem, Label } from "../src/contracts";
// A regression that widens these contracts also fails the build (unused directive).
// @ts-expect-error document IDs must remain numeric
const invalid: Confirm = { version: "v", document_ids: ["7"] };
// @ts-expect-error the server returns a count
const count: Plan["success"] = "2";
// @ts-expect-error string flags must not be treated as truthy
const fav: LibraryItem["favorite"] = "false";
// @ts-expect-error label IDs are numbers
const label: Label["id"] = "1";
