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
# Compact 120px canvas; at 56px display height the text is about 14-17px.
# Keep logos colored, use off-white ink and restrained champagne for technical tiers.
INK=(228,232,237)
GOLD=(223,193,130)
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
PREMIUM={'r-4k','r-8k','v-dv','dvp5','dvp7','dvp8','v-hdr10p','a-atmos','a-truehd','a-dtsx','ch-714','fps-120','br-uhigh'}
SHORT={'r-4k':'4K','r-8k':'8K','r-1080p':'1080P','r-720p':'720P','r-960p':'960P','r-576p':'576P','r-540p':'540P','r-480p':'480P',
'v-dv':'DV','dvp5':'DV P5','dvp7':'DV P7','dvp8':'DV P8','v-hdr10p':'HDR10+','v-hdr10':'HDR10','v-hdrvivid':'HDR Vivid','v-hlg':'HLG','v-hdr':'HDR',
's-iso':'ISO','s-remux':'REMUX','s-uhdbd':'UHD BD','s-bluray':'Blu-ray','s-webdl':'WEB-DL','s-webrip':'WEBRip','s-hdtv':'HDTV','bd-12':'12Bit','bd-10':'10Bit',
'a-atmos':'Atmos','a-truehd':'TrueHD','a-dtsx':'DTS:X','a-dtshdma':'DTS-HD MA','a-dtshd':'DTS-HD','a-lpcm':'LPCM','a-flac':'FLAC','a-ddp':'DD+','a-dts':'DTS','a-dd':'DD','a-aac':'AAC',
'ch-714':'7.1.4','ch-514':'5.1.4','ch-512':'5.1.2','ch-71':'7.1','ch-51':'5.1','v-imaxe':'IMAX Enhanced','v-imax':'IMAX','ed-cc':'CC','c-av1':'AV1','c-vvc':'VVC','fps-60':'60FPS','fps-120':'120FPS'}
@lru_cache(maxsize=None)
def font(size):
    return ImageFont.truetype(FONT,size)
