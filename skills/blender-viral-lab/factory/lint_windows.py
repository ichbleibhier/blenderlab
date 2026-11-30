#!/usr/bin/env python3
"""Lint PowerShell/.bat files shipped to the user's Windows PC for pitfalls that broke real runs.

    python lint_windows.py <folder-or-file> [...]     -> exit 1 if any problem
Checks (all seen in STRATA-01, 2026-11-29):
  PS001 hex literal >= 0x80000000 (Windows PowerShell 5.1 parses it as a NEGATIVE Int32 -> uint casts fail)
  PS002 assigning a reserved automatic variable ($profile, $home, $host, $input, $args, $error, $pid, $pwd ...)
  PS003 Win32 P/Invoke call not wrapped in try { } (non-essential calls must never stop a render)
  PS004 '&&' / '||' pipeline chains (PowerShell 7 only; 5.1 is the Windows default)
  PS005 here-string terminator not at line start
  BAT001 .bat without CRLF line endings
  BAT002 FOR loop variable written %X instead of %%X inside a .bat (instant crash, window closes)
"""
import re, sys, pathlib

RESERVED = {'profile', 'home', 'host', 'input', 'args', 'error', 'pid', 'pwd', 'true', 'false', 'null',
            'psitem', 'this', 'matches', 'lastexitcode', 'myinvocation', 'psscriptroot', 'pscommandpath'}

def lint_ps1(path):
    probs = []
    lines = pathlib.Path(path).read_text(encoding='utf-8', errors='replace').splitlines()
    for n, line in enumerate(lines, 1):
        code = line.split('#', 1)[0] if not line.lstrip().startswith('<#') else ''
        for m in re.finditer(r'\b0x([0-9A-Fa-f]{8})\b', code):
            if int(m.group(1), 16) >= 0x80000000:
                probs.append((n, 'PS001', f'hex literal {m.group(0)} is negative in PowerShell 5.1; use [uint32]{int(m.group(1), 16)}'))
        for m in re.finditer(r'\$([A-Za-z_]\w*)\s*=(?!=)', code):
            if m.group(1).lower() in RESERVED:
                probs.append((n, 'PS002', f'assigns reserved automatic variable ${m.group(1)}; rename it'))
        if re.search(r'\]::\w+\(', code) and 'DllImport' not in code and 'Math]' not in code and 'IO.' not in code \
                and 'Language.' not in code and not re.search(r'\btry\s*\{', code):
            if re.search(r'\[(Win|Native|Kernel|User32|Power)\.', code, re.I):
                probs.append((n, 'PS003', 'P/Invoke call outside try { } - wrap non-essential Win32 calls'))
        if re.search(r'[^|&]\s(&&|\|\|)\s', code):
            probs.append((n, 'PS004', "'&&'/'||' need PowerShell 7; use 'if ($LASTEXITCODE -eq 0) { }'"))
        if re.match(r'\s+"@\s*$', line) or re.match(r"\s+'@\s*$", line):
            probs.append((n, 'PS005', 'here-string terminator must start at column 1'))
    return probs

def lint_bat(path):
    raw = pathlib.Path(path).read_bytes()
    probs = [(1, 'BAT001', '.bat must use CRLF line endings')] if b'\n' in raw.replace(b'\r\n', b'') else []
    for n, line in enumerate(raw.decode('utf-8', 'replace').splitlines(), 1):
        if re.search(r'(?i)\bfor\b(\s+/\w+)*\s+(?<!%)%[a-z]\s+in\b', line) or re.search(r'(?<![%~\w])%[a-z]\b(?!%)', line.split('REM')[0]) and re.search(r'(?i)\bfor\b', line):
            probs.append((n, 'BAT002', 'FOR variable must be %%X in a .bat file (single % crashes the script)'))
    return probs

def main(paths):
    files = []
    for p in map(pathlib.Path, paths or ['.']):
        files += [p] if p.is_file() else [*p.rglob('*.ps1'), *p.rglob('*.bat'), *p.rglob('*.bat.template')]
    bad = 0
    for f in sorted(files):
        probs = lint_ps1(f) if f.suffix == '.ps1' else lint_bat(f)
        for n, code, msg in probs:
            print(f'{f}:{n}: {code} {msg}'); bad += 1
    print(f'lint_windows: {len(files)} files, {bad} problems')
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
