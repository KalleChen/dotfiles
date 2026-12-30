"""Run: python3 test_config_sync.py /path/to/private_modify_config.toml"""
import json, pathlib, subprocess, sys, tomllib
p=pathlib.Path(sys.argv[1])
def render(s,extra=()):
 r=subprocess.run(['chezmoi','execute-template','--with-stdin','--file',str(p),*extra],input=s,text=True,capture_output=True)
 if r.returncode: raise RuntimeError('Template rendering failed')
 return r.stdout
live=(pathlib.Path.home()/'.codex/config.toml').read_text()
assert render(live)==live, 'Live settings unexpectedly changed'
empty=render('')
fresh=tomllib.loads(empty)
assert fresh['model']=='gpt-6.3-astra' and fresh['model_reasoning_effort']=='high'
assert 'notion' not in fresh['mcp_servers'] and 'apple-reminders' not in fresh['mcp_servers']
assert fresh['plugins']['notion@openai-curated']['enabled']
assert fresh['plugins']['pstack@pstack-claude']['enabled']
assert not fresh['hooks']['state']['pstack@pstack-claude:hooks/codex-hooks.json:session_start:0:0']['enabled']
assert render(empty)==empty
fixture='''# local configuration
model = "old"
[projects."/local/project"]
trust_level = "untrusted"
[mcp_servers.apple-reminders]
command = "/old/node"
[plugins."mattpocock-skills@claude-plugins-official"]
enabled = true
[plugins."sites@openai-bundled"]
enabled = true
[mcp_servers.notion]
enabled = true
[mcp_servers.notion.http_headers]
Authorization = "FAKE_LOCAL_SECRET"
[mcp_servers.node_repl]
command = "/local/runtime"
[plugins."github@openai-curated"]
local_extra = "keep"
[hooks.state.custom]
trusted_hash = "LOCAL"
'''
merged=render(fixture)
d=tomllib.loads(merged)
assert d['projects']['/local/project']['trust_level']=='untrusted'
assert d['mcp_servers']['notion']['http_headers']['Authorization']=='FAKE_LOCAL_SECRET'
assert not d['mcp_servers']['notion']['enabled'] and 'apple-reminders' not in d['mcp_servers']
assert not {'sites@openai-bundled','mattpocock-skills@claude-plugins-official'} & d['plugins'].keys()
assert d['mcp_servers']['node_repl']['command']=='/local/runtime'
assert d['plugins']['github@openai-curated']['local_extra']=='keep'
assert d['hooks']['state']['custom']['trusted_hash']=='LOCAL'
assert d['model']=='gpt-6.3-astra' and render(merged)==merged
r=subprocess.run(['chezmoi','execute-template','--with-stdin','--file',str(p)],input='broken = [',text=True,capture_output=True)
assert r.returncode!=0, 'Malformed TOML accepted'
alt=tomllib.loads(render('',('--override-data','{"chezmoi":{"homeDir":"/Users/other","os":"darwin"}}')))
assert '/Users/other/.local/share/rex-codex/tab-names' in alt['sandbox_workspace_write']['writable_roots']
linux=tomllib.loads(render('',('--override-data','{"chezmoi":{"os":"linux"}}')))
assert 'apple-reminders' not in linux['mcp_servers'] and 'desktop' not in linux
claude=p.resolve().parents[1]/'dot_claude/modify_private_settings.json.tmpl'
script=subprocess.check_output(['chezmoi','execute-template','--file',str(claude)],text=True)
def settings(original):
 return subprocess.check_output([sys.executable,'-I','-c',script],input=original,text=True)
initial=settings('')
assert settings(initial)==initial
legacy=settings('{"enabledPlugins":{"pstack@cursor-plugins":true,"mattpocock-skills@claude-plugins-official":true},"env":{"OTHER":"keep"}}')
assert json.loads(legacy)['env']['OTHER']=='keep'
for config in map(json.loads,[initial,legacy]):
 assert config['enabledPlugins']=={'pstack@pstack-claude':True,'ponytail@ponytail':True}
 assert config['env']['PSTACK_SESSION_HOOK']=='off'
 assert config['skillOverrides']['pstack:poteto-mode']=='user-invocable-only'
print('PASS: unchanged live config, empty initialization, preservation, idempotency, invalid input, alternate home and OS')
