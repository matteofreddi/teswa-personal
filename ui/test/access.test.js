const test = require('node:test');
const assert = require('node:assert/strict');
const { generateKeyPair, exportJWK, SignJWT } = require('jose');
const personalAccess = require('../access');

test('Personal accepts only the configured Access identity, application and origin', async t => {
  const env = {
    ACCESS_TEAM: 'demo',
    ACCESS_AUD: 'application',
    PERSONAL_HOST: 'auto.example.org',
    PERSONAL_EMAIL: 'owner@example.org'
  };
  const issuer = 'https://demo.cloudflareaccess.com';
  const { privateKey, publicKey } = await generateKeyPair('RS256');
  const key = await exportJWK(publicKey);
  t.mock.method(globalThis, 'fetch', async url => {
    assert.equal(String(url), issuer + '/cdn-cgi/access/certs');
    return Response.json({ keys: [{ ...key, kid: 'test' }] });
  });
  let guard = personalAccess(env);
  function sign(email, audience = env.ACCESS_AUD) {
    return new SignJWT({ email }).setProtectedHeader({ alg: 'RS256', kid: 'test' })
      .setIssuer(issuer).setAudience(audience).setExpirationTime('5m').sign(privateKey);
  }
  async function check(token, origin = 'https://auto.example.org', hostname = env.PERSONAL_HOST) {
    const headers = { 'Cf-Access-Jwt-Assertion': token, Origin: origin };
    const req = { hostname, method: 'POST', get: name => headers[name] };
    let status;
    await guard(req, { set() {}, sendStatus(code) { status = code; } }, () => { status = 200; });
    return status;
  }
  const valid = await sign(env.PERSONAL_EMAIL);
  assert.equal(await check(valid), 200);
  assert.equal(await check(undefined), 403);
  assert.equal(await check('invalid'), 403);
  assert.equal(await check(await sign('other@example.org')), 403);
  assert.equal(await check(await sign(env.PERSONAL_EMAIL, 'other')), 403);
  assert.equal(await check(valid, 'https://other.example.org'), 403);
  const alias = 'second.example.org';
  assert.equal(await check(valid, 'https://' + alias, alias), 403);
  guard = personalAccess({...env, PERSONAL_HOST_ALIAS: alias});
  assert.equal(await check(valid), 200);
  assert.equal(await check(valid, 'https://' + alias, alias), 200);
  assert.equal(await check(valid, 'https://auto.example.org', alias), 403);
  assert.equal(await check(valid, 'https://' + alias), 403);
  assert.equal(await check(undefined, 'https://' + alias, alias), 403);
});
