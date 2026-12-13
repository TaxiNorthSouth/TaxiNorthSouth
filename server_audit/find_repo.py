import os, json, urllib.request
tk = open(os.path.expanduser('~/.gh_tok')).read().strip()
hd = {'Authorization': 'token ' + tk, 'User-Agent': 'Bot'}
dom = 'api' + chr(46) + 'github' + chr(46) + 'com'
repos = json.loads(urllib.request.urlopen(urllib.request.Request('https://' + dom + '/user/repos?per_page=50', headers=hd)).read())
for r in repos:
    print(r['full_name'], '-> branch:', r['default_branch'], 'pages:', r.get('has_pages'))
sdom = 'taxi' + chr(46) + 'magasin' + chr(46) + 'su'
html = urllib.request.urlopen('https://' + sdom + '/index.html').read().decode('utf-8', 'ignore')
import re
print("LIVE SITE SCRIPTS:", re.findall(r'map\.js[^"\']*', html))
