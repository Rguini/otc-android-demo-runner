// Review-sandbox helper (production API). Uses only the two App Review sandbox accounts, which match only each other.
// Usage: node api.mjs setup | track <jobId> | cancel <jobId> | state <jobId>
const API = 'https://api.onetapcrew.com';
const H = { 'content-type': 'application/json', 'x-otc-client-caps': 'mfa-email, step-up', 'x-device-id': 'ci-demo-device-0001' };
async function call(method, path, token, body) {
  const r = await fetch(API + path, { method, headers: { ...H, ...(token ? { authorization: 'Bearer ' + token } : {}) }, body: body === undefined ? undefined : JSON.stringify(body) });
  const text = await r.text(); let j; try { j = JSON.parse(text); } catch { j = { raw: text.slice(0, 200) }; }
  if (!r.ok) throw new Error(method + ' ' + path + ' -> ' + r.status + ' ' + JSON.stringify(j).slice(0, 300));
  return j;
}
const login = async (email, password) => (await call('POST', '/v1/auth/login', null, { email, password }));
const need = (k) => { const v = process.env[k]; if (!v) throw new Error('missing env ' + k); return v; };
const cmd = process.argv[2];
let _c, _p;
const getClient = async () => (_c ??= await login(need('OTC_CLIENT_EMAIL'), need('OTC_CLIENT_PW')));
const getPro = async () => (_p ??= await login(need('OTC_PRO_EMAIL'), need('OTC_PRO_PW')));
if (cmd === 'setup') {
  const client = await getClient(); const pro = await getPro();
  if (!client.token || !pro.token) throw new Error('login did not return a token (mfa?)');
  await call('POST', '/v1/pro/online', pro.token, { online: true, lat: 25.7617, lng: -80.1918 });
  const job = await call('POST', '/v1/jobs', client.token, { trade: 'Handyman', title: 'Repair a loose cabinet door (demo test job)', details: 'Small repair: tighten the hinges on one kitchen cabinet door. Demo test job for the App Review sandbox pro, not a real client.', urgency: 'today', address: '1111 Brickell Ave, Miami, FL 33131', area: 'Brickell', lat: 25.7617, lng: -80.1918, postAnyway: true });
  const id = job.id || job.job?.id;
  if (!id) throw new Error('no job id: ' + JSON.stringify(job).slice(0, 300));
  let ok = false, lastErr = '';
  for (let i = 0; i < 20 && !ok; i++) {
    try { await call('POST', '/v1/jobs/' + id + '/respond', pro.token); ok = true; } catch (e) { lastErr = e.message; await new Promise((r) => setTimeout(r, 4000)); }
  }
  if (!ok) { console.log('JOB_ID=' + id); throw new Error('pro could not respond: ' + lastErr); }
  await call('POST', '/v1/jobs/' + id + '/pick', client.token, { proId: pro.user.id, noBackgroundCheckAck: true });
  console.log('JOB_ID=' + id);
} else if (cmd === 'track') {
  const client = await getClient();
  const t = await call('GET', '/v1/jobs/' + process.argv[3] + '/track', client.token);
  console.log(JSON.stringify({ status: t.status, active: t.active, at: t.track?.at, lat: t.track?.lat, lng: t.track?.lng }));
} else if (cmd === 'state') {
  const client = await getClient();
  const t = await call('GET', '/v1/jobs/' + process.argv[3], client.token);
  console.log(JSON.stringify({ status: t.status ?? t.job?.status }));
} else if (cmd === 'unblock') {
  const client = await getClient(); const pro = await getPro();
  const out = await call('DELETE', '/v1/me/blocks/' + pro.user.id, client.token);
  console.log('blocks left: ' + JSON.stringify((out.blocks || []).map((b) => b.name)));
} else if (cmd === 'offline') {
  const pro = await getPro();
  await call('POST', '/v1/pro/online', pro.token, { online: false });
  console.log('pro offline');
} else if (cmd === 'cancel') {
  const client = await getClient();
  try { await call('POST', '/v1/jobs/' + process.argv[3] + '/cancel', client.token, { reason: 'Demo test job finished' }); console.log('cancelled'); } catch (e) { console.log('cancel: ' + e.message); }
}
