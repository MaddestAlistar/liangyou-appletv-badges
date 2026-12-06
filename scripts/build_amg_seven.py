import copy, io, itertools, json, re
from pathlib import Path
from urllib.parse import unquote
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont
base='https://raw.githubusercontent.com/MaddestAlistar/liangyou-appletv-badges/main/'
src=json.loads(Path('LiangYou-AmG-V2.json').read_text())
dyn=json.loads(Path('LiangYou-AmG-V2-Dynamic.json').read_text())
by={f['id']:f for f in src['filters']}
animated={f['id']:f for f in dyn['filters']}
assert len(by)==len(animated)==623
groupids=['platform','picture','audio','language','details','stack','spare']
groupnames=['01 Platform','02 Picture','03 Audio','04 Language & Subtitle','05 Details','06 FPS & Bitrate','07 Spare']
groups=[dict(id=k,name=n,color='#00000000',borderColor='#00000000',isExpanded=True) for k,n in zip(groupids,groupnames)]
rules={k:[] for k in groupids}
raw={k:re.sub(r'^\(\?i\)','',f['pattern']) for k,f in by.items()}
# Compact positive predicates for picture axes; explicit priorities below replace
# repeated exclusions from the single-badge patterns.
raw.update({
'r-8k':r'(?<![a-z0-9])(?:8k|4320[pi]?|7680\s*[x×*]\s*\d{3,4})(?![a-z0-9])',
'r-4k':r'(?<![a-z0-9])(?:4k|2160[pi]?|(?:3840|4096)\s*[x×*]\s*\d{3,4})(?![a-z0-9])|超高清|(?:video[\s._-]*)?width[\s:="\x27_-]*(?:3840|4096)(?!\d)|(?<![a-z0-9])(?:uhd|ultra[\s._-]*hd)(?![a-z0-9])(?![\s._-]*(?:blu[\s._-]*ray|bd))',
'r-1080p':r'(?<![a-z0-9])(?:1080[pi]?|fhd|full[\s._-]*hd|1920\s*[x×*]\s*\d{3,4})(?![a-z0-9])',
'r-720p':r'(?<![a-z0-9])(?:720[pi]?|1280\s*[x×*]\s*720)(?![a-z0-9])',
'v-hdr10p':r'(?<![a-z0-9])hdr[\s._-]*10[\s._-]*(?:\+|plus|p)(?![a-z0-9])',
'v-hdr10':r'(?<![a-z0-9])hdr[\s._-]*10(?![a-z0-9])',
'v-hdr':r'(?<![a-z0-9])hdr(?![a-z0-9])',
})
def look(k): return r'(?=[\s\S]*(?:'+raw[k]+r'))'
def absent(keys):
    return r'(?![\s\S]*(?:'+'|'.join('(?:'+raw[k]+')' for k in keys)+r'))' if keys else ''
def choice(axis,k):
    # The picture vision axis uses the positive DV predicate for priority.
    # If DV is fused into audio, allow an empty picture vision slot instead.
    if axis is picture[1]:
        if k is None:
            return '(?:'+absent(axis)+'|'+dual_yes+')'
        if k=='v-dv':
            return look(k)+absent(axis[:axis.index(k)])+dual_no
    return absent(axis) if k is None else look(k)+absent(axis[:axis.index(k)])
def pattern(axes,values,extra=''):
    p='(?i)^'+extra+''.join(choice(a,k) for a,k in zip(axes,values))+r'[\s\S]*$'
    assert len(p.encode())<=4095, (values,len(p.encode()))
    re.compile(p)
    return p
# Dual Dolby occupies the audio slot when DV and Atmos are present without 4K.
# Preserve 4K DV as the preferred picture fusion. Never invent an 8K P7 fusion.
dv_raw=raw['v-dv']
dual=r'^'+look('v-dv')+look('a-atmos')+absent(['r-4k','dvp7','dvp8','dvp5'])+r'[\s\S]*$'
dual_yes=r'(?='+dual+r')'
dual_no=r'(?!'+dual+r')'
# 7 group order; original platform/release identifiers and patterns remain usable.
for f in src['filters']:
    if f['groupId'] in ('platform','release-group','cn-brand','us-brand') and f['id']!='rg-fgt':
        item=copy.deepcopy(f);item['groupId']='platform'
        rules['platform'].append((item,animated[f['id']]['imageURL']))
@lru_cache(maxsize=None)
def art(k):
    url=by[k]['imageURL']
    rel=Path('assets')/unquote(url.split('/assets/',1)[1])
    return Image.open(rel).convert('RGBA')
