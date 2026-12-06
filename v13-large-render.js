// V13 enlarged / high-visibility dynamic assets. Run with the original design and glyph maps.
(function render(id,d,source,glyphs) {
  const palettes=[
    ["#41474f","#292e36","#191c22","#c9d0da","#98a2ab","#e6ebf2",1.90],
    ["#34495f","#243345","#171e29","#d3eaff","#7fa8c9","#e3f2ff",1.60],
    ["#294a47","#1b3434","#131e24","#c2f3e7","#5fb3a1","#dcfff6",1.35],
    ["#4b3b65","#2b223b","#161721","#e5d5ff","#a78bda","#e9ddff",1.15],
    ["#57432a","#30271b","#15171b","#ffebbb","#d4af5f","#ffe6ad",0.95]
  ];
  const old={platinum:["#62517c","#30273d","#161820","#f8e5ff","#b69ce5","#f9e8c4",1.15],gold:["#62503a","#332b23","#181a20","#fff0c7","#b88b48","#ffda91",0.95],silver:["#414f62","#293442","#151c26","#dce9ff","#778da9","#f0f5ff",1.60],graphite:["#41474f","#292e36","#191c22","#c9d0da","#6c7684","#e6ebf2",1.90]};
  const parts=id.split("-"), kind=parts[0], type=parts[1], last=parts.at(-1);
  let grade=null;
  if(kind==="pic" && /^pic-(8k|4k|1080|960|720|576|540|480|any)-(p7|p8|p5|dv|hdr10p|vivid|hdr10|hlg|hdr|sdr|any)(-dual)?$/.test(id)){
    const hi=/^(8k|4k)$/.test(type);
    grade=/-dual$|-p7$/.test(id)?(hi?4:3):/-(p5|p8|dv)$/.test(id)?(hi?3:2):/-(hdr10p|vivid|hdr10|hlg|hdr)$/.test(id)?(hi?2:1):({"8k":3,"4k":2,"1080":1,"960":1}[type]??0);
  } else if(kind==="aud"){
    const cg={714:4,514:3,512:2,71:2,61:1,51:1,20:0,10:0,any:0}[last]??0;
    grade=/^(dual|truehd|dtsx)$/.test(type)?4:/^(atmos|dtsma)$/.test(type)?Math.max(3,cg):/^(dtshd|pcm|flac)$/.test(type)?Math.max(2,cg):Math.max(cg,/^(ddp|dts|opus)$/.test(type)?1:0);
  } else if(kind==="codec"){
    grade=Math.max({vvc:4,av1:3,hevc:2,vp9:1,avc:0,any:0}[type]??0,last==="12"?4:last==="10"?(type==="any"?3:2):0);
  } else if(kind==="fps")grade=type==="120"?3:2;
  const [top,mid,bot,edge,shade,fg,dur]=grade===null?(old[d.tier]||old.graphite):palettes[grade];
  const nested=source.match(/<svg x="12"[\s\S]*?<\/svg>/)?.[0];
  if(!nested)throw Error("Missing original icon: "+id);
  const icon=nested.replace(/<svg x="12" y="17" width="46" height="46"/,'<svg x="9" y="14" width="64" height="64"');
  if(icon===nested)throw Error("Unexpected icon geometry: "+id);
  const defs=[...source.matchAll(/<defs>[\s\S]*?<\/defs>/g)].slice(1).map(x=>x[0]).join("");
  const width=c=>({I:8,J:13,L:14,M:20,W:22,T:16,F:15,E:15,":":7,".":7,"+":15,"-":11,"1":13," ":9}[c]||17);
  let pos=78,paths="";
  for(const c of d.label){if(c!==" "){if(!glyphs.glyph[c])throw Error("Missing glyph "+c+" in "+id);paths+='<path d="'+glyphs.glyph[c].d+'" transform="translate('+pos.toFixed(2)+' 68) scale(1.75 2.42)"/>';}pos+=width(c)*1.75+1.25;}
  const w=Math.ceil(pos+11), active=grade!==null||d.animated||d.tier==="gold"||d.tier==="platinum";
  const css=glyphs.css.replaceAll("2.2s","1.55s").replaceAll("translateY(-3px)","translateY(-4px)").replaceAll("scale(1.03)","scale(1.07)").replaceAll("scale(1.06)","scale(1.11)").replaceAll("rotate(-6deg)","rotate(-9deg)").replaceAll("rotate(6deg)","rotate(9deg)").replaceAll("scaleY(.72)","scaleY(.58)").replaceAll("translateX(1.1px)","translateX(1.8px)");
  const esc=x=>x.replaceAll("&","&amp;").replaceAll("<","&lt;");
  const band=Math.max(125,Math.min(190,Math.round(w*.31))), travel=w+band;
  const sweep=active?'<g clip-path="url(#v13clip)" pointer-events="none"><g transform="translate(-'+band+' 0)"><animateTransform attributeName="transform" type="translate" values="-'+band+' 0;'+travel+' 0;'+travel+' 0" keyTimes="0;.62;1" dur="'+dur+'s" repeatCount="indefinite"/><path d="M0 0H'+band+'L'+(band-49)+' 92H-49Z" fill="url(#v13shine)"/></g></g>':"";
  const motion=active?'<g transform="translate(41 46)"><g><animateTransform attributeName="transform" type="scale" values="1;1.065;1" dur="1.55s" repeatCount="indefinite"/><g transform="translate(-41 -46)">'+icon+'</g></g></g>':icon;
  return '<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="92" viewBox="0 0 '+w+' 92" preserveAspectRatio="xMidYMid meet"><title>'+esc(d.label)+'</title><defs><linearGradient id="v13bg" x1="0%" y1="0%" x2="0%" y2="100%"><stop stop-color="'+top+'"/><stop offset=".44" stop-color="'+mid+'"/><stop offset="1" stop-color="'+bot+'"/></linearGradient><linearGradient id="v13rim" x1="0%" y1="0%" x2="0%" y2="100%"><stop stop-color="'+edge+'"/><stop offset=".42" stop-color="'+shade+'"/><stop offset="1" stop-color="'+edge+'"/></linearGradient><linearGradient id="v13shine"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".35" stop-color="'+edge+'" stop-opacity=".13"/><stop offset=".50" stop-color="'+edge+'" stop-opacity="'+(grade===4?".66":grade===0?".43":".57")+'"/><stop offset=".65" stop-color="'+edge+'" stop-opacity=".13"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><clipPath id="v13clip"><rect x="3" y="3" width="'+(w-6)+'" height="86" rx="31"/></clipPath></defs>'+defs+'<style>'+css+'</style><rect x="1.8" y="1.8" width="'+(w-3.6)+'" height="88.4" rx="33" fill="url(#v13bg)" stroke="url(#v13rim)" stroke-width="'+(grade===4?3.6:3.0)+'"/><rect x="5" y="5" width="'+(w-10)+'" height="82" rx="29" fill="none" stroke="'+edge+'" stroke-opacity=".32" stroke-width="1.4"/><path d="M29 6H'+(w-29)+'" stroke="'+edge+'" stroke-opacity=".62" stroke-width="1.6" stroke-linecap="round"/>'+motion+'<g fill="'+fg+'" fill-rule="evenodd" stroke="'+fg+'" stroke-width=".23" stroke-linejoin="round">'+paths+'</g>'+sweep+'</svg>';
})