def label(s,color=GOLD,height=54,mark=None):
    f=font(54)
    b=f.getbbox(s)
    im=Image.new('RGBA',(b[2]-b[0]+4,b[3]-b[1]+4))
    ImageDraw.Draw(im).text((2-b[0],2-b[1]),s,font=f,fill=color+(255,))
    im=im.crop(im.getchannel('A').getbbox())
    scale=min(height/im.height,330/im.width)
    im=im.resize((max(1,round(im.width*scale)),max(1,round(im.height*scale))),Image.Resampling.LANCZOS)
    # One small line pictogram on the key information, not an extra badge.
    icon=36 if mark else 0
    canvas=Image.new('RGBA',(im.width+24+icon+(8 if mark else 0),120))
    x=12
    if mark:
        d=ImageDraw.Draw(canvas)
        col=color+(255,)
        y=45
        if mark=='screen':
            d.rounded_rectangle((x,y,x+28,y+23),radius=3,outline=col,width=3)
            d.line((x+10,y+27,x+19,y+27),fill=col,width=3)
            d.line((x+9,y+3,x+9,y+20),fill=col,width=2)
            d.line((x+19,y+3,x+19,y+20),fill=col,width=2)
        elif mark=='audio':
            for off,h in [(0,13),(8,24),(16,19),(24,9)]:
                d.rounded_rectangle((x+off,y+27-h,x+off+4,y+27),radius=1,fill=col)
        elif mark=='disc':
            d.ellipse((x,y,x+28,y+28),outline=col,width=3)
            d.ellipse((x+11,y+11,x+17,y+17),outline=col,width=2)
        elif mark=='hdr':
            d.arc((x+4,y+2,x+25,y+24),180,360,fill=col,width=3)
            d.line((x,y+20,x+29,y+20),fill=col,width=3)
            d.line((x+14,y,x+14,y+5),fill=col,width=2)
        x+=38
    canvas.alpha_composite(im,(x,(120-im.height)//2))
    return canvas
@lru_cache(maxsize=None)
def art(k):
    f=by[k]
    g=f['groupId']
    color=GOLD if k in PREMIUM else INK
    if k in SHORT:
        mark='screen' if k.startswith('r-') else 'audio' if k=='a-atmos' else 'disc' if k=='s-iso' else None
        return label(SHORT[k],color,54,mark)
    if g=='language' and f['name'].isascii():
        return label(f['name'],INK,52)
    rel=Path('assets')/unquote(f['imageURL'].split('/assets/',1)[1])
    im=Image.open(rel).convert('RGBA')
    alpha=im.getchannel('A')
    bb=alpha.point(lambda x:255 if x>=100 else 0).getbbox() or alpha.getbbox()
    if bb is None:raise ValueError('Empty badge: '+k)
    im=im.crop(bb)
    # Actual streaming platform logos keep their original colors. Release names
    # and ordinary technology use neutral white rather than rainbow text.
    keep=g in ('platform','cn-brand','us-brand','language')
    if not keep:
        ink=Image.new('RGBA',im.size,color+(255,));ink.putalpha(im.getchannel('A'));im=ink
    h=60 if g in ('platform','cn-brand','us-brand') else 52
    scale=min(h/im.height,290/im.width)
    im=im.resize((max(1,round(im.width*scale)),max(1,round(im.height*scale))),Image.Resampling.LANCZOS)
    canvas=Image.new('RGBA',(im.width+24,120))
    canvas.alpha_composite(im,(12,(120-im.height)//2))
    # Add the actual name only to icon-like platform marks; don't duplicate wordmarks.
    if g=='platform' and im.width/im.height<1.55 and f['name'].isascii() and len(f['name'])<=14:
        canvas=horizontal([canvas,label(f['name'],INK,45)],separator=False)
    return canvas
def horizontal(ims,separator=True):
    if len(ims)==1:return ims[0].copy()
    im=Image.new('RGBA',(sum(x.width for x in ims)+4*(len(ims)-1),120))
    d=ImageDraw.Draw(im);x=0
    for i,a in enumerate(ims):
        im.alpha_composite(a,(x,(120-a.height)//2));x+=a.width
        if i<len(ims)-1:
            if separator:d.line((x+1,34,x+1,86),fill=(181,196,213,145),width=2)
            x+=4
    return im
def stacked(ims):
    parts=[]
    for a in ims:
        a=a.crop(a.getchannel('A').getbbox())
        scale=min(36/a.height,280/a.width)
        a=a.resize((max(1,round(a.width*scale)),max(1,round(a.height*scale))),Image.Resampling.LANCZOS)
        parts.append(a)
    im=Image.new('RGBA',(max(a.width for a in parts)+28,120))
    d=ImageDraw.Draw(im)
    for i,a in enumerate(parts):
        im.alpha_composite(a,((im.width-a.width)//2,18+48*i+(36-a.height)//2))
    d.line((13,59,im.width-14,59),fill=(181,196,213,145),width=2)
    return im
def glass_capsule(im,key):
    # One glass panel per matched combination, not one panel per constituent.
    # The actual ink is enlarged from 34 to 54px on the fixed 120px canvas.
    # Preserve its proportions; shrink only unusually wide combinations.
    if im.width>790:
        scale=790/im.width
        im=im.resize((790,max(1,round(im.height*scale))),Image.Resampling.LANCZOS)
    content=im
    emblem='bolt' if 'fps-120' in key else 'channels' if 'ch-714' in key else None
    extra=30 if emblem else 0
    w=max(112,content.width+24+extra)
    h=120
    # Rounded, blue-gray glass, with an opaque-enough base for GIF first-frame fallback.
    box=(3,8,w-4,112)
    mask=Image.new('L',(w,h),0)
    ImageDraw.Draw(mask).rounded_rectangle(box,radius=22,fill=255)
    yy,xx=np.indices((h,w),dtype=np.float32)
    t=np.clip((yy-8)/104,0,1)
    highlight=np.exp(-((xx/w-.18)**2/.16+(yy/120-.12)**2/.22))
    top=np.array([55,75,98],dtype=np.float32)
    bottom=np.array([24,34,48],dtype=np.float32)
    rgb=top[None,None,:]*(1-t[:,:,None])+bottom[None,None,:]*t[:,:,None]
    rgb=rgb+highlight[:,:,None]*np.array([14,17,20])
    rgba=np.empty((h,w,4),np.uint8)
    rgba[:,:,:3]=np.clip(rgb,0,255).astype(np.uint8)
    rgba[:,:,3]=(np.asarray(mask,dtype=np.float32)*.93).astype(np.uint8)
    canvas=Image.fromarray(rgba,'RGBA')
    d=ImageDraw.Draw(canvas)
    d.rounded_rectangle(box,radius=22,outline=(181,201,222,225),width=2)
    d.rounded_rectangle((6,11,w-7,109),radius=19,outline=(111,139,166,115),width=1)
    d.line((27,12,w-28,12),fill=(221,234,247,145),width=2)
    canvas.alpha_composite(content,((w-extra-content.width)//2,(h-content.height)//2))
    if emblem:
        d=ImageDraw.Draw(canvas)
        x=w-25;y=23
        d.ellipse((x-17,y-17,x+17,y+17),fill=(31,40,52,255),outline=GOLD+(255,),width=2)
        if emblem=='bolt':
            d.polygon([(x+2,y-12),(x-9,y+2),(x-1,y+2),(x-4,y+12),(x+10,y-4),(x+2,y-4)],fill=GOLD+(255,))
        else:
            d.arc((x-10,y-11,x+10,y+10),180,360,fill=GOLD+(255,),width=3)
            d.rounded_rectangle((x-12,y-1,x-6,y+9),radius=2,fill=GOLD+(255,))
            d.rounded_rectangle((x+6,y-1,x+12,y+9),radius=2,fill=GOLD+(255,))
    return canvas
def save_art(im,group,key):
    im=glass_capsule(im,key)
    dest=Path('assets/amg-seven-glass')/group/(key+'.png')
    dest.parent.mkdir(parents=True,exist_ok=True)
    assert im.height==120 and im.width>0 and im.getchannel('A').getbbox(),key
    im.save(dest,optimize=True)
    gifpath=dest.with_suffix('.gif')
    make_gif(im,gifpath)
    return base+dest.as_posix(),base+gifpath.as_posix()
# Platform images are rendered after make_gif has been defined.
def make_gif(im,path):
    a=np.asarray(im)
    rgb=a[:,:,:3].astype(np.float32)
    mask=a[:,:,3]>=100
    yy,xx=np.indices(mask.shape,dtype=np.float32)
    pos=xx-.47*(yy-im.height/2)
    sigma=max(8,min(65,im.width*.1))
    frames=[]
    for k in range(14):
        center=pos.min()-3*sigma+(pos.max()-pos.min()+6*sigma)*k/13
        blend=.27*np.exp(-.5*((pos-center)/sigma)**2)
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
                fused=label(t,GOLD,54,'screen');images=[fused]+[art(v) for v in ids if v not in ('r-4k',k)];break
    if group=='audio' and variant=='dual':
        fused=label('DV + ATMOS',GOLD,54,'audio')
        images=[fused]+[art(k) for k in ids if k!='a-atmos']
        names=['双杜比']+[by[k]['name'] for k in ids if k!='a-atmos']
    elif group=='audio' and 'a-atmos' in ids and 'ch-714' in ids:
        fused=stacked([label('Atmos',GOLD,54,'audio'),label('7.1.4',INK)])
        images=[fused]
    if len(images)==2 and group in ('audio','stack') and fused is None and (group=='stack' or all(a.width<=190 for a in images)):
        im=stacked(images)
    else:im=horizontal(images)
    url,gif=save_art(im,group,key)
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
for f in src['filters']:
    if f['groupId'] in ('platform','release-group','cn-brand','us-brand') and f['id']!='rg-fgt':
        item=copy.deepcopy(f);item['groupId']='platform'
        item['imageURL'],gif=save_art(art(f['id']),'platform',f['id'])
        rules['platform'].append((item,gif))
for g,axes,vals,variant,extra in specs:add(g,axes,vals,variant,extra)
# Secondary unsupported resolutions remain available as a sparse picture fallback
# only if no common picture field is recognized.
for k in ['r-960p','r-576p','r-540p','r-480p']:
    p='(?i)^'+look(k)+absent([x for axis in picture for x in axis])+absent(['r-960p','r-576p','r-540p','r-480p'][:['r-960p','r-576p','r-540p','r-480p'].index(k)])+r'[\s\S]*$'
    assert len(p.encode())<=4095
    re.compile(p)
    f=copy.deepcopy(by[k]);f.update(id='seven-picture-'+k,groupId='picture',pattern=p)
    f['imageURL'],gif=save_art(art(k),'picture',f['id'])
    rules['picture'].append((f,gif))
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
    previous=json.loads(out.read_text(encoding='utf-8'))
    assert previous['groups']==groups
    assert len(previous['filters'])==len(filters)==2109
    assert [{k:v for k,v in f.items() if k!='imageURL'} for f in previous['filters']]==[{k:v for k,v in f.items() if k!='imageURL'} for f in filters], 'Unexpected rule change'
    out.write_text(json.dumps(cfg,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    print(out,len(filters),out.stat().st_size)
print('Groups:',{g:len(rules[g]) for g in groupids},'tests passed:',len(cases))
