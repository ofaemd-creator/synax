const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

test('sites/synax_os_bar.js has valid JS and implements universal Sovereign Vault Gate', () => {
  const js = fs.readFileSync(path.join(__dirname, '..', 'sites/synax_os_bar.js'), 'utf8');
  assert.doesNotThrow(() => new vm.Script(js, { filename: 'sites/synax_os_bar.js' }));

  assert.ok(js.includes('synax-vault-host'), 'missing Shadow-DOM vault host');
  assert.ok(js.includes('verify_sovereign'), 'missing verify_sovereign endpoint call');
  assert.ok(js.includes('verify_vault_session'), 'missing verify_vault_session endpoint call');
  assert.ok(js.includes('svt='), 'missing cross-domain token handoff (#svt=)');
  assert.ok(js.includes('.synaxcode.com'), 'missing cross-subdomain cookie domain');
  assert.ok(js.includes('bolts-retracted'), 'missing mechanical bolt retraction animation');
  assert.ok(js.includes('doors-open'), 'missing vault door opening animation');
  assert.ok(js.includes('window.SYNAX_VAULT'), 'missing global SYNAX_VAULT API');
});

test('sites/api.php exposes verify_vault_session with extensible tier metadata', () => {
  const php = fs.readFileSync(path.join(__dirname, '..', 'sites/api.php'), 'utf8');
  assert.ok(php.includes("if ($action === 'verify_vault_session')"), 'missing verify_vault_session handler');
  assert.ok(php.includes("'vault_mode' => 'personal_founder'"), 'missing personal_founder vault_mode');
  assert.ok(php.includes("'available_tiers'"), 'missing extensible available_tiers field');
});
