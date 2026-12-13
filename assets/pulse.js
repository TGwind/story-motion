// All impulses are addressed by output frame, including random-access cover/board renders.
(() => {
  const sat=x=>Math.min(1,Math.max(0,x));
  window.beatState=({P,n,s})=>{
    const a=P.cues;
    if(!a?.length)return null;
    let lo=0,hi=a.length;
    while(lo<hi){const m=(lo+hi)>>1;if(a[m].frame<=n)lo=m+1;else hi=m}
    if(!lo)return null;
    const b=a[lo-1],age=(n-b.frame)/P.fps,next=a[lo];
    const incoming=next?(next.frame-n)/P.fps:Infinity;
    const cut=b.frame===s.first, down=b.accent||cut;
    const phase=(n-b.frame)/Math.max(1,(next?.frame??b.frame+P.fps*60/P.bpm)-b.frame);
    const gentle=P.audio?.music==='calm';
    const intensity=Math.min(1.35,Math.max(0,s.drive??P.drive??(gentle?.46:1)));
    const z=intensity*(.48+.52*b.strength);
    const hit=z*Math.exp(-age*(down?10:14));
    const wind=sat(1-incoming/.115)**2*(next?.accent?1:.35);
    return {gentle,index:lo-1,age,cut,down,phase,strength:b.strength,hit,wind,z};
  };
  window.beatCamera=({c,W,H,S,s,beat:b,t})=>{
    if(!b)return;
    const quiet=s.steady??(['route','bars','type','progress'].includes(s.visual)||s.fit==='contain');
    const [x,y]=s.pivot??[.5,.495];
    const sign=b.index%2?-1:1;
    const gain=quiet?.16:b.gentle?(b.down?.53:.12):1;
    const push=gain*(b.hit*(b.cut?.105:b.down?.078:.04)+.021*b.wind*b.z);
    const motion=quiet?0:Math.min(1,t*2.3)*Math.exp(-t*.56)*.038*b.z;
    c.translate(W*x,H*y);c.scale(1+push+motion,1+push+motion);
    if(!quiet&&!b.gentle){
      c.translate(sign*S*.012*b.hit, S*.009*b.hit*Math.sin(b.age*34));
      c.rotate(sign*.011*b.hit*(b.down?1:.3))
    }
    c.translate(-W*x,-H*y);
  };
  window.beatArt=({c,W,H,S,P,s,beat:b,accent,rnd,t,n,gradient})=>{
    if(!b||!b.z)return;
    const [px,py]=s.pivot||[.5,.495],x=W*px,y=H*py;
    const quiet=s.steady??(['route','bars','type','progress'].includes(s.visual)||s.fit==='contain');
    const color=s.flare||P.flare||accent, a=b.age;
    c.save();
    if(b.down&&a<.42&&!quiet&&!b.gentle){
      const f=sat(a/.42),fade=(1-f)**2*b.z;
      c.globalCompositeOperation='screen';
      const angle=(s.index%2===0?1:-1);
      c.globalAlpha=sat(.79*fade);
      for(let j=0;j<54;j++){
        const k=j+71*b.index,theta=6.283*(j+rnd(k)*.67)/54;
        const r=S*(.21+.46*rnd(k+5)+f*.61),len=S*(.034+.17*rnd(k+1))*(1-.62*f);
        c.save();c.translate(x,y);c.rotate(theta);
        c.fillStyle=gradient(r,0,r+len,0,['#ffffff00',j%3?color:'#f3ffff','#ffffff00']);
        const w=.9+2.7*rnd(k+23);c.fillRect(r,-w*.5,len,w);
        c.restore()
      }
      c.globalAlpha=sat(.33*fade);
      c.strokeStyle=color;c.lineWidth=S*.0023;
      c.beginPath();c.arc(x,y,S*(.13+.61*(1-(1-f)**2)),.5*angle,4.96+.5*angle);c.stroke();
      const g=c.createRadialGradient(x,y,S*.12,x,y,S*.85);
      g.addColorStop(0,"transparent");g.addColorStop(1,color);c.fillStyle=g;
      c.globalAlpha=.24*fade;c.fillRect(0,0,W,H);
    }
    if(b.cut&&s.index>0&&t<.24&&!quiet&&!b.gentle){
      // Oblique glints trail a cut. Keep glyphs outside the transform.
      const q=t/.24, dir=s.index%2===0?-1:1;
      c.globalCompositeOperation='screen';c.globalAlpha=.31*(1-q)*b.z;
      c.translate(W*(dir>0?(-.3+1.8*q):(1.3-1.8*q)),H*.5);c.transform(1,0,-.29*dir,1,0,0);
      c.fillStyle=gradient(-.22*W,0,.04*W,0,['#ffffff00',color,'#ffffff00']);
      c.fillRect(-.22*W,-H*.51,.26*W,H*1.02);
      c.fillStyle="#fffdde";c.fillRect(0,-H*.5,S*.004,H)
    }
    c.restore();
    // Short glows at the safe edges give even locked diagrams a rhythmic response.
    c.save();c.globalCompositeOperation='screen';
    c.globalAlpha=sat((quiet?.26:.34)*b.hit);
    for(const side of [0,W]){
      const r=S*.31;
      const g=c.createRadialGradient(side,y,0,side,y,r);
      g.addColorStop(0,color);g.addColorStop(1,'transparent');
      c.fillStyle=g;c.fillRect(side-r,y-r,r*2,r*2)
    }
    c.restore()
  };
})();
