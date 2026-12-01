"""Rebuilds the lists the website reads from the one-file-per-item folders, and refreshes the
Area / Organiser / Planner / Controller dropdown choices in .pages.yml. Run by the GitHub Action
in .github/workflows/build-areas.yml whenever something in data/areas, data/members, data/clubs or data/events changes."""
import glob, json, os, re

def load(folder):
    items = []
    for f in sorted(glob.glob('data/%s/*.json' % folder)):
        a = json.load(open(f, encoding='utf-8'))
        a['id'] = os.path.basename(f)[:-5]
        items.append(a)
    return items

lists = {}
for folder in ('areas', 'members', 'events', 'news', 'levels', 'series', 'permanent', 'clubs', 'towns', 'terrain', 'roles', 'eventtypes', 'redirects', 'maprun-courses', 'maprun-types'):
    lists[folder] = load(folder)
    if folder in ('levels', 'terrain', 'eventtypes', 'redirects'): continue  # only used for the form dropdown, or compiled below
    with open('data/%s.json' % folder, 'w', encoding='utf-8') as out:
        json.dump({folder: lists[folder]}, out, indent=2, ensure_ascii=False)
        out.write('\n')

# old web addresses -> new page, so old links still arrive in the right place (data/redirects.json)
def norm_old(u):
    u = str(u or '').strip()
    u = re.sub(r'^[a-z]+://[^/]+', '', u, flags=re.I)
    u = re.split(r'[?#]', u)[0]
    return u.strip('/').lower()
redirects = {}
for kind, folder in (('events', 'events'), ('news', 'news'), ('areas', 'areas'), ('permanent', 'permanent'), ('maprun', 'maprun-courses')):
    for it in lists[folder]:
        olds = it.get('oldUrls') or []
        if isinstance(olds, str): olds = [olds]
        for o in olds:
            k = norm_old(o)
            if k: redirects[k] = '%s/%s' % (kind, it['id'])
for it in lists['redirects']:
    olds = it.get('from') or []
    if isinstance(olds, str): olds = [olds]
    to = norm_old(it.get('to'))
    for o in olds:
        k = norm_old(o)
        if k and to: redirects[k] = to
with open('data/redirects.json', 'w', encoding='utf-8') as out:
    json.dump({'redirects': redirects}, out, indent=2, ensure_ascii=False, sort_keys=True)
    out.write('\n')

# dropdown choices in the CMS form: between "# BEGIN x" and "# END x" markers
yml = open('.pages.yml', encoding='utf-8').read()
for name in ('areas', 'members', 'levels', 'series', 'clubs', 'towns', 'terrain', 'roles', 'eventtypes', 'maprun-types'):
    def key(i):
        try: o = float(i.get('order'))
        except (TypeError, ValueError): o = 1e9
        return (o, str(i.get('name', '')).lower())
    names = []
    for i in sorted(lists[name], key=key):
        n = str(i.get('name', '')).strip()
        if n and n not in names: names.append(n)
    def fill(m, names=names, name=name):
        ind = m.group(1)
        body = ''.join('%s- %s\n' % (ind, json.dumps(n, ensure_ascii=False)) for n in names)
        return '%s# BEGIN %s\n%s%s# END %s\n' % (ind, name, body, ind, name)
    yml = re.sub(r'( *)# BEGIN %s\n.*?\1# END %s\n' % (name, name), fill, yml, flags=re.S)
# events dropdown: stores the event id, shows "date title", newest first
evs = sorted(lists['events'], key=lambda e: str(e.get('date', '')), reverse=True)
def fill_events(m):
    ind = m.group(1)
    body = ''.join('%s- %s\n' % (ind, json.dumps({'value': e['id'], 'label': ('%s %s' % (e.get('date', ''), e.get('title', e['id']))).strip()}, ensure_ascii=False)) for e in evs)
    return '%s# BEGIN events\n%s%s# END events\n' % (ind, body, ind)
yml = re.sub(r'( *)# BEGIN events\n.*?\1# END events\n', fill_events, yml, flags=re.S)
open('.pages.yml', 'w', encoding='utf-8').write(yml)
