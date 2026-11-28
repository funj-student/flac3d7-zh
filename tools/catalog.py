"""Merge captured candidates into TS as unfinished, validate, and compile QM."""
import argparse
import collections
import json
import re
import subprocess
from pathlib import Path
import xml.etree.ElementTree as ET

parser = argparse.ArgumentParser()
parser.add_argument('--ts', type=Path, default=Path(__file__).resolve().parents[1] /
                    'src/flac7_language/resources/zh_CN.ts')
parser.add_argument('--merge', type=Path)
parser.add_argument('--lrelease', type=Path)
args = parser.parse_args()
tree = ET.parse(str(args.ts))
contexts = {}
pairs = set()
finished = 0
for ctx in tree.findall('context'):
    name = ctx.findtext('name')
    if name in contexts:
        raise ValueError('Duplicate context: ' + name)
    contexts[name] = ctx
    for msg in ctx.findall('message'):
        source = msg.findtext('source')
        key = name, source
        if not source or key in pairs:
            raise ValueError('Empty or duplicate source: ' + str(key))
        pairs.add(key)
        tr = msg.find('translation')
        if tr is None or tr.get('type') == 'unfinished':
            continue
        if not tr.text:
            raise ValueError('Empty translation: ' + str(key))
        if re.findall(r'<[^>]+>', source) != re.findall(r'<[^>]+>', tr.text):
            raise ValueError('Markup or link target mismatch: ' + str(key))
        for pattern in (r'%(?:L?[1-9]\d*|n)', r'(?<!&)&([a-zA-Z0-9])'):
            def tokens(s):
                return collections.Counter(x.lower() for x in re.findall(pattern, s))
            if tokens(source) != tokens(tr.text):
                raise ValueError('Placeholder or mnemonic mismatch: ' + str(key))
        finished += 1
if args.merge:
    for name, source in json.loads(args.merge.read_text(encoding='utf-8')):
        if (name, source) in pairs:
            continue
        if name not in contexts:
            ctx = contexts[name] = ET.SubElement(tree.getroot(), 'context')
            ET.SubElement(ctx, 'name').text = name
        msg = ET.SubElement(contexts[name], 'message')
        ET.SubElement(msg, 'source').text = source
        ET.SubElement(msg, 'translation', type='unfinished')
        pairs.add((name, source))
    ET.indent(tree, space='  ')
    tree.write(str(args.ts), encoding='utf-8', xml_declaration=True)
if args.lrelease:
    subprocess.run([str(args.lrelease), '-nounfinished', str(args.ts)], check=True)
print('{} finished, {} total'.format(finished, len(pairs)))
