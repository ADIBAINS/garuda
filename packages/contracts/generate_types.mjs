/** Generate one TypeScript declaration per canonical JSON Schema. */
import { compileFromFile } from "json-schema-to-typescript";
import { mkdir, readdir, rm, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const schemaDir = path.join(here, "schema");
const outputDir = path.resolve(here, "../../apps/dashboard/src/types/generated");
await mkdir(outputDir, { recursive: true });
const schemas = (await readdir(schemaDir)).filter((name) => name.endsWith(".json")).sort();
const expected = new Set(["index.ts", ...schemas.map((name) => name.replace(/\.json$/, ".ts"))]);
for (const entry of await readdir(outputDir)) if (!expected.has(entry)) await rm(path.join(outputDir, entry), { recursive: true });
for (const schema of schemas) {
  const source = await compileFromFile(path.join(schemaDir, schema), { bannerComment: "/* Generated from canonical Pydantic contracts. Do not edit. */", style: { singleQuote: false }, unknownAny: false });
  await writeFile(path.join(outputDir, schema.replace(/\.json$/, ".ts")), source);
}
const barrel =
  schemas
    .map((name) => {
      const modelName = name.replace(/\.json$/, "");
      return `export type { ${modelName} } from "./${modelName}";`;
    })
    .join("\n") + "\n";
await writeFile(path.join(outputDir, "index.ts"), barrel);
