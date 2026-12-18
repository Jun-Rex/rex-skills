#!/usr/bin/env python3
"""Render local report JSON. No templates, scripts or file paths from input data."""
import argparse
import base64
import datetime
import html
import json
import math
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit, quote, parse_qsl

ROOT = Path(__file__).resolve().parents[1] / 'templates'
METRICS = ('播放', '点赞', '收藏', '评论', '分享')
ROLES = ('原作', '官方', '原始数据', '本地', '转引', '线索')
def need(ok, message):
    if not ok:
        raise ValueError(message)

def strings(obj, keys, where):
    need(isinstance(obj, dict), where+' 应为对象')
    for k in keys.split():
        need(isinstance(obj.get(k), str) and obj[k].strip(), where+' 缺少非空文本 '+k)

def array(obj, key, where, required=True):
    a = obj.get(key, [])
    need(isinstance(a, list) and (a or not required), where+' 请提供数组 '+key)
    return a

def number(x):
    return type(x) in (int, float) and math.isfinite(x) and x >= 0

def day(s):
    try:
        return datetime.date.fromisoformat(s)
    except (TypeError,ValueError):
        raise ValueError(f'请用 YYYY-MM-DD 写日期，收到 {str(s)[:28]}') from None

def sources(obj, where):
    for s in array(obj, 'sources', where):
        strings(s, 'role label at', where+' 来源')
        need(s['role'] in ROLES, where+' 未识别的来源类型')
        if s.get('url'):
            u = urlsplit(s['url'])
            need(u.scheme in ('https','http') and u.hostname and not u.username and not u.password
                 and not re.search(r'[\s\\]',s['url']) and not any(re.search('token|sign|credential|auth|session|key|secret|cookie',k,re.I) for k,v in parse_qsl(u.query)),
                 where+' 仅可使用公开原始链接，请去掉授权和分享参数')
        else:
            strings(s, 'reason', where+' 无直链，请写明 reason')
        if s.get('date'):
            day(s['date'])

