// A room with three planes, animated actors and a light reveal. Replace for a new story.
window.drawScene=({c,W,H,S,T,s,u,t,beat,glow,gradient,disk,clamp,ease,rnd})=>{
  const scene=s.visual, hit=beat?.hit||0, localBeat=beat?Math.round((t-beat.age)*1.5):0;
  const flare=1+.19*hit;
  if(!['coin','brothers','straw','wick','reveal'].includes(scene))return false;
  const wide=W>H, floor=H*(wide?.77:.68),cx=W*(wide?.5:.47), light=scene==='reveal'?ease(t*.95):0;
  const size=Math.min(H*.49,W*.61);
  const spread=wide?size*.73:W*.255;
  if(scene==='brothers' && wide && (localBeat===1||localBeat===2)){
    const dx=localBeat===1?-spread:spread;
    c.translate(cx,H*.52);c.scale(1.75,1.75);c.translate(-cx-dx,-floor+size*.58)
  }
  if(scene==='reveal'){
    const z=1+.23*(1-ease(u*.84))+.016*Math.sin(u*3.14);
    c.translate(cx,floor-size*.4);c.scale(z,z);c.translate(-cx,-floor+size*.4);
  }
  if(scene==='straw'){
    const z=1+(wide?.33:.10)*ease(t*2.3);
    c.translate(cx,floor);c.scale(z,z);c.translate(-cx,-floor);
  }
  c.fillStyle=gradient(0,0,0,H,['#100f1c','#45272a','#1c101b']);c.fillRect(0,0,W,H);
  glow(cx,floor-size*.55,S*.92,'#ba573778');
  for(let i=-4;i<=4;i++){
    const x=cx+i*S*.235;
    c.fillStyle='#0d0b1670';c.fillRect(x-S*.109,0,S*.218,floor);
    c.strokeStyle='#df9e563d';c.lineWidth=2;c.strokeRect(x-S*.087,H*.065,S*.174,floor*.82);
    for(let j=0;j<6;j++){c.strokeRect(x-S*.087,H*.065+j*floor*.032,S*.174,floor*.032)}
    c.beginPath();c.moveTo(x-S*.11,floor);c.lineTo(cx+(x-cx)*1.55-S*.14,H);c.stroke()
  }
  c.fillStyle='#00000045';c.fillRect(0,floor,W,H-floor);
  c.fillStyle='#f6aa5f69';c.fillRect(0,floor,W,3);
  function coin(x,y,r){
    c.save();c.translate(x,y);c.rotate(.3*u-.1);
    glow(0,0,2*r,'#d3893655');disk(0,0,r,'#8f4e23');disk(0,-r*.05,r,'#f3ca71');
    disk(0,-r*.05,r*.91,'#a95921');disk(0,-r*.05,r*.86,'#dba246');
    c.fillStyle='#774220';c.fillRect(-.27*r,-.32*r,.54*r,.54*r);c.fillStyle='#2c1820';c.fillRect(-.22*r,-.27*r,.44*r,.44*r);
    c.font='bold '+r*.39+'px "Songti SC",serif';c.textAlign='center';c.textBaseline='middle';c.fillStyle='#7a3c1a';
    ['通','宝','壹','文'].forEach((v,i)=>c.fillText(v,r*[0,0,-.56,.56][i],r*[-.63,.54,-.04,-.04][i]));c.restore()
  }
  function straw(x){
    c.save();c.translate(x,floor);const open=scene==='straw'?ease(t*1.6):0;c.rotate(-.2*(1-open));
    for(let i=0;i<64;i++){
      c.strokeStyle=['#c27c36','#f9c76f','#976231'][i%3];c.lineWidth=S*.003;
      const y=-size*(.2+rnd(i)*.1),k=(rnd(i+5)-.5)*size;
      const w=k*(.32+open*(wide?.7:.45));
      const a=1-open*.94;
      c.beginPath();c.moveTo(w,0);c.quadraticCurveTo(w*(.25+open*.3),y*.5*a,w*.87+(i%2?1:-1)*size*.09*open,y*a);c.stroke()
    }
    c.globalAlpha=1-open;c.fillStyle='#9c3d22';c.fillRect(-size*.08,-size*.14,size*.16,size*.027);c.restore()
  }
  if(scene==='wick'){c.fillStyle='#060716bd';c.fillRect(0,0,W,H)}
  if(scene==='coin'){
    const drift=Math.sin(Math.PI*clamp(t/.665));
    c.save();c.translate(cx,H*.5-drift*.063*S);
    c.scale(.12+.88*Math.abs(Math.cos(Math.PI*clamp(t/.665))),1);
    coin(0,0,S*(.154+.037*ease(t*1.8))*(localBeat===2?1.19:1)+.009*S*Math.sin(t*3));c.restore()
  }
  else if(scene==='wick'){
    const r=S*.085,base=H*.71;
    const zoom=.86+.18*u;c.translate(cx,base-S*.25);c.scale(zoom,zoom);c.translate(-cx,-base+S*.25);
    c.fillStyle=gradient(cx-r,0,cx+r,0,['#6a231d','#d27537','#883124']);c.fillRect(cx-r,base-S*.25,2*r,S*.25);
    c.fillStyle='#ffecc3';c.beginPath();c.ellipse(cx,base-S*.25,r,r*.24,0,0,7);c.fill();
    c.fillStyle='#2c1725';c.fillRect(cx-6,base-S*.31,12,S*.06);
    for(let j=0;j<42;j++){
      const life=clamp((u-.7-rnd(j)*.07)*4.3),dx=(rnd(j+9)-.5)*S*.33,dy=rnd(j+3)*S*.16;
      if(life>0&&life<1)disk(cx+life*dx,base-S*.31-dy*life+S*.09*life**2,5*(1-life),'#ffd181')
    }
    glow(cx,base-S*.31,S*.1*clamp(u*3-2)+.01,'#ffbb3aab');
  }else{

    glow(cx,floor-size*.38,S*.76,'#e4944348');
    window.actor(c,{x:cx-spread,y:floor,h:size,t,look:1,role:'official',mood:light?'shock':'worry',action:light?'idle':'talk',robe:'#963729',seed:3});
    window.actor(c,{x:cx+spread,y:floor,h:size*.9,t,look:-1,role:'scholar',mood:light?'joy':'calm',action:light?'point':'idle',robe:'#205258',seed:19});
    if(scene!=='reveal')straw(cx+size*(scene==='straw'?.07:-.03));
    else{
      const y=floor-size*.2;
      const flame=1+.031*Math.sin(12*t)+.019*Math.sin(21*t);
      for(let i=0;i<16;i++){
        const a=(i+.18*Math.sin(i+t*.9))*Math.PI/8;
        const r=light*S*(.73+.19*Math.sin(t*2+i));
        c.beginPath();c.moveTo(cx,y);
        c.lineTo(cx+r*Math.cos(a),y+r*Math.sin(a));c.lineTo(cx+r*Math.cos(a+.13),y+r*Math.sin(a+.13));
        c.closePath();c.fillStyle=gradient(cx,y,cx+r*Math.cos(a),y+r*Math.sin(a),['#ffe08b24','#ffd17e00']);c.fill()
      }
      c.fillStyle='#d05830';c.fillRect(cx-12,y,24,size*.2);
      glow(cx,y,S*(.14+light*1.4),'#ffb62c96');glow(cx,y,S*(.08+light*.39)*flame*flare,'#ffc73c99');
      c.fillStyle='#ffefa4';c.beginPath();c.ellipse(cx,y-S*.032,13*flare,32*flame*flare,Math.sin(t*8)*.11,0,7);c.fill()
    }
  }
  for(let i=0;i<105;i++){
    const x=rnd(i*7)*W,y=(rnd(i+18)*H-T*(5+9*rnd(i+2))+H)%H;
    disk(x,y,1+rnd(i)*2,light?'#ffe594a5':'#f6c37553')
  }
  return true
};
