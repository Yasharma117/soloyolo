// Ask the slow proxy (server/slow_proxy.py) on this machine for a fresh pairing code.
// No proxy (a real phone over USB, or a run without the server step): the code stays empty and the flow skips.
output.pairCode = ''
try {
  const r = http.post('http://127.0.0.1:8766/e2e/code', { body: '' })
  if (r.ok) output.pairCode = json(r.body).code
} catch (e) {
  console.log('no slow proxy here: ' + e)
}
