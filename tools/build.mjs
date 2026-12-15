// Run `npm ci && npm run build` here after changing a version in package.json.
import { build } from "esbuild";
import { readdirSync, readFileSync, writeFileSync } from "node:fs";

const extension = "../_extensions/stlite-popup/";

const result = await build({
  entryPoints: ["entry.js"],
  outfile: extension + "codemirror.js",
  bundle: true,
  minify: true,
  format: "iife",
  target: "es2020",
  charset: "utf8",
  metafile: true,
  banner: { js: "/* CodeMirror, built by tools/build.mjs. Licences: codemirror.LICENSE.txt */" }
});

// Every package that ended up in the file, with its licence
const packages = new Set();
for (const input of Object.keys(result.metafile.inputs)) {
  const match = input.match(/^node_modules\/((?:@[^/]+\/)?[^/]+)\//);
  if (match) packages.add(match[1]);
}

const notices = [...packages].sort().map((name) => {
  const folder = "node_modules/" + name + "/";
  const { version } = JSON.parse(readFileSync(folder + "package.json", "utf8"));
  const file = readdirSync(folder).find((entry) => /^licen[cs]e/i.test(entry));
  if (!file) throw new Error("No licence file in " + name);
  const text = readFileSync(folder + file, "utf8").replace(/\r\n/g, "\n").trim();
  return name + " " + version + "\n\n" + text + "\n";
});

writeFileSync(
  extension + "codemirror.LICENSE.txt",
  "codemirror.js bundles the packages below.\n\n" + notices.join("\n---\n\n")
);
