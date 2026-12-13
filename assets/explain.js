// An anchored caption and its supporting evidence share a safe area. No camera transforms.
(()=>{
 const cache=new Map();
 window.explain=({W,H,S,P,c,s,n,t,ease,gradient,fitFont,serif,sans,scale})=>{
   const tall=H>W,l=tall?.076*W:.061*W,lim=(tall?.77:.87)*W;
   const posY=tall?.115*H:.076*H;
   const mid=s.center===true,x=mid?W*.5:l;
   let a=cache.get(s.index);
   if(!a){
     let sub=s.caption&&fitFont(s.caption,S*(tall?.062:.068),S*.046,lim,serif,true);
     let tag=(s.lead||s.heading||'');
     let lead=tag&&fitFont(tag,S*.034,S*.027,lim,serif);
     let source=s.source&&fitFont(s.source,S*.026,S*.022,lim,sans);
     a={sub,lead,source,tag};cache.set(s.index,a);
     window.layout.push({shot:s.index+1,lines:sub?.lines,subtitlePx:sub?.size,titlePx:lead?.size,small:!!(sub&&sub.size<S*.049)});
   }
   const {sub,lead,source,tag}=a;
   const y=posY+(lead?.074*S:0),pad=sub?sub.size*(sub.lines.length-.5)*1.26:0;
   c.save();c.textAlign=mid?'center':'left';c.textBaseline='middle';
   if(lead||sub){
      const edge=y+pad+.145*S;
      c.fillStyle=gradient(0,0,0,edge,['#050d15e6','#070e17be','#0c111574','#0e141800']);
      c.fillRect(0,0,W,edge)
   }
   const dark='#020708cf',ivory='#fff6e3',gold=s.exception?'#ff8968':(s.accent||P.accent||'#ffcb65');
   c.shadowColor=dark;c.shadowOffsetY=3*scale;c.shadowBlur=8*scale;
   if(lead){
     c.font=lead.font;c.fillStyle='#efc68d';
     c.fillText(tag,x,posY)
   }
   if(sub){
     c.textAlign='left';c.font=sub.font;
     const f=s.focus?s.caption.indexOf(s.focus):-1;
     let offset=0;
     for(const [i,line] of sub.lines.entries()){
       const left=mid?x-c.measureText(line).width/2:x,base=y+i*sub.size*1.26;
       const k=ease((t+.046-i*.045)/.22);
       c.save();c.globalAlpha=.40+.60*k;
       c.fillStyle=ivory;c.fillText(line,left,base);
       if(f>=0){
         const u=Math.max(f-offset,0),v=Math.min(f+s.focus.length-offset,line.length);
         if(v>u){
           const tx=left+c.measureText(line.slice(0,u)).width, key=line.slice(u,v);
           c.fillStyle=gold;c.fillText(key,tx,base);
           c.shadowBlur=0;c.shadowOffsetY=0;c.globalAlpha=.87;
           c.fillRect(tx,base+sub.size*.641,c.measureText(key).width*ease((t-.04)/.33),Math.max(2,sub.size*.038))
         }
       }
       c.restore();offset+=line.length+(s.caption.includes('\n')?1:0);
     }
   }
   if(source){
     let sy=H*(tall?.805:.932);
     c.fillStyle=gradient(0,sy-S*.083,0,sy+S*.078,['#03101900','#040b13ab','#040b1398']);
     c.fillRect(0,sy-S*.083,W,H-sy+S*.083);
     c.font=source.font;c.textAlign=mid?'center':'left';c.fillStyle='#e5dcca';c.fillText(s.source,x,sy)
   }
   c.restore();
 }
})();
