/**
 * Round 344: the same five questions asked of both embedded Cypher engines.
 *
 * The fork that replaced Kùzu kept the code, and the claim this probe checks is the one a
 * migration is usually allowed to assume: that the new engine fixed the old one's deviations.
 * It did not, and the numbers below are why `cypher-limits.ts` still refuses a multi-label
 * pattern and why three quirks stay pinned by the conformance suite.
 *
 * Both bindings are imported by path because neither is a dependency of this repository any
 * more: `lbug` is optional, and `kuzu` is not installed at all — it is read out of the pnpm
 * store, which is where a previous install left it.
 */
import { writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const STORE = '/workspace/nl2charts/node_modules/.pnpm';
const ENGINES = [
  { name: 'kuzu', path: `${STORE}/kuzu@0.11.3/node_modules/kuzu/index.js`, entry: 'index.js' },
  { name: 'ladybug', path: `${STORE}/lbug@0.14.3/node_modules/lbug/index.js`, entry: 'index.js' },
];

const QUESTIONS = [
  { id: 'multi-label', query: 'MATCH (c:City:Country) RETURN c.id AS id' },
  { id: 'multi-label-reversed', query: 'MATCH (c:Country:City) RETURN c.id AS id' },
  { id: 'substring-zero', query: 'RETURN substring("Beijing", 0, 3) AS s' },
  { id: 'node-identity', query: "MATCH (c:City {id: 'c1'}) RETURN id(c) AS i" },
  { id: 'relationship-value', query: 'MATCH (:City)-[r:Road]->(:City) RETURN r AS r' },
];

const DDL = [
  'CREATE NODE TABLE City (id STRING, PRIMARY KEY(id))',
  'CREATE NODE TABLE Country (id STRING, PRIMARY KEY(id))',
  'CREATE REL TABLE Road (FROM City TO City, km INT64)',
];
const DATA = [
  "CREATE (:City {id: 'c1'})",
  "CREATE (:City {id: 'c2'})",
  "CREATE (:City {id: 'c3'})",
  "CREATE (:Country {id: 'k1'})",
  "CREATE (:Country {id: 'k2'})",
  "MATCH (a:City {id: 'c1'}), (b:City {id: 'c2'}) CREATE (a)-[:Road {km: 1200}]->(b)",
];

async function run(engine) {
  const module = await import(pathToFileURL(engine.path).href);
  const database = new module.Database(':memory:');
  const connection = new module.Connection(database);
  for (const statement of [...DDL, ...DATA]) {
    const result = await connection.query(statement);
    for (const item of Array.isArray(result) ? result : [result]) item.close?.();
  }
  const readings = {};
  for (const { id, query } of QUESTIONS) {
    const result = await connection.query(query);
    const single = Array.isArray(result) ? result[result.length - 1] : result;
    const rows = await single.getAll();
    single.close();
    readings[id] = { query, rows };
  }
  await connection.close();
  await database.close();
  const version = module.VERSION ?? module.version ?? module.default?.VERSION ?? null;
  return { version: typeof version === 'string' ? version : null, readings };
}

const out = { fixture: { City: 3, Country: 2, Road: 1 }, engines: {} };
for (const engine of ENGINES) {
  try {
    out.engines[engine.name] = await run(engine);
    console.log(engine.name, 'ok');
  } catch (error) {
    out.engines[engine.name] = { error: String(error.message ?? error) };
    console.log(engine.name, 'ERR', String(error.message ?? error).slice(0, 120));
  }
}
const target = new URL('./r344_engine_parity.json', import.meta.url);
writeFileSync(target, `${JSON.stringify(out, null, 2)}\n`);
console.log('wrote', target.pathname);