def label(s,color=(233,194,114)):
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',62)
    b=font.getbbox(s)
    im=Image.new('RGBA',(b[2]-b[0]+32,120))
    ImageDraw.Draw(im).text((16-b[0],(120-(b[3]-b[1]))//2-b[1]),s,font=font,fill=color+(255,))
    return im
def horizontal(ims):
    im=Image.new('RGBA',(sum(x.width for x in ims)+8*(len(ims)-1),120))
    x=0
    for a in ims:
        im.alpha_composite(a,(x,(120-a.height)//2));x+=a.width+8
    return im
def stacked(ims):
    parts=[]
    for a in ims:
        a=a.crop(a.getchannel('A').getbbox())
        scale=min(49/a.height,300/a.width)
        a=a.resize((max(1,round(a.width*scale)),max(1,round(a.height*scale))),Image.Resampling.LANCZOS)
        parts.append(a)
    im=Image.new('RGBA',(max(a.width for a in parts)+24,120))
    for i,a in enumerate(parts):
        im.alpha_composite(a,((im.width-a.width)//2,8+55*i+(49-a.height)//2))
    return im
def make_gif(im,path):
    a=np.asarray(im)
    rgb=a[:,:,:3].astype(np.float32)*.88
    mask=a[:,:,3]>=100
    yy,xx=np.indices(mask.shape,dtype=np.float32)
    pos=xx-.47*(yy-im.height/2)
    sigma=max(8,min(65,im.width*.1))
    frames=[]
    for k in range(14):
        center=pos.min()-3*sigma+(pos.max()-pos.min()+6*sigma)*k/13
        blend=.9*np.exp(-.5*((pos-center)/sigma)**2)
        arr=np.clip(rgb+(255-rgb)*blend[:,:,None],0,255).astype(np.uint8)
        p=Image.fromarray(arr).quantize(colors=255,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
        p.paste(255,mask=Image.fromarray(np.where(mask,0,255).astype(np.uint8)))
        pal=p.getpalette();p.putpalette((pal+[0]*768)[:768])
        frames.append(p)
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=[800]+[130]*12+[1640],loop=0,transparency=255,disposal=2,optimize=False)
    with Image.open(path) as check:
        assert check.is_animated and check.n_frames>=3 and check.info.get('loop')==0,path
        for n in range(check.n_frames):check.seek(n);check.load()
def add(group,axes,values,variant='',extra=''):
    ids=[k for k in values if k]
    if not ids:return
    p=pattern(axes,values,extra)
    key='seven-'+group+'-'+'-'.join(ids)+('-'+variant if variant else '')
    names=[by[k]['name'] for k in ids]
    fused=None
    images=[art(k) for k in ids]
    if group=='picture' and 'r-4k' in ids:
        for k,t in [('v-dv','4K DV'),('v-hdr10p','4K HDR10+'),('v-hdr10','4K HDR')]:
            if k in ids:
                fused=label(t);images=[fused]+[art(v) for v in ids if v not in ('r-4k',k)];break
    if group=='audio' and variant=='dual':
        fused=label('DV + ATMOS')
        images=[fused]+[art(k) for k in ids if k!='a-atmos']
        names=['双杜比']+[by[k]['name'] for k in ids if k!='a-atmos']
    elif group=='audio' and 'a-atmos' in ids and 'ch-714' in ids:
        fused=stacked([label('ATMOS'),label('7.1.4')])
        images=[fused]
    if len(ids)==1 and fused is None:
        url=by[ids[0]]['imageURL'];gif=animated[ids[0]]['imageURL']
    else:
        if len(images)==2 and group in ('audio','stack') and fused is None and all(a.width/a.height<=3.3 for a in images):
            im=stacked(images)
        else:im=horizontal(images)
        dest=Path('assets/amg-seven-v1')/group/(key+'.png')
        dest.parent.mkdir(parents=True,exist_ok=True)
        im.save(dest,optimize=True)
        gifpath=dest.with_suffix('.gif')
        make_gif(im,gifpath)
        url=base+dest.as_posix();gif=base+gifpath.as_posix()
    f=dict(id=key,groupId=group,name=' · '.join(names),pattern=p,imageURL=url,tagColor='#00000000',borderColor='#00000000',textColor='#00000000',tagStyle='filled',isEnabled=True,type='filter')
    rules[group].append((f,gif))
picture=[
 ['r-8k','r-4k','r-1080p','r-720p'],
 ['dvp7','dvp8','dvp5','v-dv','v-hdr10p','v-hdr10','v-hdrvivid','v-hlg','v-hdr'],
 ['s-iso','s-remux','s-uhdbd','s-bluray','s-webdl','s-webrip','s-hdtv'],
 ['bd-12','bd-10']]
audio=[['a-atmos','a-dtsx','a-truehd','a-dtshdma','a-dtshd','a-lpcm','a-flac','a-ddp','a-dts','a-dd','a-aac','a-lossless'],['ch-714','ch-514','ch-512','ch-71','ch-51']]
language=[['lang-dual','lang-cn','lang-tw','lang-yue','lang-en','lang-jp','lang-kr']+[f['id'] for f in src['filters'] if f['groupId']=='language' and f['id'] not in ['lang-dual','lang-cn','lang-tw','lang-yue','lang-en','lang-jp','lang-kr']],['sub-fx','sub-en','sub-cn','sub-tw','sub-zh','sub-eng','sub-in','sub-emb','sub-ext','sub-no']]
details=[['v-imaxe','v-imax','m-director','m-uncut','m-3d','m-zhencai'],['ed-cc','ed-arrow','ed-dieying']]
stack=[['fps-120','fps-60'],['br-uhigh','s-highbit']]
spare=[['c-vvc','c-av1']]
# Compile and test all variants before rendering.
specs=[]
for group,axes in [('picture',picture),('audio',audio),('language',language),('details',details),('stack',stack),('spare',spare)]:
    for vals in itertools.product(*[a+[None] for a in axes]):
        if not any(vals):continue
        if group=='audio' and vals[0]=='a-atmos':
            specs.append((group,axes,vals,'dual',dual_yes))
            specs.append((group,axes,vals,'',dual_no))
        else:specs.append((group,axes,vals,'',''))
compiled={g:[] for g in groupids}
for g,axes,vals,variant,extra in specs:compiled[g].append((vals,variant,re.compile(pattern(axes,vals,extra))))
cases=[
 ('iQIYI.4K.DV.WEB-DL.10Bit.Dolby.Atmos.7.1.4.120FPS.超高码率.国语.简中.AV1',{'picture':('r-4k','v-dv','s-webdl','bd-10'),'audio':('a-atmos','ch-714'),'stack':('fps-120','br-uhigh'),'language':('lang-cn','sub-cn'),'spare':('c-av1',)}),
 ('1080p.4K.HDR10+.HDR10.BluRay.WEB-DL.TrueHD.DTS-HD.MA 7.1 5.1 高码率',{'picture':('r-4k','v-hdr10p','s-bluray',None),'audio':('a-truehd','ch-71'),'stack':(None,'s-highbit')}),
 ('1080p.DV.Atmos.5.1.WEB-DL',{'picture':('r-1080p',None,'s-webdl',None),'audio':('a-atmos','ch-51')}),
 ('8K DV P7 ISO 12Bit Atmos 7.1.4 国语 简中 IMAX Criterion 120FPS 超高码率',{'picture':('r-8k','dvp7','s-iso','bd-12'),'audio':('a-atmos','ch-714'),'details':('v-imax','ed-cc'),'stack':('fps-120','br-uhigh'),'language':('lang-cn','sub-cn')}),
 ('SDR.H.264.HEVC.8Bit.24FPS.中码率',{}),
 ('1080p.WEB-DL',{'picture':('r-1080p',None,'s-webdl',None)})]
cases.append(('1080p DV HDR10 Atmos 5.1 WEB-DL',{'picture':('r-1080p',None,'s-webdl',None),'audio':('a-atmos','ch-51')}))
for s,expected in cases:
    for g in compiled:
        matches=[(v,t) for v,t,p in compiled[g] if p.search(s)]
        assert len(matches)<=1,(s,g,matches)
        if g in expected:assert matches and matches[0][0]==expected[g],(s,g,matches,expected[g])
    if s.startswith('SDR.'):assert not any(p.search(s) for items in compiled.values() for _,_,p in items)
print('Pre-render validation passed:',len(specs),'combination rules; maximum UTF-8 bytes:',max(len(p.pattern.encode()) for rows in compiled.values() for _,_,p in rows),flush=True)
# Rendering is deterministic; existing V2 and original images are untouched.
for g,axes,vals,variant,extra in specs:add(g,axes,vals,variant,extra)
# Secondary unsupported resolutions remain available as a sparse picture fallback
# only if no common picture field is recognized.
for k in ['r-960p','r-576p','r-540p','r-480p']:
    p='(?i)^'+look(k)+absent([x for axis in picture for x in axis])+absent(['r-960p','r-576p','r-540p','r-480p'][:['r-960p','r-576p','r-540p','r-480p'].index(k)])+r'[\s\S]*$'
    assert len(p.encode())<=4095
    re.compile(p)
    f=copy.deepcopy(by[k]);f.update(id='seven-picture-'+k,groupId='picture',pattern=p)
    rules['picture'].append((f,animated[k]['imageURL']))
pairs=[p for g in groupids for p in rules[g]]
assert len({f['id'] for f,_ in pairs})==len(pairs)
assert all(len(f['pattern'].encode())<=4095 for f,_ in pairs)
for isdynamic in (False,True):
    filters=[]
    for f,gif in pairs:
        f=copy.deepcopy(f)
        if isdynamic:f['imageURL']=gif
        rel=Path('assets')/unquote(f['imageURL'].split('/assets/',1)[1])
        assert rel.is_file(),rel
        filters.append(f)
    cfg={'groups':groups,'filters':filters}
    out=Path('LiangYou-AmG-Seven'+('-Dynamic' if isdynamic else '')+'.json')
    out.write_text(json.dumps(cfg,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    print(out,len(filters),out.stat().st_size)
print('Groups:',{g:len(rules[g]) for g in groupids},'tests passed:',len(cases))