def validate(d):
    strings(d, 'type title summary date', '报告')
    day(d['date'])
    for m in array(d,'method','报告'):
        strings(m,'title text','方法或限制')
    kind = d['type']
    need(kind in ('research','film','brief'), 'type 必须为 research / film / brief')
    if kind == 'research':
        start, end = (day(s) for s in d['window'])
        need(start <= end, '日期范围颠倒')
        used, urls = set(), set()
        limits = d.get('target_seconds')
        if limits is not None:
            need(isinstance(limits,list) and len(limits)==2 and all(number(v) for v in limits) and limits[0] <= limits[1], 'target_seconds 需要两个有序秒数')
        allowed = array(d,'target_forms','调研',False)
        for i,r in enumerate(array(d,'rows','调研'),1):
            p = f'样本 {i}'
            strings(r,'id title author platform form basis group finding',p)
            need(re.fullmatch('[a-zA-Z0-9_-]+',r['id']) and r['id'] not in used, p+' id 重复或含特殊字符')
            used.add(r['id'])
            sources(r,p)
            need(r['group'] in ('主样本','对照','待核'),p+' group 应为主样本、对照或待核')
            need(r['basis'] in ('全片','片段','转稿','标题与简介','标题','数据','转引'),p+' basis 无效')
            for s in r['sources']:
                if s['role']=='原作' and s.get('url'):
                    u=urlsplit(s['url'])
                    key=(u.hostname.removeprefix('www.'), u.path.rstrip('/'), tuple(sorted((k,v) for k,v in parse_qsl(u.query) if not k.startswith(('utm_', 'spm','share_')))))
                    need(key not in urls,p+' 重复原作，请合并记录或翻查直链')
                    urls.add(key)
            if r.get('date'):
                in_window=start <= day(r['date']) <= end
                need(in_window or r['group']!='主样本',p+' 窗口外只能放对照或待核')
            else:
                need(r['group']=='待核',p+' 日期未知，请放待核')
            if r['group']=='主样本':
                need(not allowed or r['form'] in allowed,p+' 片型不符，请放对照')
                need(limits is None or (number(r.get('seconds')) and limits[0]<=r['seconds']<=limits[1]),p+' 时长未知或不在目标范围')
                need(any(s['role'] in ROLES[:4] and (s.get('url') or s['role']=='本地') for s in r['sources']),p+' 缺原始出处，请移到待核')
                need(r['basis']!='转引',p+' 转引请移到待核')
            else:
                strings(r,'reason',p)
            if r.get('seconds') is not None:
                need(number(r['seconds']) and r['seconds']>0,p+' 时长应为正秒数')
            need(isinstance(r.get('metrics',{}),dict),p+' metrics 应为对象')
            for k,v in r.get('metrics',{}).items():
                need(k in METRICS and (v is None or (type(v)==int and v>=0)),p+' 未识别的指标或非整数，请用 null 表示缺失')
            for k in array(r,'approx',p,False):
                need(r['metrics'].get(k) is not None,p+' 近似数缺数值')
    elif kind == 'film':
        need(number(d.get('duration')) and d['duration']>0,'缺少有效媒体时长 duration')
        sources(d,'拉片')
        for key in ('segments','transcript'):
            prev=-1
            for i,c in enumerate(array(d,key,'拉片',key=='segments'),1):
                p=f'{key} 第 {i} 条'
                strings(c,'title' if key=='segments' else 'text',p)
                a=c.get('start')
                need(number(a) and prev<a<d['duration'],p+' 起点须单调递增，范围在片内')
                if key=='segments':
                    need(i>1 or a==0,p+' 必须从 0 开始，必要时独立标开场')
                else:
                    need(number(c.get('end')) and a<c['end']<=d['duration']+.05,p+' 字幕结束时间无效')
                    need(i==1 or d[key][i-2]['end']<=a+.001,p+' 转稿重叠，先校时')
                prev=a
        for i,c in enumerate(d['segments']):
            b = d['segments'][i+1]['start'] if i+1<len(d['segments']) else d['duration']
            c['end']=b
            need('frame' not in c or (number(c['frame']) and c['start']<=c['frame']<b), f'段 {i+1} 取帧时刻超出段落')
            c.pop('thumb',None)
        cuts=array(d,'cuts','拉片',False)
        need(all(number(t) and 0<t<d['duration'] for t in cuts) and sorted(set(cuts))==cuts,'画面变化点应递增、去重且在片内')
    else:
        for c in array(d,'chapters','简报'):
            strings(c,'title lead','简报章节')
            sources(c,c['title'])
            if 'chart' in c:
                strings(c,'unit','图形单位')
                for v in array(c,'chart','图形'):
                    strings(v,'name','图形项')
                    need(number(v.get('value')), '横条需要非负数')
            for a in array(c,'body','章节',False):
                strings(a,'title text','章节说明')
    return d

def probe(path):
    return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',path],text=True).strip())

def attach(d, video, dest, embed):
    need(d['type']=='film','只有 film 使用视频')
    video=video.resolve()
    need(video.is_file() and video.suffix.lower() in ('.mp4','.webm','.mov','.m4v'),'请选择本地 MP4 / WebM / MOV')
    need(abs(probe(video)-d['duration'])<.15, '原片时长与报告不符，请核对文件与时间轴')
    if embed:
        need(video.stat().st_size<40*1024*1024,'40 MiB 以上请用同目录视频或手动选择，去掉 --embed')
        mime={'.mov':'quicktime','.webm':'webm'}.get(video.suffix.lower(),'mp4')
        d['media']='data:video/'+mime+';base64,'+base64.b64encode(video.read_bytes()).decode()
    elif dest.resolve().parent==video.parent:
        d['media']='./'+quote(video.name)
    else:
        print('视频未内嵌且不在同一目录，打开报告需手动选原片。',file=sys.stderr)
    for s in d['segments']:
        t=s.get('frame',s['start']+min(.85,(s['end']-s['start'])/2))
        # A single decoded preview per authored segment, never an automatic shot label.
        b=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-ss',str(t),'-i',video,'-map','0:v:0','-frames:v','1','-vf',('scale=800:500:force_original_aspect_ratio=decrease' if s['start']==0 else 'scale=240:144:force_original_aspect_ratio=decrease'),'-q:v','4','-f','image2pipe','-vcodec','mjpeg','-'])
        if b:
            s.update(thumb='data:image/jpeg;base64,'+base64.b64encode(b).decode(),frame=round(t,5))

