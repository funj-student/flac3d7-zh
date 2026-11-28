"""Generate the offline review table directly from Qt Linguist source."""
from html import escape
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
def module(context):
    parts = context.split('/')
    if parts[0] == 'menu':
        menus = {'&Edit':'编辑','&File':'文件与工程','&Tools':'工具','&Help':'帮助',
                 '&Layout':'布局','&Panes':'窗格','&Python':'Python'}
        return '菜单 · ' + (menus[parts[1]] if len(parts)>1 else '主菜单')
    if parts[0] == 'options':
        return '选项 · 导航'
    owner = parts[1]
    rules = [('extruder::','拉伸'),('guibody::','构块'),('guigeompane::','几何'),
             ('block::','本构与模块配置'),('FishTab','FISH'),('Terminal','控制台'),
             ('EmbeddedCycle','控制台'),('Editor','编辑器'),('Startup','启动'),
             ('MailTab','邮件设置'),('Model','模型'),('Project','工程'),
             ('Movie','动画'),('ListOptions','列表输出'),('Results','结果输出'),
             ('Plot','绘图'),('Display','绘图'),('Attribute','显示属性'),
             ('ControlSet','控制面板'),('Options','选项'),('Tab','选项')]
    return next((name for token,name in rules if token in owner),'通用界面')

def render():
    tree=ET.parse(ROOT/'src/flac7_language/resources/zh_CN.ts')
    entries=[]
    for c in tree.findall('context'):
        key=c.findtext('name')
        for msg in c.findall('message'):
            entries.append((module(key),key,msg.findtext('source'),msg.findtext('translation')))
    rows=[]
    for group,ctx,source,zh in sorted(entries):
        rows.append('<tr>'+''.join('<td>'+escape(v)+'</td>' for v in (group,ctx,source,zh))+'</tr>')
    groups=''.join('<option>'+escape(v)+'</option>' for v in sorted(set(r[0] for r in entries)))
    page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>FLAC3D 7.0 中英文译项审核表</title>
<style>body{font:16px/1.55 system-ui,sans-serif;margin:24px;color:#182b36}table{width:100%;border-collapse:collapse}td,th{vertical-align:top;text-align:left;padding:9px;border-bottom:1px solid #c9d4d9}td{white-space:pre-wrap;overflow-wrap:anywhere}td:nth-child(2){font:13px/1.6 monospace;max-width:220px}thead{position:sticky;top:0;background:#e8f2f3}input,select{font:inherit;margin:0 16px 12px 4px}@media print{label{display:none}thead{position:static}}</style>
<h1>FLAC3D 7.0 中英文译项审核表</h1><p>按模块筛选或搜索原文、译文及上下文。空格、换行、助记符和 HTML 均按 TS 原文显示。修改请提交对应的 TS 条目。</p>
<label>功能模块<select id="group"><option value="">全部</option>GROUPS</select></label><label>搜索<input id="query" type="search"></label><output id="count"></output>
<table><thead><tr><th>功能模块</th><th>控件上下文</th><th>英文原文</th><th>中文译文</th></tr></thead><tbody>ROWS</tbody></table>
<script>const g=document.querySelector('#group'),q=document.querySelector('#query');function filter(){let n=0;for(const r of document.querySelectorAll('tbody tr')){r.hidden=Boolean(g.value&&r.cells[0].textContent!==g.value)||!r.textContent.toLowerCase().includes(q.value.toLowerCase());if(!r.hidden)n++}document.querySelector('#count').textContent=n+' 条'}g.onchange=q.oninput=filter;filter()</script></html>'''
    return page.replace('GROUPS',groups).replace('ROWS','\n'.join(rows))+'\n'

if __name__=='__main__':
    path=ROOT/'review/translations.html'
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(render().encode('utf-8'))
