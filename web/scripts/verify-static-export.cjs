// Refuse to package an old out/ after a successful non-export Next build.
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const expected = fs.readFileSync(path.join(root, '.next/BUILD_ID'), 'utf8').trim();
const html = fs.readFileSync(path.join(root, 'out/index.html'), 'utf8');
const script = html.match(/<script\b[^>]*id="__NEXT_DATA__"[^>]*>([\s\S]*?)<\/script>/);
const actual = script && JSON.parse(script[1]).buildId;
if (!actual || actual !== expected) {
  throw new Error(`Stale static export: out=${actual}, build=${expected}. Run with DBGPT_WEB_STATIC_EXPORT=1 before packaging.`);
}
console.log(`Static export verified: ${actual}`);
