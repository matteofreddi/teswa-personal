// Only start the tunnel if the UI rejects anonymous traffic and WAHA accepts the key.
async function check() {
  const anonymous = await fetch('http://127.0.0.1:3001/', { redirect: 'manual' });
  const local = process.env.PERSONAL_ACCESS === 'local';
  if (anonymous.status !== (local ? 401 : 403)) throw new Error('Access');
  if (local) {
    const headers = { Authorization: 'Basic ' + Buffer.from('teswa:' + process.env.PERSONAL_PASSWORD).toString('base64') };
    const home = await fetch('http://127.0.0.1:3001/', { headers, redirect: 'error' });
    if (!home.ok || !(await home.text()).includes('id="qr-modal"')) throw new Error('UI');
  }
  const response = await fetch('http://waha:3000/api/sessions', {
    headers: { 'X-Api-Key': process.env.WAHA_API_KEY },
    redirect: 'error'
  });
  if (!response.ok || !Array.isArray(await response.json())) throw new Error('WAHA');
}

check().catch(() => process.exit(1));
