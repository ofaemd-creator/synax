import json
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXT_DIR = ROOT / "editors" / "vscode-synax-agent-office"


class TestSynaxAgentOfficeExtension(unittest.TestCase):
    def test_manifest_and_assets_exist(self):
        pkg = json.loads((EXT_DIR / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(pkg["name"], "synax-agent-office")
        self.assertEqual(pkg["publisher"], "synaxcode")
        self.assertEqual(pkg["main"], "./extension.js")
        cmds = {c["command"] for c in pkg["contributes"]["commands"]}
        self.assertIn("synaxOffice.openOffice", cmds)
        self.assertIn("synaxOffice.runTeamMission", cmds)
        self.assertIn("synaxOffice.stopAllAgents", cmds)
        self.assertTrue((EXT_DIR / "media" / "office-icon.svg").is_file())

    def test_agent_engine_real_workspace_tools_and_safety(self):
        with tempfile.TemporaryDirectory() as td:
            js_test = f"""
const assert = require('assert');
const path = require('path');
const eng = require({json.dumps(str(EXT_DIR / 'agent-engine.js'))});
const web = require({json.dumps(str(EXT_DIR / 'office-webview.js'))});

assert.strictEqual(eng.AGENTS.length, 5);

// Safety denylist
assert.strictEqual(eng.isDangerousCommand('rm -rf /'), true);
assert.strictEqual(eng.isDangerousCommand('git push origin main --force'), true);
assert.strictEqual(eng.isDangerousCommand('python3 -m unittest'), false);

// Real workspace write/list/read/search/edit/run
const ws = {json.dumps(td)};
const w = eng.writeWorkspaceFile(ws, 'src/hello.txt', 'line1\\nhello synax\\nline3\\n');
assert.strictEqual(w.ok, true);

const l = eng.listWorkspaceFiles(ws, '.', 3);
assert.strictEqual(l.ok, true);
assert.ok(l.files.includes('src/hello.txt'));

const r = eng.readWorkspaceFile(ws, 'src/hello.txt', 1, 10);
assert.strictEqual(r.ok, true);
assert.ok(r.content.includes('hello synax'));

const s = eng.searchWorkspaceText(ws, 'hello synax', '.txt');
assert.strictEqual(s.ok, true);
assert.strictEqual(s.count, 1);

const e = eng.editWorkspaceFile(ws, 'src/hello.txt', 'hello synax', 'hello agent office');
assert.strictEqual(e.ok, true);
const r2 = eng.readWorkspaceFile(ws, 'src/hello.txt', 1, 10);
assert.ok(r2.content.includes('hello agent office'));

// Path traversal blocked
assert.throws(() => eng.resolveInsideWorkspace(ws, '../../etc/passwd'));

// Real shell command execution
const cmd = eng.runWorkspaceCommand(ws, 'echo SYNAX_OFFICE_REAL_EXEC');
assert.strictEqual(cmd.ok, true);
assert.ok(cmd.output.includes('SYNAX_OFFICE_REAL_EXEC'));

// Tool parser
const calls = eng.parseToolCalls('Bakıyorum [[TOOL:read_file|{{"path":"src/hello.txt"}}]]');
assert.strictEqual(calls.length, 1);
assert.strictEqual(calls[0].tool, 'read_file');

// Webview HTML generation
const html = web.getOfficeWebviewHtml(eng.AGENTS, 'demo-ws');
assert.ok(html.includes('SYNAX Agent Office'));
assert.ok(html.includes('runTeamMission'));

console.log('AGENT_OFFICE_NODE_TESTS_OK');
"""
            res = subprocess.run(["node", "-e", js_test], capture_output=True, text=True, check=True)
            self.assertIn("AGENT_OFFICE_NODE_TESTS_OK", res.stdout)

    def test_vsix_build_and_archive_contents(self):
        subprocess.run(
            ["python3", str(ROOT / "scripts" / "build_agent_office_vsix.py")],
            check=True,
            capture_output=True,
            text=True,
        )
        vsix = ROOT / "dist" / "synax-agent-office-1.0.0.vsix"
        self.assertTrue(vsix.is_file())
        with zipfile.ZipFile(vsix) as zf:
            names = set(zf.namelist())
            self.assertIn("[Content_Types].xml", names)
            self.assertIn("extension.vsixmanifest", names)
            self.assertIn("extension/package.json", names)
            self.assertIn("extension/extension.js", names)
            self.assertIn("extension/agent-engine.js", names)
            self.assertIn("extension/office-webview.js", names)


if __name__ == "__main__":
    unittest.main()
