// Compile an intentionally broken copy in memory. Leave the working tree untouched.
import ts from "typescript";
import path from "node:path";
const config = ts.readConfigFile("tsconfig.json", ts.sys.readFile);
const { options, fileNames } = ts.parseJsonConfigFileContent(
  config.config,
  ts.sys,
  process.cwd(),
);
const host = ts.createCompilerHost(options);
const read = host.readFile;
const target = path.resolve("src/contracts.ts");
host.readFile = (file) => {
  const content = read(file);
  return path.resolve(file) === target
    ? content.replace(
        /type Confirm = \{ version: string; document_ids: number\[\]/,
        "type Confirm = { version: string; document_ids: string[]",
      )
    : content;
};
const program = ts.createProgram(fileNames, options, host);
const error = ts
  .getPreEmitDiagnostics(program)
  .find((d) => d.file?.fileName.endsWith("PlanDetail.tsx") && d.code === 2322);
if (!error)
  throw Error(
    "Expected a compile-time failure on the mutated Confirm contract",
  );
console.log(
  "PASS TC27.1 PlanDetail.tsx TS2322",
  ts.flattenDiagnosticMessageText(error.messageText, " "),
);
