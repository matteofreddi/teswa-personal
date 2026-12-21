const { createRemoteJWKSet, jwtVerify } = require('jose');
const { timingSafeEqual } = require('node:crypto');

function localAccess(password) {
  if (!/^[A-Za-z0-9_.+/=-]{16,128}$/.test(password || '')) {
    throw new Error('Password locale mancante o non valida');
  }
  const expected = Buffer.from('Basic ' + Buffer.from('teswa:' + password).toString('base64'));
  return (req, res, next) => {
    const host = req.get('Host');
    const origin = req.get('Origin');
    if (!['127.0.0.1:3001', 'localhost:3001'].includes(host) ||
        ((origin || !['GET', 'HEAD'].includes(req.method)) && origin !== 'http://' + host) ||
        req.get('Sec-Fetch-Site') === 'cross-site') {
      return res.sendStatus(403);
    }
    const actual = Buffer.from(req.get('Authorization') || '');
    if (actual.length !== expected.length || !timingSafeEqual(actual, expected)) {
      res.set('WWW-Authenticate', 'Basic realm="TESWA Personal"');
      return res.sendStatus(401);
    }
    next();
  };
}

function personalAccess(env) {
  const local = env.PERSONAL_ACCESS === 'local';
  const authorize = local ? localAccess(env.PERSONAL_PASSWORD) : cloudflareAccess(env);
  return (req, res, next) => {
    res.set('Content-Security-Policy', "frame-ancestors 'none'; object-src 'none'; base-uri 'none'");
    res.set('Referrer-Policy', 'no-referrer');
    return authorize(req, res, next);
  };
}

function cloudflareAccess(env) {
  const { ACCESS_TEAM, ACCESS_AUD, PERSONAL_HOST, PERSONAL_EMAIL } = env;
  if (!/^[a-z0-9-]+$/.test(ACCESS_TEAM || '') || !ACCESS_AUD || !PERSONAL_HOST || !PERSONAL_EMAIL) {
    throw new Error('Configurazione Cloudflare Access incompleta');
  }
  const issuer = `https://${ACCESS_TEAM}.cloudflareaccess.com`;
  const keys = createRemoteJWKSet(new URL('/cdn-cgi/access/certs', issuer));
  // During a DNS cutover both names must belong to the same Access application.
  const hosts = new Set([PERSONAL_HOST]);
  if (env.PERSONAL_HOST_ALIAS) hosts.add(env.PERSONAL_HOST_ALIAS);

  return async (req, res, next) => {
    const token = req.get('Cf-Access-Jwt-Assertion');
    if (!token || !hosts.has(req.hostname) ||
        (req.method === 'POST' && req.get('Origin') !== `https://${req.hostname}`)) {
      return res.sendStatus(403);
    }
    try {
      const { payload } = await jwtVerify(token, keys, {
        issuer, audience: ACCESS_AUD, algorithms: ['RS256'], requiredClaims: ['exp', 'email']
      });
      if (payload.email.toLowerCase() !== PERSONAL_EMAIL) return res.sendStatus(403);
    } catch {
      return res.sendStatus(403);
    }
    next();
  };
}

module.exports = personalAccess;
