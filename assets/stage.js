// Canvas uses design pixels at all render scales. scene.js can override individual shots.
(() => {
"use strict";
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)), ease=x=>1-(1-clamp(x))**3;
const rnd=n=>{const v=Math.sin(n*13.742+42.91)*43758.5453;return v-Math.floor(v)};
let W,H,S,P,c,canvas,scale;
const media=new Map(), layouts=new Map();
window.layout=[];
const sans='"PingFang SC","Hiragino Sans GB","Noto Sans CJK SC",sans-serif';
const serif='"Songti SC","STSong","Noto Serif CJK SC",serif';
function gradient(x,y,u,v,colors){
  const g=c.createLinearGradient(x,y,u,v);colors.forEach((s,i)=>g.addColorStop(i/(colors.length-1),s));return g;
}
function glow(x,y,r,color){
  const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,color);g.addColorStop(1,'transparent');
  c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r);
}
function disk(x,y,r,color){c.fillStyle=color;c.beginPath();c.arc(x,y,r,0,7);c.fill()}
function load(s){
  const el=document.createElement(s.isVideo?'video':'img');
  media.set(s.index,el);
  if(s.isVideo){el.preload='auto';el.muted=true}
  return new Promise((ok,no)=>{
    const timer=setTimeout(()=>no(Error('媒体解码超时 '+s.file)),20000);
    el[s.isVideo?'onloadeddata':'onload']=()=>{
      clearTimeout(timer);
      if(s.isVideo && (s.in||0)+s.end-s.start>el.duration+.001)no(Error('片段长度超过素材 '+s.file));
      else ok();
    };
    el.onerror=()=>{clearTimeout(timer);no(Error('无法解码 '+s.file))};el.src=s.src
  });
}
window.boot=async (p,w,h,k)=>{
  W=w;H=h;P=p;S=Math.min(W,H);scale=k;
  canvas=document.querySelector('canvas');canvas.width=Math.round(W*k);canvas.height=Math.round(H*k);
  c=canvas.getContext('2d',{alpha:false,willReadFrequently:true});c.imageSmoothingQuality='high';
  for(const s of p.shots)if(s.visual==='media'&&s.src)await load(s);
  await document.fonts.ready;
};
async function shotMedia(s,t,u){
  const el=media.get(s.index);
  if(s.isVideo){
    const target=(s.in||0)+t;
    if(Math.abs(el.currentTime-target)>.0001)await new Promise((ok,no)=>{
      const timer=setTimeout(()=>no(Error('视频定位失败')),10000);
      el.onseeked=()=>{clearTimeout(timer);ok()};el.currentTime=target;
    })
  }
  const [w,h]=s.isVideo?[el.videoWidth,el.videoHeight]:[el.naturalWidth,el.naturalHeight];
  const fit=s.fit==="contain"?Math.min:Math.max, z=fit(W/w,H/h)*(1+(s.zoom??(s.isVideo?0:.055))*u);
  const [x,y]=s.anchor||[.5,.5];c.drawImage(el,(W-w*z)*x,(H-h*z)*y,w*z,h*z);
}
function label(text,x,y,px,align="center",color="#fff8e7",limit=W*.8){
  c.font='600 '+px+'px '+sans;c.textAlign=align;c.textBaseline='middle';c.fillStyle=color;
  if(c.measureText(text).width>limit)throw Error("图解标签太宽 "+text);
  c.fillText(text,x,y)
}
function graph({s,u,t,accent}){
  if(s.visual==='bars'){
    const n=s.values.length, top=H*.34, step=H*.32/n;
    const max=s.scaleMax??Math.max(1,...s.values.map(v=>v[1])),fs=Math.min(S*.044,step*.55);
    s.values.forEach(([name,v],i)=>{
      const y=top+step*(i+.4),len=W*.43*v/max*ease((u-.06*i)*1.9);
      label(name,.29*W,y,fs,'right','#e2f1f1',.22*W);
      c.fillStyle=i===(s.emphasis??0)?accent:'#7f9db4';c.fillRect(.32*W,y-step*.22,len,step*.44);
      label(v+(s.unit||""),.34*W+len,y,fs*.95,'left','#fff4d6',.135*W);
    });
  }else if(s.visual==='route'){
    const pts=s.points.map(([x,y,name])=>[W*(.17+x*.66),H*(.36+y*.26),name]);
    c.beginPath();pts.forEach(([x,y])=>c.lineTo(x,y));c.lineWidth=5;c.strokeStyle='#79929b60';c.stroke();
    const progress=clamp(u*1.28)*(pts.length-1);
    for(let i=0;i<pts.length;i++){
      const [x,y,name]=pts[i],on=progress>=i;
      if(i&&progress>i-1){
        const [px,py]=pts[i-1],z=clamp(progress-i+1);
        c.beginPath();c.moveTo(px,py);c.lineTo(px+(x-px)*z,py+(y-py)*z);c.strokeStyle=accent;c.stroke();
      }
      disk(x,y,on?12:7,on?accent:'#a0bbbd');
      if(name)label(name,x,y-S*.05,S*.034,'center',on?'#fff':'#9fbbca',.28*W);
    }
  }else if(s.visual==='type'){
    const r=S*(.19+.09*ease(u*1.6));c.strokeStyle=accent;c.lineWidth=2;
    for(let i=0;i<48;i++){
      const a=i*Math.PI/24+t*.07, b=r+(i%6===0?28:9);
      c.beginPath();c.moveTo(.5*W+r*Math.cos(a),.48*H+r*Math.sin(a));
      c.lineTo(.5*W+b*Math.cos(a),.48*H+b*Math.sin(a));c.stroke()
    }
  }else return false;
  return true;
}
function split(text,limit){
  if(text.includes('\n'))return text.split('\n');
  if(c.measureText(text).width<=limit)return [text];
  const letters=Array.from(text);let best=Infinity,lines=[];
  for(let i=1;i<letters.length;i++){
    const a=letters.slice(0,i).join(''),b=letters.slice(i).join(''),w=c.measureText(a).width,v=c.measureText(b).width;
    if(w>limit||v>limit||/^[，。！？：、,.!?]/.test(b)||/[《“（]$/.test(a))continue;
    const score=Math.abs(w-v)-(/[，。！？、, ]$/.test(a)?limit*.4:0);
    if(score<best){lines=[a,b];best=score}
  }
  return lines
}
function fitFont(str,base,min,limit,font,wrap=false){
  for(let size=Math.round(base);size>=min;size-=2){
    c.font='700 '+size+'px '+font;
    const lines=wrap?split(str,limit):[str];
    if(lines.length&&lines.length<=2&&lines.every(l=>l&&c.measureText(l).width<=limit))return {lines,size,font:c.font}
  }
  throw Error('文字过长，请拆镜或精简：'+str)
}
function overlay({s,t,u,accent,beat}){
  const tall=W<H,x=W*(tall?.467:.5),lim=W*(tall?.78:.85);
  let plan=layouts.get(s.index);
  if(!plan){
    const title=s.heading&&fitFont(s.heading,s.visual==='type'?S*.11:S*(tall?.092:.08),S*.05,lim,serif);
    const sub=s.caption&&fitFont(s.caption,S*(tall?.06:.056),S*.041,lim,sans,true);
    const tag=s.kicker&&fitFont(s.kicker,S*.031,S*.025,lim,sans);
    plan={title,tag,sub};layouts.set(s.index,plan);
    window.layout.push({shot:s.index+1,lines:sub?.lines,subtitlePx:sub?.size,titlePx:title?.size,small:!!(sub&&sub.size<S*.046)})
  }
  const {title,tag,sub}=plan,headline=s.visual==='type'?H*.48:H*(tall?.195:.168);
  c.textBaseline='middle';c.textAlign='center';
  c.shadowColor='#00111ae0';c.shadowBlur=10*scale;c.shadowOffsetY=2*scale;
  if(title||tag){
    c.save();
    const z=beat?(beat.cut?.065:beat.down?.036:.012)*beat.hit:0;
    c.translate(x,headline);c.scale(1+z,1+z);c.translate(-x,-headline);
    const yy=headline+S*.014*(1-ease(t*4));
    if(tag){c.fillStyle=accent;c.font=tag.font;c.fillText(s.kicker,x,yy-(title?title.size*.95:0))}
    if(title){c.fillStyle=s.titleColor||'#fff5d8';c.font=title.font;c.fillText(s.heading,x,yy)}
    c.restore()
  }
  if(!sub)return;
  const y=H*(tall?.785:H===W?.85:.885),gap=sub.size*1.32,top=y-(sub.lines.length-1)*gap*.5;
  c.shadowBlur=0;c.shadowOffsetY=0;
  c.fillStyle=gradient(0,top-sub.size*1.6,0,y+gap*1.3,['#010c1600','#010c16ad','#010c16b5']);
  c.fillRect(0,top-sub.size*1.6,W,H-top+sub.size*1.6);
  c.font=sub.font;c.textAlign='left';c.lineJoin='round';c.lineWidth=sub.size*.097;c.strokeStyle='#02101ee6';
  const pos=s.focus?s.caption.indexOf(s.focus):-1;let start=0;
  for(let i=0;i<sub.lines.length;i++){
    const line=sub.lines[i],left=x-c.measureText(line).width/2,base=top+gap*i;
    c.strokeText(line,left,base);c.fillStyle='#fffaf0';c.fillText(line,left,base);
    if(pos>=0){
      const a=clamp(pos-start,0,line.length), b=clamp(pos+s.focus.length-start,0,line.length);
      if(b>a){
        const key=line.slice(a,b),lx=left+c.measureText(line.slice(0,a)).width;
        c.save();c.fillStyle=accent;
        if(beat){c.shadowColor=accent;c.shadowBlur=scale*beat.hit*12}
        c.fillText(key,lx,base);
        if(beat&&beat.hit>.08){
          c.globalAlpha=Math.min(1,beat.hit*.95);
          c.fillRect(lx,base+sub.size*.61,c.measureText(key).width*(1-.4*beat.hit),sub.size*.048)
        }
        c.restore()
      }
    }
    start+=line.length+(s.caption.includes('\n')?1:0)
  }
}
const pics=new Map();
async function plate(key,num){
  const spec=P.frameSets?.[key],idx=Math.round(num),id=key+'-'+idx;
  if(!spec||idx<1||idx>spec.count)throw Error('找不到画面 '+id);
  if(pics.has(id)){const el=pics.get(id);pics.delete(id);pics.set(id,el);return el}
  const el=new Image();el.src=spec.url+idx;
  await el.decode();
  pics.set(id,el);if(pics.size>15)pics.delete(pics.keys().next().value);
  return el;
}
window.paint=async(n,q)=>{
  const s=P.shots.find(s=>n>=s.first&&n<=s.last),T=n/P.fps,t=T-s.start,u=(n-s.first)/Math.max(1,s.last-s.first);
  const accent=s.accent||P.accent||'#ffd376',args={c,W,H,S,P,s,T,t,u,n,accent,gradient,glow,disk,ease,rnd,clamp,label};
  args.beat=window.beatState(args);args.plate=plate;
  c.setTransform(scale,0,0,scale,0,0);c.save();
  c.fillStyle=gradient(0,0,0,H,P.bg||['#173449','#08111e']);c.fillRect(0,0,W,H);
  c.save();
  if(s.visual!=='sequence'&&P.style!=='atelier')window.beatCamera(args);
  if(s.visual==='sequence'){
    const img=new Image();
    img.src=s.src+n;
    try{await img.decode()}catch(e){throw Error('PNG 解码失败，项目帧 '+n)}
    if(img.naturalWidth*H!==img.naturalHeight*W)throw Error('帧序列比例不符，请重新构图：'+n);
    c.drawImage(img,0,0,W,H);
  }
  else if(s.visual==='media')await shotMedia(s,t,u);
  else if(!graph(args) && !(window.drawScene && await window.drawScene(args)))throw Error('未实现镜头 '+s.visual);
  c.restore();
  if(P.style==='atelier')window.atelier({...args,fitFont,serif,sans,scale});
  else if(P.style==='explain')window.explain({...args,fitFont,serif,sans,scale});
  else {window.beatArt(args);overlay(args)}
  c.restore();
  return canvas.toDataURL('image/jpeg',q).split(',')[1]
};
})();
