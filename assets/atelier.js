// Material close-ups. The camera is already baked into the 3D frames.
(() => {
"use strict";
const layouts=new Map();
window.atelier=({c,W,H,S,P,s,n,t,accent,gradient,disk,ease,clamp,fitFont,serif,sans,scale})=>{
  const tall=W<H,v=W>H&&s.vertical!==false&&/^[\u3400-\u9fff]{1,5}$/.test(s.heading||'');
  const pad=.068*S, width=W*(tall?.775:.84), cx=tall?W*.467:W*.5;
  let row=layouts.get(s.index);
  if(!row){
    const title=s.heading&&(v?{size:Math.floor(S*(s.heading.length>4?.093:.112)),lines:[s.heading]}:
      fitFont(s.heading,S*(tall?.095:.083),S*.051,W*(tall?.78:W===H?.83:.41),serif));
    const sub=s.caption&&fitFont(s.caption,S*.052,S*.043,width,serif,true);
    const tag=s.chapter||s.kicker||'';
    const ch=tag&&fitFont(tag,S*.032,S*.026,W*(tall?.55:.31),sans);
    row={title,sub,ch,tag};layouts.set(s.index,row);
    window.layout.push({shot:s.index+1,lines:sub?.lines,subtitlePx:sub?.size,titlePx:title?.size,small:!!(sub&&sub.size<S*.046)});
  }
  const {title,sub,tag,ch}=row;
  c.save();
  c.fillStyle=v?gradient(0,0,W*.40,0,['#100e0deb','#100e0dba','#100e0d32','#100e0d00']):
    gradient(0,0,0,H*.38,['#0a0b0eef','#0a0b0e88','#0a0b0e00']);
  c.fillRect(0,0,W,H);
  const ink='#fff5df',mint='#99dec7';
  const glint=Math.max(0,...(P.events||[]).filter(e=>n>=e.frame&&n-e.frame<9).map(e=>(1-(n-e.frame)/9)**3*(e.weight??.5)));
  c.textAlign='left';c.textBaseline='middle';c.fillStyle=accent;
  const x=pad*1.22, y=tall?H*.098:S*.097;
  c.font='600 '+Math.round(S*.034)+'px Georgia,serif';
  const no=String(s.section??(s.index+1)).padStart(2,'0');
  c.fillText(no,x,y);const space=c.measureText(no).width;
  const end=x+space+.093*S;
  c.fillRect(x+space+.018*S,y,.057*S,1.65);
  if(ch){c.font=ch.font;c.fillText(tag,end,y)}
  if(title){
    const first=s.index===0||(s.section!==undefined&&s.section===P.shots[s.index-1].section&&s.heading===P.shots[s.index-1].heading);
    const a=first?1:ease(.1+t*4.6);
    c.save();c.shadowColor='#100c05c4';c.shadowBlur=6*scale;c.shadowOffsetY=3*scale;
    c.fillStyle=s.titleColor||ink;c.textAlign='center';
    if(v){
      const h=title.size,cy=H*.454,tx=x+.073*S;
      c.font='700 '+h+'px '+serif;
      const gap=1.095*h,sy=cy-gap*(s.heading.length-1)/2;
      for(let i=0;i<s.heading.length;i++){
        const k=first?1:ease(.11+t*5.8-i*.145);
        c.globalAlpha=.25+.75*k;
        c.filter=k<.98?'blur('+((1-k)*4*scale)+'px)':'none';
        c.fillText(s.heading[i],tx,sy+gap*i+S*.019*(1-k));
      }
      c.filter='none';c.globalAlpha=1;c.shadowBlur=c.shadowOffsetY=0;
      const seal=s.seal??P.seal;
      if(seal&&Array.from(seal).length<=2){
        const sy2=sy+gap*(s.heading.length-1)+S*.087,w=S*.043;
        c.translate(tx,sy2);c.rotate(-.049);
        c.lineWidth=2.5;c.strokeStyle='#ef643d';c.fillStyle='#ff8253';c.font='700 '+Math.floor(w*.82)+'px '+serif;
        c.strokeRect(-w*.54,0,w*1.08,w*seal.length);
        for(let i=0;i<seal.length;i++)c.fillText(seal[i],0,(i+.505)*w);
      }
    }else{
      c.globalAlpha=.5+.5*a;c.font=title.font;c.textAlign='left';
      c.fillText(s.heading,x,y+S*(.11+.022*(1-a)));
    }
    c.restore();
  }
  const y0=tall?H*.785:H*.87, gap=(sub?.size||0)*1.31;
  const top=y0-(sub?sub.lines.length-1:0)*gap*.68;
  const dark=top-S*.13;
  c.fillStyle=gradient(0,dark,0,y0+S*.088,['#09090800','#09090860','#090908c8','#090908ef']);
  c.fillRect(0,dark,W,H-dark);
  if(sub){
    c.font=sub.font;c.textAlign='left';c.lineJoin='round';
    c.lineWidth=sub.size*.056;c.strokeStyle='#100f0dce';
    c.shadowColor='#000d';c.shadowBlur=5*scale;c.shadowOffsetY=scale*2;
    const pos=s.focus?s.caption.indexOf(s.focus):-1;let start=0;
    for(let i=0;i<sub.lines.length;i++){
      const line=sub.lines[i],left=cx-c.measureText(line).width/2,base=top+i*gap;
      c.strokeText(line,left,base);c.fillStyle=ink;c.fillText(line,left,base);
      if(pos>=0){
        const a=clamp(pos-start,0,line.length),b=clamp(pos+s.focus.length-start,0,line.length);
        if(b>a){
          c.save();c.fillStyle=accent;c.shadowBlur=0;c.shadowOffsetY=0;
          c.fillText(line.slice(a,b),left+c.measureText(line.slice(0,a)).width,base);c.restore()
        }
      }
      start+=line.length+(s.caption.includes('\n')?1:0);
    }
    c.shadowBlur=c.shadowOffsetY=0;
  }
  if(P.progress!==false){
    const left=x,right=tall?W*.83:W-x,L=right-left,Y=tall?.854*H:.951*H;
    const step=at=>left+L*at/Math.max(1,P.frames-1);
    c.fillStyle='#eadaba68';c.fillRect(left,Y,L,1.8);
    c.fillStyle=mint;c.fillRect(left,Y,step(n)-left,2.5);
    let prev=-Infinity;
    for(const shot of P.shots){
      if(shot.index&&shot.section!==undefined&&shot.section===P.shots[shot.index-1].section)continue;
      const loc=step(shot.first);
      if(loc-prev<S*.022||right-loc<S*.01)continue;
      prev=loc;
      disk(loc,Y,S*.006,shot.first<=n?mint:'#e5cfa4');
      if(shot.index===s.index||(s.section!=null&&s.section===shot.section))disk(loc,Y,S*.003,'#173830');
    }
    disk(step(n),Y,S*(.005+.004*glint),ink);
  }
  c.restore();
};
})();