def plain(d):
    """A readable fallback for script-free previews, print and dense-text archiving."""
    def tag(key, value):
        return '<'+key+'>'+html.escape(str(value))+'</'+key+'>' if value else ''
    def citation(s):
        label=html.escape(s['label'])
        if s.get('url'):
            label='<a href="'+html.escape(s['url'])+'" rel="noreferrer" target="_blank">'+label+'</a>'
        return '<p>'+html.escape(s['role'])+' · '+label+' · '+html.escape(' · '.join(str(s[k]) for k in ('date','at','reason') if s.get(k)))+'</p>'
    def stamp(x):
        return f'{int(x//60):02}:{x%60:05.2f}'
    out=[tag('p',d['date']+' · '+d['summary'])]
    for x in d['method']:
        out.append(tag('h3',x['title'])+tag('p',x['text']))
    for k in ('rows','segments','chapters'):
        for r in d.get(k,[]):
            prefix=stamp(r['start'])+' ' if 'start' in r else ''
            out.append(tag('h2',prefix+r['title']))
            out.append(tag('p',' · '.join(str(r[key]) for key in ('group','platform','author','date','basis','form') if r.get(key))))
            if r.get('seconds'):
                out.append(tag('p',str(r['seconds'])+' 秒'))
            out.append(tag('p',' · '.join(k+('约 ' if k in r.get('approx',[]) else ' ')+str(v) for k,v in r.get('metrics',{}).items() if v is not None)))
            for key in ('reason','finding','seen','logic','lead'):
                out.append(tag('p',r.get(key)))
            if r.get('idea'):
                out.append(tag('p','建议试拍 · '+r['idea']))
            for x in r.get('chart',[]):
                out.append(tag('p',x['name']+' · '+str(x['value'])+r['unit']))
            for x in r.get('body',[]):
                out.append(tag('h3',x['title'])+tag('p',x['text']))
            out.extend(citation(x) for x in r.get('sources',[]))
    out.extend(citation(x) for x in d.get('sources',[]))
    for t in d.get('transcript',[]):
        out.append(tag('p',stamp(t['start'])+' '+t['text']))
    return ''.join(out)

def render(d):
    def read(name):return (ROOT/name).read_text(encoding='utf-8')
    data=json.dumps(d,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    assets={'plain':plain(d),'title':html.escape(d['title']),'css':read('style.css'),'js':read('base.js')+'\n'+read(d['type']+'.js'),'data':data}
    return re.sub(r'@@(title|css|js|data|plain)@@',lambda m:assets[m[1]],read('page.html'))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('-o','--output',type=Path)
    p.add_argument('--video',type=Path)
    p.add_argument('--embed',action='store_true')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    d=validate(json.loads(a.input.read_text(encoding='utf-8-sig')))
    d.pop('media',None)
    if d['type']=='research':
        print({g:sum(r['group']==g for r in d['rows']) for g in ('主样本','对照','待核')})
    if a.check:
        print('结构校验通过，仍需核验内容和来源。')
        return
    need(a.output and a.output.suffix.lower()=='.html','请用 -o 指定目标 .html')
    need(a.video or not a.embed, '--embed 需要 --video')
    if a.video:
        attach(d,a.video,a.output,a.embed)
    content=render(d)
    a.output.write_text(content,encoding='utf-8')
    print(f'{a.output} · {len(content.encode()):,} bytes')

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,KeyError,TypeError,AttributeError,subprocess.CalledProcessError) as e:
        sys.exit('未生成报告 · '+str(e))
