// Original layered ocean scene, with the camera moving from the whole animal to a cell.
window.drawScene=({c,W,H,S,s,t,T,u,beat,rnd,ease,clamp,disk,glow,gradient})=>{
  const shot=s.visual, wide=W>H, PI=Math.PI, tau=PI*2, sin=Math.sin,cos=Math.cos;
  const bump=beat?.hit||0, count=beat?Math.floor((beat.index%4+4)%4):0;
  const fall=shot==='fall',full=shot==='reef',micro=shot==='micro',lipid=shot==='lipid';
  if(!['fall','feast','bone','lipid','micro','reef'].includes(shot))return false;
  const wave=(x,f=1)=>sin(x+T*f), mix=(a,b,p)=>a+(b-a)*p;
  function shape(path,fill,edge='',width=1){
    const p=typeof path==='string'?new Path2D(path):path;
    if(fill){c.fillStyle=fill;c.fill(p)}
    if(edge){c.strokeStyle=edge;c.lineWidth=width;c.stroke(p)}
  }
  function oval(x,y,rx,ry,fill,roll=0,stroke='',lw=1){
    const p=new Path2D();p.ellipse(x,y,rx,ry,roll,0,tau);shape(p,fill,stroke,lw)
  }
  function local(x,y,z,a,paint){c.save();c.translate(x,y);c.scale(z,z);c.rotate(a);paint();c.restore()}
  c.lineJoin='round';c.lineCap='round';
  const gold='#ffda90',blue='#86e8e1',deep='#052038',sky=fall?['#14859a','#0a456b','#061835','#030f24']:['#052640','#0a4258','#05192d','#010a16'];
  c.fillStyle=gradient(0,0,0,H,sky);c.fillRect(0,0,W,H);
  glow(.33*W,fall?-.05*H:H*.48,.63*W,fall?'#91fff6bb':'#127d9488');
  if(!micro&&!lipid){
    for(let i=0;i<32;i++){
      const x=W*(rnd(i+10)*1.3-.1)+S*.012*wave(i,.55),k=(x-W*.39)*.7-H*.19,w=S*(.01+rnd(42+i)*.12);
      shape('M'+x+' 0h'+w+'l'+(k+w)+' '+(.81*H)+'h'+(-w*2.5)+'Z',gradient(0,0,0,.81*H,[fall?'#c3fff414':'#90d3ef07','#74ffe700']))
    }
    if(fall)for(let i=0;i<140;i++)oval(W*rnd(i),H*(rnd(i+1)**3*.09-.01),S*rnd(i+38)*.13,1+rnd(i+3)*4,'#b0f8ed38',wave(i)*.032);
    for(let j=0;j<3;j++){
      const p=new Path2D();p.moveTo(0,H);
      for(let i=0;i<=64;i++){
        const x=i/64;
        p.lineTo(W*x,H*((fall?.85:.56)+j*.085+.095*sin(3.6*x+j)+.025*sin(17*x+j*34)+.012*rnd(i+50*j)))
      }
      p.lineTo(W,H);p.closePath();shape(p,['#08254188','#051c33a8','#03142ad1'][j])
    }
  }
  function school(n,ox,oy,d,z,col){
    for(let i=0;i<n;i++){
      const x=ox+(.26*(rnd(i+54)-.5)+d*t*(.024+.018*rnd(i)))*W,y=oy+S*((rnd(i+4)-.5)*.115+.016*wave(i,1.7));
      local(x,y,z*(.38+rnd(i+45)),.18*wave(i,1.4),()=>{
        c.scale(d,1);shape('M-7 0Q1 -6 11 0Q1 6 -7 0L-13 -4L-12 4Z',col)
      })
    }
  }
  if(fall){school(30,.17*W,.33*H,-1,S/1050,'#c8fbf8aa');school(42,.8*W,.72*H,1,S/920,'#031830aa')}
  function whale(){
    const body='M-443 -24 C-454 -74 -315 -93 -230 -93 C-155 -98 -52 -84 6 -80 Q37 -103 64 -95 L55 -72 C162 -48 233 3 341 -57 Q385 -72 389 -55 C351 5 242 39 127 54 C54 68 -134 136 -270 108 Q-411 86 -443 -24Z';
    shape('M340 -52 Q357 -154 484 -152 Q434 -90 389 -62 Q455 -69 494 -5 Q406 -10 352 -27Z',gradient(0,-150,15,0,['#52b2bb','#124565','#0a294a']),'#8fe1d6',2);
    shape('M-126 26Q8 110 142 129 Q33 73 -24 12Z','#123a55');
    shape(body,gradient(-100,-115,-70,131,['#4facbe','#255d81','#14385e','#102640']),'#9cfff1',2);
    c.save();c.clip(new Path2D(body));
    shape('M-455 -25 Q-390 22 -223 26 C-76 36 1 107 242 21 L221 132 L-398 157Z',gradient(0,-10,0,122,['#83c2c4','#5b92a3','#245170']));
    for(let i=0;i<13;i++){
      const x=-435+i*13;
      shape('M'+x+' '+(i*3)+' Q'+(x+53)+' '+(94-i*2)+' '+(x+214)+' 117',null,'#174264b8',2)
    }
    for(let i=0;i<320;i++){
      const x=rnd(i)*820-435,y=-96+84*rnd(i+53);
      oval(x,y,rnd(i+35)*3+.5,rnd(i+13)*1.4+.3,i%4?'#bbf7eb54':'#ffeec589',.24)
    }
    for(let i=0;i<8;i++)shape('M-430 '+(-37-i*6)+' Q-170 '+(-12-i*13)+' 170 -51',null,'#baf8ee1c',1.3);
    c.restore();
    shape('M-441 -30 Q-389 15 -235 19 Q-207 19 -192 9',null,'#06203b',4);
    shape('M-214 9q11 7 21 -2',null,'#a1d9d5',2);
    shape('M-166 32C-120 73 -76 189 86 190 Q37 148 -13 106 Q-67 48 -119 30 Q-140 26 -166 32Z',gradient(-46,34,-145,180,['#194965','#10334e','#70b3bd']),'#6ebac2',2);
    shape('M-150 43 Q-68 157 57 179',null,'#9bdee366',2);
    for(let i=0;i<24;i++)disk(-122+180*i/24,62+116*Math.sin(i/25*1.46)-13*rnd(i+6),1+2*rnd(i+9),'#adf8e48a')
  }
  const seabed=H*(wide?.717:.632),middle=W*(wide?.5:.47);
  function land(){
    c.fillStyle=gradient(0,seabed-30,0,H,['#123743','#051826','#020913']);c.fillRect(0,seabed-20,W,H);
    for(let i=0;i<370;i++){
      const x=W*rnd(i),y=seabed+S*(rnd(i+33)*.19-.022);
      oval(x,y,3+23*rnd(7*i),2+5*rnd(7*i),['#173643','#071e2c','#41726f60','#041522'][i%4])
    }
  }
  function bone(){
    const ivory=gradient(0,-161,0,30,['#fff0c6','#b3cfbe','#44717c']);
    shape('M-465 -28Q-459 -90 -272 -111L-245 -137Q-196 -133 -180 -85L-207 -27Q-273 -12 -328 -9L-410 6Z',ivory,'#e7ddbb',2);
    shape('M-259 -85Q-236 -129 -214 -98Q-217 -74 -259 -85Z M-427 -39Q-367 -78 -284 -76L-302 -55Z','#285361');
    shape('M-460 -14Q-326 51 -191 -14L-201 1Q-337 73 -469 0Z',ivory);
    for(let i=0;i<37;i++){
      const x=-190+i*17,y=-89-i*.38+sin(i/11)*31+Math.max(0,i-17)*3;
      local(x,y,1-i*.015,.13*cos(i/11),()=>{
        shape('M-9 -12L-7 -26Q-6 -32 -2 -28L4 -11Q14 -12 9 9Q0 15 -9 9Z',ivory,'#527a7c',1)
      })
    }
    for(let i=0;i<15;i++){
      const x=-166+i*21,y=-90+sin(i/11)*31,cy=y-53+Math.pow(i/15,2)*24;
      shape('M'+x+' '+y+'C'+(x+35)+' '+cy+' '+(x+92)+' '+(cy+33)+' '+(x+63)+' '+(15-i),null,'#2f5b67',16-i*.33);
      shape('M'+x+' '+y+'C'+(x+35)+' '+cy+' '+(x+90)+' '+(cy+33)+' '+(x+61)+' '+(12-i),null,ivory,12-i*.38)
    }
    shape('M-159 -64Q-97 -31 -128 -4L-159 -23Z M-139 -3L-82 6L-80 15L-146 10Z',ivory)
  }
  function eel(i){
    const dx=i%2?1:-1,tx=middle+dx*W*(.42-.23*ease(u*1.15)-.019*i),ty=seabed-S*(.23-.038*i);
    local(tx,ty,S/1070,.15*dx,()=>{
      c.scale(dx,1);
      for(let j=69;j>=0;j--){
        const y=j*.45+sin(j*.135-t*4+i)*(7+j*.3),r=14*(1-(j/72)**2);
        disk(j*3,y,r+1,'#451831');disk(j*3,y,r,'#bf7581');disk(j*3,y-r*.45,r*.52,'#eda58e')
      }
      for(let k=-1;k<=1;k++)shape('M-9 0q-15 '+(8*k)+' -18 '+(14*k+wave(k)*2),null,'#e6baa5',2)
    })
  }
  function fan(x,y,z,i){
    local(x,y,z,-.25+.46*rnd(i),()=>{
      for(let k=-5;k<=5;k++){
        const pt=k*6+4*wave(i+k),len=26+43*rnd(i*31+k);
        shape('M0 0 Q'+(k*2)+' -28 '+pt+' '+(-len),null,i%2?'#f59170':'#7ed4b2',3.1);
        disk(pt,-len,2.7,'#ffe4b3')
      }
    })
  }
  if(fall){
    if(count===1||count===2){
      const v=count===1?1.77:1.29;
      c.save();c.translate(W*(count===1?.36:.50),H*.49);c.scale(v,v);
      c.translate(-middle+W*(count===1?.24:.095),-H*.48);
    }
    local(middle+W*(.06-.085*u),H*(.44+.097*u),W/1130*(.947-.115*u),-.16-.1*u,whale);
    if(count===1||count===2)c.restore();
  }else if(shot==='feast'){
    land();local(middle+W*(.21-.14*u),seabed-S*.12,S/(wide?794:865),-.014,whale);
    for(let i=0;i<(beat?Math.min(7,count*2+2):7);i++)eel(i)
  }else if(shot==='bone'||full){
    const k=full?ease(u*1.35):0;
    if(full){school(44,W*.20,H*.385,1,S/960,'#ffcd81bb');glow(middle,seabed-110,S*.62,'#38cca25e')}
    land();local(middle,seabed-S*.06,W/1140*(full?1.06-.14*u:.92+.21*u),0,bone);
    if(full){
      for(let i=0;i<36;i++){
        const x=W*(.06+rnd(i+7)*.88),y=seabed+S*(.04*rnd(i)-.07);
        fan(x,y,(.1+1.6*rnd(i+2))*S/1080*ease(u*2.5-rnd(i+30)*.6),i);
        for(let j=0;j<6;j++)oval(x+5*j,y,6,13+9*rnd(i+j),j%2?'#286e75':'#ffcf89',j*.18-.46,'#061c2c',1)
      }
      for(let i=0;i<25;i++)glow(W*rnd(i+89),seabed-S*rnd(i+72)*.15,70*k+.01,'#ffc56f36')
    }else{
      const r=S*(.046+.035*u+.022*bump);glow(middle+W*.057,seabed-W*.117,r*1.8,'#f9ca674d');
      oval(middle+W*.057,seabed-W*.117,r,r,null,0,'#ffe3a998',2)
    }
  }else if(lipid||micro){
    const R=S*(wide?.212:.302);
    local(middle,H*(wide?.50:.465),R/240*(1+.17*u),.15*u,()=>{
      glow(0,0,490,micro?'#1ec79d66':'#f29f574a');
      if(lipid){
        disk(0,0,239,'#d1b38a');disk(0,0,218,'#563537');
        c.save();c.clip(new Path2D('M-218 0A218 218 0 1 0 218 0A218 218 0 1 0 -218 0'));
        for(let i=0;i<120;i++){
          const a=tau*rnd(i),r=230*Math.sqrt(rnd(i+12)),x=cos(a)*r,y=sin(a)*r,b=18+30*rnd(i+22);
          oval(x,y,b,b*.84,'#884330',i,'#ffc987',5);
          disk(x,y,b*.64,'#f49337');disk(x-b*.18,y-b*.25,b*.2,'#ffe991')
        }
        c.restore()
      }
      for(let i=0;i<(micro?14:24);i++){
        const a=i*2.4+.12*t,r=micro?70+Math.sqrt(i)*44+10*bump:255+24*wave(i,2)+12*bump;
        local(r*cos(a),r*sin(a),micro?1:.47,a+t*.34,()=>{
          shape('M30 0q20 17 36 0t34 2',null,'#a8ecdc9d',2);
          oval(0,0,42,20,'#0e7174',0,'#7dffde',3);oval(0,0,31,12,'#19ae99');
          for(let j=-2;j<=2;j++)disk(10*j,4*sin(i+j*3),3.5,gold);
        })
      }
      for(let i=0;i<48;i++){
        const a=i*2.338,progress=(u+rnd(i))%1,r=micro?360-302*progress-15*bump:150+246*progress+18*bump;
        const x=cos(a)*r,y=sin(a)*r;glow(x,y,26,'#ffd23e66');disk(x,y,3+rnd(i)*5,gold)
      }
      if(micro){glow(0,0,112,'#fff2a383');for(let i=0;i<6;i++)disk(23*cos(i*PI/3+t),23*sin(i*PI/3+t),10,gold)}
    })
  }
  for(let i=0;i<340;i++){
    const d=rnd(i+95),x=W*rnd(i)+S*.023*wave(i,.5),y=(H*rnd(i+121)+H-(T*(.016+.018*d)*S)%H)%H;
    disk(x,y,.55+d*d*2.5,i%7?'#ddfff955':'#ffdc948a')
  }
  return true
};
