#!/usr/bin/env python3
"""Builds sms-sender/AutoBill.gs from public/index.html.

The Apps Script bills tenants on the 1st of the month with the ledger's own code: this copies every
function that abNewInvoices and abBillSmsDocs need, unchanged, into AutoBill.gs, so server billing
cannot drift from the "Generate / refresh invoices" button. Run it after every change to billing:

    python3 tools/build-autobill.py

then paste sms-sender/AutoBill.gs into the Apps Script project (replace the whole file).
"""
import re, bisect, pathlib, datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
ROOTS = ['abNewInvoices', 'abBillSmsDocs', 'abUnbilled', 'smsCfg', 'compute', 'tenBal', 'DEFAULT_SETTINGS']
# provided by AutoBill.gs itself
STOP = {'S', 'ME', 'todayStr', 'TODAY'}
N0 = 'function n0(n){const v=Math.round(+n||0);return (v<0?"-":"")+String(Math.abs(v)).replace(/\\B(?=(\\d{3})+(?!\\d))/g,",")}\n'


def main_script(html):
    blocks = re.findall(r'<script>(.*?)</script>', html, re.S)
    return max(blocks, key=len)


def definitions(js):
    """top-level definitions that start at column 0, with their source, in file order"""
    starts = [(m.start(), m.group(2)) for m in re.finditer(r'^(async function|function|const|let|var)\s+([A-Za-z_$][\w$]*)', js, re.M)]
    lines = [m.start() for m in re.finditer(r'^\S', js, re.M)]
    out = {}
    for pos, name in starts:
        i = bisect.bisect_right(lines, pos)
        end = len(js)
        while i < len(lines):
            if js[lines[i]] not in '})]':
                end = lines[i]
                break
            i += 1
        if name in out:
            out.setdefault('__dupes__', []).append(name)
            continue
        out[name] = (pos, js[pos:end])
    return out


def closure(D):
    seen, todo = set(), list(ROOTS)
    while todo:
        n = todo.pop()
        if n in seen or n in STOP or n not in D:
            continue
        seen.add(n)
        for ident in set(re.findall(r'[A-Za-z_$][\w$]*', D[n][1])):
            if ident in D and ident not in seen:
                todo.append(ident)
    return sorted(seen, key=lambda n: D[n][0])


def main():
    html = (ROOT / 'public' / 'index.html').read_text(encoding='utf-8')
    D = definitions(main_script(html))
    dupes = D.pop('__dupes__', [])
    names = closure(D)
    if dupes:
        raise SystemExit(f'defined twice in the ledger (the browser uses the last one): {dupes}')
    for bad in ('document.', 'window.', 'localStorage', 'render(', 'toast('):
        hits = [n for n in names if bad in D[n][1]]
        if hits:
            raise SystemExit(f'{bad} found in {hits}: these functions cannot run on the server')
    body = ''.join(N0 if n == 'n0' else D[n][1].rstrip('\n') + '\n' for n in names)
    stamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    gs = (ROOT / 'tools' / 'autobill-template.gs').read_text(encoding='utf-8')
    gs = gs.replace('/*@@LEDGER_CODE@@*/', body.rstrip('\n')).replace('@@STAMP@@', stamp).replace('@@NAMES@@', ', '.join(names))
    (ROOT / 'sms-sender' / 'AutoBill.gs').write_text(gs, encoding='utf-8')
    print(f'AutoBill.gs: {len(names)} ledger definitions, {len(body)} characters')


if __name__ == '__main__':
    main()
