import fs from 'node:fs';
import path from 'node:path';
const root=process.cwd(), v5root=process.argv[2]||'v5-base', prev=JSON.parse(fs.readFileSync('v13-base.json','utf8')), old5=JSON.parse(fs.readFileSync(path.join(v5root,'badges.json'),'utf8')), mapping=JSON.parse(fs.readFileSync('mapping.json','utf8'));
const oldAssets=new Map(old5.filters.map(f=>[f.id,f.imageURL.split('/').pop()]));
function parts(p){if(!p.startsWith("(?i)^")||!p.endsWith("[\\s\\S]*$"))throw Error("Unexpected pattern "+p.slice(0,60));let s=p.slice(5,-8),a=[],start=0,d=0,cl=false;for(let i=0;i<s.length;i++){let c=s[i];if(c==="\\"){i++;continue}if(c==="[")cl=true;if(c==="]")cl=false;if(cl)continue;if(c==="(")d++;if(c===")"&&--d===0){a.push(s.slice(start,i+1));start=i+1}}if(start!==s.length||d!==0)throw Error("parse failure "+s.slice(0,50));return a}
const wrap=a=>"(?i)^"+a.join("")+"[\\s\\S]*$", altNeg=a=>a.length?"(?!(?:"+a.join("|")+"))":"";
let pic=[],source=[],audio=[],language=[],subs=[],details=[],stack=[],platform=[];
for(const f0 of prev.filters){let f={...f0};
 if(f.groupId==="picture"){
  if(/^pic-any-any-(iso|remux|uhdbd|bluray|webdl|webrip|bdrip|hdtv|hdrip|dvdrip)$/.test(f.id)){f.pattern=wrap(parts(f.pattern).slice(2));f.groupId="source";source.push(f)}
  else if(/^pic-(8k|4k|1080|960|720|576|540|480|any)-(p7|p8|p5|dv|hdr10p|vivid|hdr10|hlg|hdr|sdr|any)(-dual)?$/.test(f.id)){f.pattern=wrap(parts(f.pattern).filter(x=>!(x.startsWith("(?!")&&x.includes("remux|rmx")&&x.includes("web["))));pic.push(f)}
 }else if(f.groupId==="audio")audio.push(f);
 else if(f.groupId==="language"&&f.id.startsWith("lang-"))language.push(f);
 else if(f.groupId==="spare"&&f.id.startsWith("sub-")){f.pattern=wrap(parts(f.pattern).slice(1));subs.push(f)}
 else if(f.groupId==="details")details.push(f);
 else if(f.groupId==="stack"&&/^(br-|s-highbit|fps-|m-hfr)/.test(f.id))stack.push(f);
 else if(f.groupId==="platform"){f.groupId="stack";platform.push(f)}
}
let prior=[];for(const f of language){let p=parts(f.pattern).at(-1);f.pattern=wrap([altNeg(prior),p]);prior.push(p)}
const stackOrder=["fps-120","fps-60","m-hfr","br-uhigh","s-highbit","br-mid","br-low"];stack.sort((a,b)=>stackOrder.indexOf(a.id)-stackOrder.indexOf(b.id));prior=[];
for(const f of stack){let p=parts(f.pattern).at(-1);f.pattern=wrap([altNeg(prior),p]);prior.push(p)}
for(const f of platform)f.pattern=wrap([altNeg(prior),...parts(f.pattern)]);
const groups=[["picture","01 Picture 画质"],["source","02 Source 片源"],["audio","03 Audio 音频"],["details","04 Details 编码与细节"],["language","05 Audio language 配音"],["spare","06 Subtitle 字幕"],["stack","07 FPS / Bitrate / Platform 帧率码率与平台"]].map(([id,name])=>({id,name,color:"#00000000",borderColor:"#00000000",isExpanded:true}));
const filters=[...pic,...source,...audio,...details,...language,...subs,...stack,...platform];
const compiled=filters.map(f=>[f,new RegExp(f.pattern.replace(/^\(\?i\)/,""),"i")]);
const cases=[["4K HDR10 WEB-DL DTS-HD MA 5.1 HEVC",["pic-4k-hdr10","pic-any-any-webdl","aud-dtsma-51","codec-hevc-any"]],["4K DV REMUX DTS-HD MA 5.1 HEVC",["pic-4k-dv","pic-any-any-remux","aud-dtsma-51","codec-hevc-any"]],["4K DV P8 ATMOS REMUX HEVC 10BIT 7.1",["pic-4k-p8-dual","pic-any-any-remux","aud-dual-71","codec-hevc-10"]],["4K HDR10+ HDR10 WEB-DL AAC 2.0 AV1",["pic-4k-hdr10p","pic-any-any-webdl","aud-aac-20","codec-av1-any"]],["1080p WEB-DL AVC AAC 2.0 国语 简中",["pic-1080-any","pic-any-any-webdl","aud-aac-20","codec-avc-any","lang-cn","sub-cn"]],["HEVC",["codec-hevc-any"]],["HDR10",["pic-any-hdr10"]],["4K",["pic-4k-any"]],["DTS-HD MA",["aud-dtsma-any"]],["4K Atmos false HEVC",["pic-4k-any","codec-hevc-any"]],["Netflix 4K HDR10 WEB-DL HEVC 60fps",["pic-4k-hdr10","pic-any-any-webdl","codec-hevc-any","fps-60"]],["nothing",[]]];
const tests=cases.map(([input,expected])=>{let actual=compiled.filter(([f,r])=>r.test(input)).map(([f])=>f.id);return {input,expected,actual,pass:JSON.stringify([...actual].sort())===JSON.stringify([...expected].sort())}});
if(tests.some(t=>!t.pass))throw Error(JSON.stringify(tests.filter(t=>!t.pass)));
function iconFor(f){if(mapping[f.id])return mapping[f.id];if(f.groupId==="picture"){let m=f.id.match(/^pic-([^-]+)-([^-]+)/);if(!m)return null;let v=m[2],map={p7:"dvp7",p8:"dvp8",p5:"dvp5",dv:"v-dv",hdr10p:"v-hdr10p",vivid:"v-hdrvivid",hdr10:"v-hdr10",hlg:"v-hlg",hdr:"v-hdr",sdr:"v-sdr"};return map[v]||mapping["pic-"+m[1]+"-any"]}if(f.groupId==="audio"){let m=f.id.match(/^aud-([^-]+)-/);return m&&(mapping["aud-"+m[1]+"-any"]||mapping["aud-any-"+f.id.split("-").at(-1)])}if(f.groupId==="details"){let m=f.id.match(/^codec-([^-]+)-/);return m&&mapping["codec-"+m[1]+"-any"]}if(f.id==="sub-cn-eng-combo"||f.id==="sub-chs-cht")return "sub-en";return null}
function level(f){if(f.groupId==="picture"&&f.id.endsWith("-dual"))return 3;if(f.groupId==="picture"&&/-(p[578]|dv|hdr10p|hdr10|vivid|hlg|hdr)$/.test(f.id))return 2;if(f.groupId==="audio"&&/^aud-(atmos|truehd|dtsx|dtsma)-/.test(f.id))return 2;if(f.groupId==="source"&&/-(iso|remux|uhdbd)$/.test(f.id))return 2;return ["picture","audio","source"].includes(f.groupId)?1:0}
const esc=s=>String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
const report={rules:filters.length,groups:groups.length,reusedOriginalIcons:0,newAssets:0,animated:0,tests:tests.length};
function render(f,animated){
 const base=fs.readFileSync(path.join(v5root,'signature',oldAssets.get(f.id)),'utf8');
 const view=base.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/);if(!view)throw Error('missing dimensions '+f.id);
 const w=Math.ceil(+view[1]),h=+view[2],lv=level(f);
 const pal=lv===3?["#70502a","#352a21","#161215","#fff0b9","#bd873b","#f4c977"]:lv===2?["#50483d","#292a30","#161a22","#ffe5ae","#a18453","#edce95"]:lv===1?["#43556a","#273340","#151e2a","#eff6ff","#758ba0","#bfcede"]:["#414a53","#252d35","#161c23","#edf3fa","#667480","#aebbc8"];
 const [top,mid,bot,ink,border,light]=pal;
 let content=base.match(/<g fill="[^"]+" stroke="[^"]+" stroke-width="\.15" stroke-linejoin="round" fill-rule="evenodd">[\s\S]*?<\/g>/)?.[0];
 if(!content)throw Error('missing outlined label '+f.id);
 content=content.replace(/^<g fill="[^"]+" stroke="[^"]+"/,'<g fill="'+ink+'" stroke="'+ink+'"');
 let orig=iconFor(f),icon='';
 if(orig){
  let raw=fs.readFileSync(path.join('icon-only',orig+'.svg'),'utf8');
  raw=animated?raw.replace(/2\.2s/g,'1.65s'):raw.replace(/<style\b[^>]*>[\s\S]*?<\/style>/g,'').replace(/<animate(?:Transform|Motion)?\b[^>]*(?:\/>|>[\s\S]*?<\/animate(?:Transform|Motion)?>)/g,'');
  icon=raw.replace(/^<svg\b/,'<svg x="3" y="5" ').replace(/width="132" height="96"/,'width="65" height="70"');
 }else{
  icon=base.match(/<g transform="translate\(20 20\) scale\(1\.08\)">[\s\S]*?<\/g>(?=<g fill=)/)?.[0]||'';
 }
 const active=animated&&(lv>=2||(/^(pic-|aud-|codec-)/.test(f.id)&&!mapping[f.id]));
 let shine=active?'<g clip-path="url(#clip)"><g transform="translate(-95 0)"><animateTransform attributeName="transform" type="translate" values="-95 0;'+(w+95)+' 0;'+(w+95)+' 0" keyTimes="0;.40;1" dur="'+(lv===3?'1.8':'2.2')+'s" repeatCount="indefinite"/><path d="M0 0H62L10 '+h+'H-52Z" fill="url(#shine)"/></g></g>':'';
 if(animated){report.newAssets++;if(orig)report.reusedOriginalIcons++;if(active)report.animated++}
 return '<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'" preserveAspectRatio="xMidYMid meet"><title>'+esc(f.name)+'</title><defs><linearGradient id="bg" x2="0" y2="1"><stop stop-color="'+top+'"/><stop offset=".42" stop-color="'+mid+'"/><stop offset="1" stop-color="'+bot+'"/></linearGradient><linearGradient id="rim" x2="0" y2="1"><stop stop-color="'+light+'"/><stop offset=".48" stop-color="'+border+'"/><stop offset="1" stop-color="'+light+'"/></linearGradient><linearGradient id="glass" x2="0" y2="1"><stop stop-color="#fff" stop-opacity=".22"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><linearGradient id="shine"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff3d5" stop-opacity=".32"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><clipPath id="clip"><rect x="3.5" y="3.5" width="'+(w-7)+'" height="'+(h-7)+'" rx="32"/></clipPath></defs><rect x="2" y="2" width="'+(w-4)+'" height="'+(h-4)+'" rx="33" fill="url(#bg)" stroke="url(#rim)" stroke-width="'+(lv===3?3:2.3)+'"/><rect x="5" y="5" width="'+(w-10)+'" height="'+(h-10)+'" rx="30" fill="none" stroke="'+light+'" stroke-opacity=".22"/><path d="M34 6H'+(w-34)+'Q'+(w-7)+' 6 '+(w-6)+' 35H6Q7 6 34 6Z" fill="url(#glass)"/>'+icon+content+shine+'</svg>';
}
const url='https://raw.githubusercontent.com/MaddestAlistar/liangyou-appletv-badges/fusion-icon/';
const dyn=[],stat=[];for(const dir of ['v13/dynamic','v13/static'])fs.mkdirSync(dir,{recursive:true});
for(const f of filters){
 if(f.id.startsWith('release-')){dyn.push({...f});stat.push({...f,imageURL:f.imageURL.replace('/signature/','/signature-static/')});continue}
 const d='v13/dynamic/'+f.id+'.svg',s='v13/static/'+f.id+'.svg';
 fs.writeFileSync(d,render(f,true));fs.writeFileSync(s,render(f,false));dyn.push({...f,imageURL:url+d});stat.push({...f,imageURL:url+s});
}
const out=(p,x)=>fs.writeFileSync(p,JSON.stringify(x,null,2)+'\n');out('badges.json',{filters:dyn,groups});out('badges-static.json',{filters:stat,groups});out('v13/tests.json',tests);out('v13/build-report.json',report);
console.log(JSON.stringify(report));