import { readFile } from "node:fs/promises";
import { gunzipSync } from "node:zlib";
import { diffRowsByKey, parseCSV, sha256Text, type DatasetVersion } from "../src/core/index.ts";

const folder = new URL("../public/research/federal-oversight/", import.meta.url);
const expected: Record<string, string> = JSON.parse(await readFile(new URL("extract-hashes.json", folder), "utf8"));
async function snapshot(year: number, timestamp: string) {
  const name = `snapshot-${year}.csv.gz`;
  const raw = gunzipSync(await readFile(new URL(name, folder)));
  const csv = raw.toString("utf8");
  const table = parseCSV(csv);
  const sha256 = await sha256Text(csv);
  if (sha256 !== expected[name]) throw new Error(`Source projection mismatch for ${name}`);
  return { table, meta: { fileName: name, sha256, hashVerified: true,
    generatedAt: timestamp, rowCount: table.rows.length, byteSize: raw.length } };
}
const old = await snapshot(2024, "2025-01-23T21:14:13Z");
const next = await snapshot(2025, "2026-05-14T12:36:20Z");
const dataset: DatasetVersion = { projectName: "OMB inventory oversight", baselineName: "2024", currentName: "2025",
  baselineRows: old.table.rows, baselineLineNumbers: old.table.lineNumbers, baselineMeta: old.meta,
  currentRows: next.table.rows, currentLineNumbers: next.table.lineNumbers, currentMeta: next.meta,
  columns: old.table.columns, primaryKey: "key", ruleVersion: "federal-inventory-1", isDemo: false, dataOrigin: "PUBLIC" };
const counts: Record<string, number> = {};
for (const diff of diffRowsByKey(dataset)) counts[diff.kind] = (counts[diff.kind] ?? 0) + 1;
const coverage = JSON.parse(await readFile(new URL("coverage.json", folder), "utf8"));
if (counts.changed + counts.unchanged !== coverage.crosswalk.linked ||
    counts.added !== coverage["2025"].eligible - coverage.crosswalk.linked ||
    counts.removed !== coverage["2024"].eligible - coverage.crosswalk.linked) {
  throw new Error("ClaimTrace row comparison and independent inventory crosswalk disagree");
}
console.log(JSON.stringify(counts));
