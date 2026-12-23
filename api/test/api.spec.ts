import 'reflect-metadata';
import { INestApplication } from '@nestjs/common';
import { Test } from '@nestjs/testing';
import { createServer, Server } from 'node:http';
import { AddressInfo } from 'node:net';
import { resolve } from 'node:path';
import request from 'supertest';

// Stub of the Python answer service, following CONTRACT.md.
let stub: Server;
let answers = 0;
let version = 'v1';
let reply: Record<string, unknown> = {};
const good = {
  status: 'answered', answer: 'Alta California Regional Center [1]', index_version: 'v1', pii_redacted: false, trace_id: 't',
  citations: [{ marker: 1, title: 'Listings', url: 'https://example.org', page: null, quote: 'Sacramento' }],
};

async function start(redis: unknown): Promise<INestApplication> {
  process.env.AGENT_URL = `http://127.0.0.1:${(stub.address() as AddressInfo).port}`;
  process.env.CASELOAD_PATH = resolve(__dirname, '../fixtures/caseload.test.json');
  const { AppModule } = await import('../src/app.module');
  const { configure } = await import('../src/configure');
  const { REDIS } = await import('../src/questions/answer-cache');
  const builder = Test.createTestingModule({ imports: [AppModule] });
  if (redis !== undefined) builder.overrideProvider(REDIS).useValue(redis);
  const app = configure((await builder.compile()).createNestApplication());
  await app.init();
  return app;
}

function memory() {
  const values = new Map<string, string>();
  return { values, get: async (k: string) => values.get(k) ?? null, set: async (k: string, v: string) => void values.set(k, v), disconnect() {} };
}

beforeAll((done) => {
  stub = createServer((req, res) => {
    if (req.url === '/answer') answers += 1;
    res.setHeader('content-type', 'application/json');
    res.end(JSON.stringify(req.url === '/health' ? { status: 'ok', index_version: version } : reply));
  }).listen(0, '127.0.0.1', done);
});
afterAll((done) => void stub.close(done));
beforeEach(() => { answers = 0; version = 'v1'; reply = good; });

const ask = (app: INestApplication, question: unknown) => request(app.getHttpServer()).post('/api/questions').send({ question });

describe('questions', () => {
  it('serves a repeated question from the cache until the documents change', async () => {
    const app = await start(memory());
    expect((await ask(app, 'Who serves Sacramento?').expect(200)).body.cached).toBe(false);
    expect((await ask(app, '  who serves   SACRAMENTO ').expect(200)).body.cached).toBe(true);
    version = 'v2';
    expect((await ask(app, 'Who serves Sacramento?').expect(200)).body.cached).toBe(false);
    expect(answers).toBe(2);
    await app.close();
  });

  it('never caches a question that held personal information', async () => {
    const redis = memory();
    const app = await start(redis);
    reply = { ...good, pii_redacted: true };
    await ask(app, 'My number is 916-555-0100, who serves me?').expect(200);
    expect(redis.values.size).toBe(0);
    await app.close();
  });

  it('answers when Redis is down', async () => {
    const fail = async () => { throw new Error('down'); };
    const app = await start({ get: fail, set: fail, disconnect() {} });
    await ask(app, 'Who serves Sacramento?').expect(200);
    await app.close();
  });

  it('rejects bad input and malformed upstream replies', async () => {
    const app = await start(null);
    await ask(app, 'x').expect(400);
    await ask(app, 'y'.repeat(501)).expect(400);
    await request(app.getHttpServer()).post('/api/questions').send({ question: 'valid one', extra: 1 }).expect(400);
    reply = { status: 'invented' };
    await ask(app, 'Who serves Sacramento?').expect(502);
    await app.close();
  });

  it('limits the request rate', async () => {
    const app = await start(null);
    const codes = [];
    for (let i = 0; i < 31; i++) codes.push((await ask(app, 'Who serves Sacramento?')).status);
    expect(codes.at(-1)).toBe(429);
    await app.close();
  });
});

describe('caseload', () => {
  it('filters by month and center, and keeps suppressed counts as a range', async () => {
    const app = await start(null);
    const latest = (await request(app.getHttpServer()).get('/api/caseload').expect(200)).body;
    expect(new Set(latest.map((row: any) => row.month))).toEqual(new Set(['2026-11']));
    expect(latest.find((row: any) => row.suppressed)).toMatchObject({ low: 1, high: 10 });
    await request(app.getHttpServer()).get('/api/caseload?month=2026-13').expect(400);
    await app.close();
  });
});

(process.env.REDIS_URL ? describe : describe.skip)('with a real Redis', () => {
  it('stores the answer with an expiry and serves it back', async () => {
    version = `it-${Date.now()}`;
    const app = await start(undefined);
    expect((await ask(app, 'Who serves Sacramento?').expect(200)).body.cached).toBe(false);
    expect((await ask(app, 'Who serves Sacramento?').expect(200)).body.cached).toBe(true);
    const { REDIS } = await import('../src/questions/answer-cache');
    const redis = app.get(REDIS);
    const [key] = await redis.keys(`answer:${version}:*`);
    expect(await redis.ttl(key)).toBeGreaterThan(0);
    await redis.del(key);
    await app.close();
  });
});
