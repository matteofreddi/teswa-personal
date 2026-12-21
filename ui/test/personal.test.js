const test = require('node:test');
const assert = require('node:assert/strict');
const http = require('node:http');
const { once } = require('node:events');
const access = require('../access');

test('Personal fails closed when credentials are missing', () => {
  assert.throws(() => access({ PERSONAL_ACCESS: 'local' }), /Password/);
  assert.throws(() => access({}), /Cloudflare/);
});

test('Personal on loopback authenticates UI, pairing and messaging', async t => {
  Object.assign(process.env, {
    TESWA_MODE: 'personal', PERSONAL_ACCESS: 'local', PERSONAL_PASSWORD: require('node:crypto').randomBytes(24).toString('hex'),
    WAHA_API: 'http://waha:3000', WAHA_API_KEY: 'test-key', SESSION_NAME: 'default',
    TTS_API_KEY: '', GEOAPIFY_API_KEY: '', NODE_ENV: 'production'
  });
  const calls = [];
  let created = false;
  t.mock.method(globalThis, 'fetch', async (url, opts) => {
    assert.equal(new URL(url).origin, 'http://waha:3000');
    const headers = new Headers(opts.headers);
    assert.equal(headers.get('X-Api-Key'), 'test-key');
    assert.equal(headers.has('Authorization'), false);
    const path = new URL(url).pathname;
    const body = opts.body && JSON.parse(opts.body);
    calls.push({path, body});
    if (path === '/api/sessions/default' && !created) return new Response('', {status: 404});
    if (path === '/api/sessions') {
      assert.deepEqual(body, {name: 'default', start: true});
      created = true;
    }
    if (path === '/api/default/auth/qr') return Response.json({qr: 'fake-qr'});
    if (path === '/api/default/chats') return Response.json([{id:'demo'}]);
    if (path === '/api/contacts/all') return Response.json([{id:'demo', name:'Demo'}]);
    if (path === '/api/default/chats/demo/messages') {
      return Response.json([{id:'abc', type:'location', location:{latitude:41.89, longitude:12.49}}]);
    }
    return Response.json({status: paired ? 'WORKING' : 'SCAN_QR_CODE'});
  });
  let paired = false;
  const server = require('../server').listen(0, '127.0.0.1');
  t.after(() => server.close());
  await once(server, 'listening');
  const Host = '127.0.0.1:3001';
  const Authorization = 'Basic ' + Buffer.from('teswa:' + process.env.PERSONAL_PASSWORD).toString('base64');
  function request(path, data, overrides = {}) {
    return new Promise((resolve, reject) => {
      const headers = { Host, Authorization, ...(data && {Origin: 'http://' + Host,
        'Content-Type': 'application/json'}), ...overrides };
      const req = http.request({host:'127.0.0.1', port:server.address().port, path,
        headers, method: data ? 'POST' : 'GET'}, async res => {
        let body = '';
        res.setEncoding('utf8');
        for await (const chunk of res) body += chunk;
        resolve({status: res.statusCode, body});
      });
      req.on('error', reject);
      req.end(data && JSON.stringify(data));
    });
  }
  for (const path of ['/', '/api/session-status', '/devices.html']) {
    assert.equal((await request(path, null, {Authorization:''})).status, 401);
  }
  assert.equal((await request('/', null, {Host:'other.example'})).status, 403);
  assert.equal((await request('/auth/qr', {}, {Origin:'https://other.example'})).status, 403);
  const home = await request('/');
  assert.equal(home.status, 200);
  assert.match(home.body, /id="qr-modal"/);
  assert.doesNotMatch(home.body, /window\.open\(\s*["']https?:\/\/|test-key/);
  assert.ok(!home.body.includes(process.env.PERSONAL_PASSWORD));
  assert.equal((await request('/api/map-image')).status, 204);
  assert.equal((await request('/improve-text', {})).status, 503);
  assert.equal(calls.length, 0);
  assert.equal(JSON.parse((await request('/api/session-status')).body).status, 'SCAN_QR_CODE');
  assert.equal(JSON.parse((await request('/auth/qr', {})).body).qr, 'fake-qr');
  paired = true;
  assert.equal(JSON.parse((await request('/chats')).body).chats[0].id, 'demo');
  assert.equal(JSON.parse((await request('/contacts/all')).body).length, 1);
  const location = JSON.parse((await request('/chat/demo')).body).messages[0];
  assert.deepEqual(location.coordinates, {lat:41.89, lng:12.49});
  assert.equal((await request('/chat/demo/react', {messageId:'abc', reaction:'👍'})).status, 200);
  assert.equal(calls.at(-1).path, '/api/reaction');
  assert.equal(calls.at(-1).body.reaction, '👍');
  for (const [route, end, data] of [['send','sendText',{text:'ciao'}],
    ['send-voice','sendVoice',{data:'YQ=='}], ['send-image','sendImage',{data:'YQ=='}]]) {
    assert.equal((await request('/chat/demo/' + route, data)).status, 200);
    assert.equal(calls.at(-1).path, '/api/' + end);
    assert.equal(calls.at(-1).body.chatId, 'demo');
  }
});
