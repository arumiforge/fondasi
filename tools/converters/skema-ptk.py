"""Convert data/skema-ptk/skema-ptk.txt (staff data schema, written by Arumi Studios on the Dapodik PTK form) into
skema-ptk.json, checking its Dapodik mapping against the data sets it is based on.

  python3 -I tools/converters/skema-ptk.py data/skema-ptk/skema-ptk.txt data/skema-ptk/skema-ptk.json

The text file is the source of truth; edit it, run this, bump the manifest version, run tools/data-check --write.
Same text format as skema-siswa.txt (tools/converters/skema-siswa.py), plus: sens=R|P|S, form=..., export=...,
ws=..., gtk=..., pending, and the sections NOT MAPPED and ERRATA. The converter reads (never executes) these sets:
  data/ekspor-dapodik/ekspor-dapodik.json   PTK form fields and tables, Daftar Guru/Tendik and Rekap Pembelajaran
  data/referensi-dapodik/referensi-dapodik.json   option lists, GTK detail categories, web service fields (getGtk)
  data/skema-siswa/skema-siswa.json, data/tahun-ajaran/rules.json   lists this schema shares (same_as)
It refuses to write when a mapping names something those sets do not have, when an item of the PTK form, of the
exports, of getGtk or of the GTK categories is neither mapped nor listed under NOT MAPPED, when an option list is
used differently from its header, when a condition names an unknown field or option, or when counts disagree.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SENS = {'R': 0, 'P': 1, 'S': 2}
errors = []


def load(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as fh:
        return json.load(fh)


def version(set_name):
    return load(f'data/{set_name}/manifest.json')['version']


def attrs_of(text):  # as tools/converters/skema-siswa.py
    out = {}
    for a in [x.strip() for x in text.split(';') if x.strip()]:
        if a.startswith(('hide_if', 'required_if')):
            k = a.split('(', 1)[0]
            out[k] = a[len(k) + 1:-1]
        elif '=' in a:
            k, v = a.split('=', 1)
            out[k] = v.strip('"')
        else:
            out[a] = True
    return out


def parse(lines):
    groups, options, notes, not_mapped, errata = [], {}, [], [], []
    group = field = sec = cur = summary = None
    for ln in lines:
        m = re.match(r'^SUMMARY: (\d+) groups, (\d+) fields \((\d+) of them detail tables, (\d+) auto-filled\), '
                     r'(\d+) option lists \((\d+) pending\)\.$', ln)
        if m:
            summary = [int(x) for x in m.groups()]
            continue
        m = re.match(r'^=== GROUP: (\w+) - (.+?) \((\d+) fields\) ===$', ln)
        if m:
            group = {'key': m[1], 'label': m[2], 'fields': [], '_count': int(m[3])}
            groups.append(group)
            sec = 'g'
            continue
        m = re.match(r'^=== (NOT MAPPED|ERRATA|NOTES|OPTION LISTS) ===$', ln)
        if m:
            sec = m[1]
            continue
        if sec == 'g':
            m = re.match(r'^(\d\d)\. (\w+) \| (.+?) \| (\w+) \|\s*(.*)$', ln)
            if m:
                field = {'no': int(m[1]), 'key': m[2], 'label': m[3], 'type': m[4], **attrs_of(m[5])}
                group['fields'].append(field)
                continue
            m = re.match(r'^\s+hint: (.+)$', ln)
            if m and field:
                field['hint'] = m[1]
                continue
            m = re.match(r'^\s+sub-column: (\w+) \| (.+?) \| (\w+) \|\s*(.*)$', ln)
            if m and field:
                field.setdefault('columns', []).append({'key': m[1], 'label': m[2], 'type': m[3], **attrs_of(m[4])})
                continue
            if ln.strip():
                errors.append(f'unparsed line: {ln}')
        elif sec == 'NOT MAPPED' and ln.startswith('- '):
            m = re.match(r'^- (form|export|ws): (.+?) \| (.+)$', ln)
            if not m:
                errors.append(f'bad NOT MAPPED line: {ln}')
                continue
            not_mapped.append({'kind': m[1], 'item': m[2], 'reason': m[3]})
        elif sec == 'ERRATA' and ln.startswith('- '):
            m = re.match(r'^- (resolved|unresolved) \| (.+?) \| (.+)$', ln)
            if not m:
                errors.append(f'bad ERRATA line: {ln}')
                continue
            errata.append({'status': m[1], 'where': m[2], 'note': m[3]})
        elif sec == 'NOTES' and ln.startswith('- '):
            notes.append(ln[2:])
        elif sec == 'NOTES' and ln.startswith('  ') and notes:
            notes[-1] += ' ' + ln.strip()
        elif sec == 'OPTION LISTS':
            m = re.match(r'^\[(\w+)\] \((?:(\d+) options|(by reference)|(pending)); used by: (.+?)\)(?: - (.+))?$', ln)
            if m:
                cur = m[1]
                kind = 'authored' if m[2] else 'referensi-dapodik' if m[3] else 'pending'
                options[cur] = {'used_by': [x.strip() for x in m[5].split(',')], 'editable': False, 'source': kind,
                                'values': [], '_count': int(m[2]) if m[2] else 0, **attrs_of(m[6] or '')}
                continue
            m = re.match(r'^\s+\d+\. (.+)$', ln)
            if m and cur:
                options[cur]['values'].append(m[1])
                continue
            m = re.match(r'^\s+note: (.+)$', ln)
            if m and cur:
                options[cur].setdefault('notes', []).append(m[1])
                continue
            if ln.strip():
                errors.append(f'unparsed option line: {ln}')
    return summary, groups, options, notes, not_mapped, errata


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, dst = sys.argv[1:]
    with open(src, encoding='utf-8') as fh:
        summary, groups, options, notes, not_mapped, errata = parse(fh.read().splitlines())

    ekspor, ref = load('data/ekspor-dapodik/ekspor-dapodik.json'), load('data/referensi-dapodik/referensi-dapodik.json')
    siswa, ta = load('data/skema-siswa/skema-siswa.json'), load('data/tahun-ajaran/rules.json')

    # --- what Dapodik has (the universe every item must be mapped from or listed under NOT MAPPED) ---
    form_fields, form_tables, universe = {}, {}, set()
    for s in ekspor['ptk_form']['sections']:
        for f in s['fields']:
            k = f"{s['title']} > {str(f['no']) + '. ' if 'no' in f else ''}{f['label']}"
            form_fields[k] = {'section': s['title'], **({'no': f['no']} if 'no' in f else {}), 'label': f['label']}
            universe.add(f'form: {k}')
        if s.get('table'):
            form_tables[s['title']] = {c['col']: c['label'] for c in s['table'] if c['col'] != 'A'}
            for col, lab in form_tables[s['title']].items():
                universe.add(f"form: {s['title']} > {col}: {lab}")
    ex = ekspor['exports']
    if ex['guru']['columns'] != ex['tendik']['columns']:
        errors.append('Daftar Guru and Daftar Tenaga Kependidikan columns differ: export="guru/..." no longer covers both')
    export_cols = {k: {c['col']: c['label'] for c in ex[k]['columns'] if c['col'] != 'A'} for k in ('guru', 'pembelajaran')}
    for k, cols in export_cols.items():
        universe.update(f'export: {k}/{c}: {lab}' for c, lab in cols.items())
    gtk_ep = next(e for e in ref['webservice']['endpoints'] if e['endpoint'] == 'getGtk')
    ws_fields = set(gtk_ep['fields'])
    universe.update(f'ws: getGtk.{f}' for f in ws_fields if not (f.endswith('_str') and f[:-4] in ws_fields))
    gtk = {g['resource']: g for g in ref['gtk_details']}
    covered, tables_used, gtk_used = set(), set(), set()

    def resolve(item, owner, table=None, table_section=None):
        d = {}
        if 'form' in item:
            v = item.pop('form')
            if table is None and item['type'] == 'table':
                if v not in form_tables:
                    errors.append(f'{owner}: no PTK form table {v!r}')
                d['form'] = {'section': v}
                tables_used.add(v)
            elif table is not None:
                m = re.match(r'^([A-Z]+): (.+)$', v)
                if not table_section or not m or form_tables.get(table_section, {}).get(m[1]) != m[2]:
                    errors.append(f'{owner}: no column {v!r} in form table {table_section!r}')
                else:
                    d['form'] = {'section': table_section, 'col': m[1], 'label': m[2]}
                    covered.add(f'form: {table_section} > {v}')
            else:
                if v not in form_fields:
                    errors.append(f'{owner}: no PTK form field {v!r}')
                else:
                    d['form'] = form_fields[v]
                    covered.add(f'form: {v}')
        if 'export' in item:
            v = item.pop('export')
            m = re.match(r'^(guru|pembelajaran)/([A-Z]+): (.+)$', v)
            if not m or export_cols[m[1]].get(m[2]) != m[3]:
                errors.append(f'{owner}: no export column {v!r}')
            else:
                d['export'] = {'exports': ['guru', 'tendik'] if m[1] == 'guru' else ['pembelajaran'],
                               'col': m[2], 'label': m[3]}
                covered.add(f'export: {v}')
        if 'ws' in item:
            v = item.pop('ws')
            if v not in ws_fields:
                errors.append(f'{owner}: no getGtk field {v!r}')
            d['webservice'] = {'endpoint': 'getGtk', 'field': v,
                               **({'label_field': v + '_str'} if v + '_str' in ws_fields else {})}
            covered.add(f'ws: getGtk.{v}')
        if 'gtk' in item:
            v = item.pop('gtk')
            if v not in gtk:
                errors.append(f'{owner}: no GTK detail category {v!r}')
            else:
                d['gtk'] = {'resource': v, 'label': gtk[v]['label'], 'label_printed': gtk[v]['label_printed']}
                gtk_used.add(v)
        if d:
            item['dapodik'] = d

    # --- fields ---
    keys, usage, n_fields, n_tables, n_auto = {}, {}, 0, 0, 0
    for g in groups:
        if len(g['fields']) != g.pop('_count'):
            errors.append(f"group {g['key']}: header count differs from {len(g['fields'])} fields")
        top = 0
        for f in g['fields']:
            n_fields += 1
            if f['no'] != n_fields:
                errors.append(f"field {f['key']}: number {f['no']}, expected {n_fields}")
            if f['key'] in keys:
                errors.append(f"duplicate field key {f['key']}")
            keys[f['key']] = f
            if f.get('sens') not in SENS:
                errors.append(f"field {f['key']}: sens must be R, P or S")
            n_auto += bool(f.get('auto'))
            if f['type'] == 'table':
                n_tables += 1
                if not f.get('columns') and not f.get('pending'):
                    errors.append(f"table {f['key']}: no sub-columns and not pending")
            elif 'columns' in f:
                errors.append(f"field {f['key']}: sub-columns on a {f['type']}")
            section = f.get('form') if f['type'] == 'table' else None
            resolve(f, f['key'])
            for c in f.get('columns', []):
                c.setdefault('sens', f['sens'])
                if c['sens'] not in SENS:
                    errors.append(f"{f['key']}.{c['key']}: sens must be R, P or S")
                resolve(c, f"{f['key']}.{c['key']}", table=f, table_section=section)
                if 'options' in c:
                    usage.setdefault(c['options'], []).append(f"{f['key']}.{c['key']}")
                top = max(top, SENS[c['sens']])
            if 'options' in f:
                usage.setdefault(f['options'], []).append(f['key'])
            top = max(top, SENS.get(f.get('sens'), 0))
        g['sensitivity'] = 'RPS'[top]
        g['fields'] = g.pop('fields')  # keep 'fields' last for readability

    # --- conditions: target exists; quoted value is an option of the target when its list has values ---
    for g in groups:
        for f in g['fields']:
            scopes = [(f, keys)] + [(c, {x['key']: x for x in f['columns']}) for c in f.get('columns', [])]
            for item, scope in scopes:
                for a in ('hide_if', 'required_if'):
                    if a not in item:
                        continue
                    m = re.fullmatch(r'(\w+) (=|!=) "(.*)"', item[a])
                    target = scope.get(m[1]) if m else None
                    if target is None:
                        errors.append(f"{f['key']}.{item['key']}: bad condition {item[a]!r}")
                        continue
                    vals = options.get(target.get('options'), {}).get('values')
                    if vals and m[3] not in vals:
                        errors.append(f"{item['key']}: {m[3]!r} is not an option of {m[1]}")

    # --- option lists ---
    for k, o in options.items():
        if sorted(o['used_by']) != sorted(usage.get(k, [])):
            errors.append(f"option list {k}: header says used by {o['used_by']}, schema uses {usage.get(k, [])}")
        o['used_by'] = usage.get(k, [])
        if o['source'] == 'authored' and len(o['values']) != o['_count']:
            errors.append(f"option list {k}: {len(o['values'])} values, header says {o['_count']}")
        if o['source'] != 'authored' and o['values']:
            errors.append(f'option list {k}: values listed in a {o["source"]} list')
        del o['_count']
        if 'same_as' in o:
            set_name, lst = o['same_as'].split('/')
            other = (siswa['options'].get(lst, {}).get('values') if set_name == 'skema-siswa'
                     else [s['label'] for s in ta.get(lst, [])] if set_name == 'tahun-ajaran' else None)
            if other != o['values']:
                errors.append(f"option list {k}: values differ from {o['same_as']}")
            o['same_as'] = {'set': set_name, 'list': lst, 'version': version(set_name)}
        if o['source'] == 'referensi-dapodik':
            lst = o.pop('ref', '').split('/', 1)[-1]
            r = ref['lists'].get(lst)
            if r is None:
                errors.append(f'option list {k}: no list {lst!r} in referensi-dapodik')
                continue
            o['ref'] = {'set': 'referensi-dapodik', 'list': lst, 'version': version('referensi-dapodik'),
                        'title': r['title'], 'labels_observed': len(r['options']), 'codes': r['codes']}
    for k in usage:
        if k not in options:
            errors.append(f'unknown option list {k}')

    # --- coverage of the Dapodik structure ---
    nm = set()
    for x in not_mapped:
        key = f"{x['kind']}: {x['item']}"
        if key not in universe:
            errors.append(f'NOT MAPPED names something Dapodik does not have: {key}')
        if key in covered:
            errors.append(f'NOT MAPPED item is mapped too: {key}')
        nm.add(key)
    for key in sorted(universe - covered - nm):
        errors.append(f'neither mapped nor listed under NOT MAPPED: {key}')
    for t in sorted(set(form_tables) - tables_used):
        errors.append(f'PTK form table not mapped to a table field: {t}')
    for r in sorted(set(gtk) - gtk_used):
        errors.append(f'GTK detail category not mapped to a table field: {r}')

    n_pending = sum(o['source'] == 'pending' for o in options.values())
    counts = [len(groups), n_fields, n_tables, n_auto, len(options), n_pending]
    if summary != counts:
        errors.append(f'SUMMARY line {summary} differs from the schema {counts} '
                      '(groups, fields, tables, auto, option lists, pending)')

    out = {
        'name': 'Data PTK (schema, detail tables and option lists)',
        'basis': {s: version(s) for s in ('ekspor-dapodik', 'referensi-dapodik', 'skema-siswa', 'tahun-ajaran')},
        'groups': groups,
        'options': options,
        'not_mapped': not_mapped,
        'errata': errata,
        'notes': notes,
    }
    blob = json.dumps(out, ensure_ascii=False, indent=1)
    if re.search(r'\d{6,}', blob):
        errors.append('a run of six or more digits in the output (personal data?)')
    if errors:
        sys.exit('refusing to write:\n  ' + '\n  '.join(errors))
    with open(dst, 'w', encoding='utf-8') as fh:
        fh.write(blob + '\n')
    cols = sum(len(f.get('columns', [])) for g in groups for f in g['fields'])
    print(f'{n_fields} fields ({n_tables} tables, {cols} sub-columns, {n_auto} auto) in {len(groups)} groups, '
          f'{len(options)} option lists ({n_pending} pending); mapped {len(covered)} of {len(universe)} Dapodik items, '
          f'{len(nm)} listed as not mapped; {len(gtk_used)} of {len(gtk)} GTK categories; {len(errata)} errata')


main()
