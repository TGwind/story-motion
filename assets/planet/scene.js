// Shallow seas. All art is constructed locally in canvas coordinates.
;(() => {
const {sin,cos,PI,sqrt,abs,pow}=Math, tau=2*PI, art=new Map()
let c,time,seed
function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
function grad(g,colors){colors.forEach((v,i)=>g.addColorStop(i/(colors.length-1),v));return g}
const lin=(x,y,u,v,...a)=>grad(c.createLinearGradient(x,y,u,v),a)
const rad=(x,y,r,...a)=>grad(c.createRadialGradient(x,y,0,x,y,r),a)
function oval(x,y,w,h,f,a=0){c.beginPath();c.ellipse(x,y,w,h,a,0,tau);c.fillStyle=f;c.fill()}
function draw(d,f,l,w=1){let p=new Path2D(d);if(f){c.fillStyle=f;c.fill(p)}if(l){c.strokeStyle=l;c.lineWidth=w;c.stroke(p)}}
function move(x,y,z=1,r=0){c.save();c.translate(x,y);c.rotate(r);c.scale(z,z)}
function layer(id,w,h,fn){
 if(!art.has(id)){
   let q=document.createElement('canvas'),orig=c,k=seed;q.width=w;q.height=h
   c=q.getContext('2d');seed=5021+w+h;c.lineCap='round';fn();art.set(id,q);c=orig;seed=k
 }
 return art.get(id)
}
function water(early,v){
 let g=rad(1070,-70,1200,...(early?['#f8f8bf','#45958b','#145458','#072c35','#051c24']:['#bbede3','#1a7a85','#104359','#062531','#041824']))
 c.fillStyle=g;c.fillRect(0,0,1440,1080)
 c.save();c.globalCompositeOperation='screen'
 for(let i=0;i<27;i++){
   let x=980+rand()*500-250+30*sin(time*.4+i),a=.17+(1050-x)*.0015+.24*rand(),w=28+rand()*120
   c.save();c.translate(x,0);c.rotate(a)
   c.fillStyle=lin(-w,0,w,0,'#8df1eb00','#cefff30b','#faefb51b','#e0fffb0a','#b9ffff00')
   c.fillRect(-w,-300,2*w,1650);c.restore()
 }
 for(let i=0;i<235;i++){
   let x=rand()*1600-100,y=rand()**2*125
   oval(x+17*sin(time+i),y,rand()*74+1,rand()*4+.3,'#d3ffff1b',.06*sin(i+time*.6))
 }
 c.restore()
}
function bed(){
 return layer('bed',1900,670,()=>{
 c.fillStyle=lin(0,0,0,670,'#17464b00','#296367','#305858','#061e22','#031419')
 c.fillRect(0,0,1900,670)
 for(let i=0;i<14500;i++){
  let x=rand()*1900,y=rand()*670,s=1+y/95
  if(rand()<.006&&y>138){
    let r=s*(4+rand()*10);oval(x,y,r*1.4,r*.5,'#071a1ca1')
    oval(x,y-r*.25,r,r*.53,lin(x,y-r*.8,x,y+r*.2,'#6d8671','#1e4140','#071e22'),rand()*.5-.25)
  }else oval(x,y,s*rand()*1.8,.2+s*.23,rand()<.54?'#041d2545':'#ffd49330')
 }
 })
}
function mound(){
 return layer('reef',800,610,()=>{
  // Irregular accretion laminae and mineral texture. Shading follows each dome.
  let img=c.createImageData(800,610),buf=img.data
  for(let y=0;y<610;y++)for(let x=0;x<800;x++){
    let u=(x-400)/390,h=y/600
    let wob=sin(x*.055+sin(x*.021)+h*4)*4+cos(x*.013-y*.016)*10+sin(x*.13-y*.023)*2+sin(x*.39)*.85
    let z=h+.027*sin(3*u)-.026*cos(u*9)+wob/620
    let a=u+.03*sin(9*h)+.014*sin(24*h)+wob/900
    let d=1-a*a-((z-.70)/.63)**2
    if(d<=0) continue
    let f=sqrt(d),b=y-52*f+12*sin(x*.017+z*7)+wob
    let t=b*.274+1.7*sin(.077*b)+sin(.033*b)*.8
    let mat=Math.max(0,Math.min(1,(150-b)/72))
    let glint=(.5+.5*sin(t))**4*50+sin(t*2)*8+cos(.95*t)*15
    let light=Math.max(0,.44*a-.95*(z-.7)/.63+.41*f)
    let l=(.23+.86*light)*(1-h*.8)*Math.min(1,(610-y)/140)
    let n=(rand()+rand()-1)*43+9*cos(x*.04+y*.09+sin(x*.08))+8*sin(x*.29)*cos(y*.24)+glint*(1-.65*mat)
    let i=(y*800+x)*4
    buf[i]=9+(158-49*mat+n)*l;buf[i+1]=36+(129+17*mat+n)*l
    buf[i+2]=38+(83-24*mat+n*.74)*l;buf[i+3]=255
  }
  c.putImageData(img,0,0)
  c.globalCompositeOperation='source-atop'
  for(let i=0;i<4500;i++){
    let x=rand()*800,y=rand()*230
    oval(x,y,rand()*5+.4,rand()*3+.4,rand()>.44?'#eaff923b':'#163c2073',rand()*3)
  }
 })
}
function sponge(){
 return layer('sponge',220,300,()=>{
 let p=new Path2D('M75 293 Q95 236 53 156 Q31 107 50 30 Q104 -1 176 35 Q181 120 147 167 Q115 228 131 293Z')
 c.fillStyle=lin(39,0,168,14,'#704b31','#dcab63','#a35831','#451f1a');c.fill(p)
 c.save();c.clip()
 for(let i=0;i<1700;i++){
   let x=rand()*220,y=rand()*300,r=rand()*3+.5
   oval(x,y+1,r,r*1.35,'#f6d18c65');oval(x,y,r,r*1.35,'#371e1793')
 }
 c.fillStyle=lin(0,40,0,300,'#197b7212','#0a303691','#082128');c.fillRect(0,0,220,300);c.restore()
 oval(113,32,63,21,'#dfa66b',.04)
 oval(113,32,56,17,lin(0,14,0,54,'#713e24','#231916','#120e0c'),.04)
 })
}
function cluster(x,y,r){
 move(x,y,r)
 oval(0,0,134,19,lin(0,-18,0,19,'#021a1c00','#001013c8','#02161700'))
 for(let j=-2;j<=2;j++){move(41*j,0,.6+.29*cos(2*j)+.16*sin(4*j),.26*j);c.drawImage(sponge(),-110,-292);c.restore()}
 c.restore()
}
function shell(){
 return layer('Olenoides',580,430,()=>{
 c.translate(235,210)
 const bronze=['#f7d290','#a17b4f','#674429','#352820','#ac7640']
 function carapace(p,y,r){
   draw(p,lin(0,y,0,y+r,...bronze),'#231b14',2)
 }
 // Six narrowing axial rings and five pairs of marginal spines on the pygidium.
 carapace('M67 -107 Q222 -114 237 0 Q222 114 67 107Z',-107,214)
 for(let side of [-1,1]){
   c.save();c.scale(1,side)
   for(let j=0;j<5;j++){
     let x=98+24*j,y=101-2.9*j*j
     draw('M'+x+' '+(y-22)+'l93 44 -74 -15Z',lin(0,y-17,0,y+13,'#573519','#d3a865','#322620'),'#311e17')
   }c.restore()
 }
 for(let i=5;i>=0;i--){
   let x=75+i*21,r=38-i*4
   oval(x,0,23,r+2,'#362418')
   oval(x,0,21,r,rad(x-10,-r*.56,r*1.35,'#ffdfa0','#9e6e42','#432d23'))
 }
 for(let i=6;i>=0;i--){
   c.save();c.translate(-73+23*i,0)
   for(let side of [-1,1]){
     c.save();c.scale(1,side)
     draw('M-14 26 Q-15 76 4 112 L83 147 Q38 115 32 82 L18 22Z',lin(-12,55,20,45,'#4a3228','#fcd692','#916337','#34251c'),'#291e17',1.5)
     draw('M-2 39 Q4 119 65 138',null,'#fff2b472',1.7)
     draw('M9 43 Q15 113 65 138',null,'#20140fa8',2);c.restore()
   }
   draw('M-14 -39 Q31 -54 26 0 Q31 54 -14 39Z',lin(0,-43,2,42,...bronze),'#2a1d16',2)
   draw('M12 -35 Q25 0 12 35',null,'#efb66994',2)
   c.restore()
 }
 carapace('M-20 -164 Q-89 -128 -127 -125 Q-227 -113 -223 0 Q-227 113 -127 125 Q-89 128 -20 164 L-89 89 Q-65 0 -89 -89Z',-120,240)
 draw('M-92 -101 Q-205 -127 -212 0 Q-205 127 -92 101',null,'#ffdf9b',3)
 draw('M-81 -41 Q-202 -57 -203 0 Q-202 57 -81 41Z',lin(0,-45,4,55,...bronze),'#352217',3)
 for(let side of [-1,1]){
  c.save();c.scale(1,side)
  draw('M-185 28 Q-155 83 -110 67',null,'#edb75e',4)
  oval(-132,67,27,15,'#efc26f');oval(-132,67,24,12,rad(-143,63,21,'#b6fffd','#21383b','#010708'))
  for(let k=0;k<45;k++){let x=rand()*38-19,y=rand()*12-6;oval(-132+x,67+y,.9,1,'#96cdcc90')}
  for(let i=0;i<3;i++)draw('M'+(-106-i*21)+' 41 q12 -9 8 -22',null,'#311f1a',3)
  c.restore()
 }
 c.globalCompositeOperation='source-atop'
 for(let k=0;k<12500;k++)oval(rand()*560-230,rand()*340-170,rand()*1.65,.9,rand()<.5?'#230e0c70':'#fff2c657')
 })
}
function trilobite(x,y,z,r){
 move(x,y,z,r);c.scale(1,.83)
 oval(0,29,273,143,rad(0,30,255,'#021013ee','#021215a8','#02151600'))
 for(let side of [-1,1]){
  c.save();c.scale(1,side)
  for(let i=0;i<14;i++){
   let a=i*.96+time*5+side,b=-138+i*24,h=175-35*(i/14)**3+7*sin(a)
   let p='M'+b+' 56 l-14 57 '+(14+17*cos(a))+' '+(h-128)+' -12 18'
   draw(p,null,'#2b1911',8);draw(p,null,'#ce9353',4)
  }
  let path='M-190 46 q-100 '+(35+40*sin(time*2+side))+' -212 '+(90+42*sin(time*1.4+side))
  draw(path,null,'#2f1d13',5);draw(path,null,'#deb577',2)
  c.restore()
 }
 c.drawImage(shell(),-235,-210);c.restore()
}
function hunter(v){
 move(1370-v*940,207+58*sin(5*v),.78+.12*sin(v*PI),-.12+.14*sin(5*v))
 c.globalAlpha=.78
 for(let side of [-1,1]){
  c.save();c.scale(1,side)
  for(let j=0;j<3;j++){move(159+j*13,7,1,-.55*j);draw('M0 0Q36 38 108 59 Q92 14 11 -5Z','#346562','#d7c38b');c.restore()}
  for(let j=15;j>=0;j--){
    let x=-160+j*22,h=45+sin(j*.27)*24+23*sin(time*5-j*.65)
    move(x,6);c.scale(1,h/65)
    draw('M-14 1 Q-8 63 61 72 Q22 28 16 -7Z',lin(0,0,29,65,'#3e281b','#c18551','#d6b875'),'#733e21')
    c.restore()
  }
  draw('M-161 8L-180 51',null,'#ad7d52',10)
  oval(-180,51,17,11,rad(-184,48,12,'#ddffff','#213e40','#031b20'))
  move(-162,17)
  for(let i=0;i<14;i++){
    c.rotate(-.172+.03*sin(time*3));let r=10-i*.46
    draw('M0 -6l-12 -1 8 -15Z','#d9b778')
    oval(-5,0,r,r,'#76472a');oval(-6,2,r*.8,r*.7,'#d2a565');c.translate(-10,0)
  }
  c.restore();c.restore()
 }
 for(let i=15;i>=0;i--){let x=-150+i*22,h=42-1.55*i;oval(x,0,31,h,lin(0,-h,0,h,'#ffe19e','#99562c','#43261c'))}
 oval(-163,0,43,37,rad(-182,-18,61,'#ecc48b','#a26136','#41251d'));c.restore()
}
function bubbles(x,y,n,z){
 for(let i=0;i<n;i++){
   let a=(rand()+time*(.10+rand()*.12))%1,r=(2+rand()**3*11)*z*Math.min(1,a*24)
   let b=x+(rand()-.5)*125+sin(time*2+i)*10+55*a*a,d=y-a*730
   if(d< -700)continue
   oval(b,d,r,r*.94,rad(b,d,r,'#19393820','#031f3444','#80dad97a','#f2fbd7be'))
   oval(b-r*.37,d-r*.49,r*.31,r*.16,'#faffeaec',-.6)
 }
}
window.marine=({c:ctx,W,H,s,v})=>{
 c=ctx;seed=5821;time=v*10
 let early=s.mode==='stromatolite',dx=v-.5
 c.save();c.scale(W/1440,H/1080);c.lineCap='round';c.lineJoin='round'
 water(early,v)
 c.drawImage(bed(),-210-dx*95,411)
 if(early){
  for(let j=0;j<12;j++){
   let z=.24+.25*rand()
   c.globalAlpha=.35;c.drawImage(mound(),j*165-245-dx*48,540-z*290+rand()*55,z*800,z*610)
  }
  c.globalAlpha=1
  move(878-120*dx,540,1+.24*dx)
  for(let [x,y,z] of [[-910,4,.54],[-571,-95,.71],[142,-70,.82],[-368,-242,1.03],[-534,117,.53],[38,83,.62]]){
   c.drawImage(mound(),x,y,z*800,z*610)
  }
  bubbles(-36,-167,38,1.22);bubbles(136,-117,24,1.07);bubbles(-274,31,18,.7)
  c.restore()
  // Magnified filaments crossing the focal plane in the foreground.
  for(let j=0;j<9;j++){
    move((rand()*1540+v*200)%1540-40,480+rand()*455,.4+rand()*.8,rand()*4)
    for(let i=0;i<16;i++){
      let d=10*sin(i*.45+time+j)
      oval(i*8,d,5,4,'#a5dc8070');oval(i*8,d,3,3,'#477e4884');oval(i*8-1,d-1,1,1,'#ddffbb9c')
    }c.restore()
  }
 }else{
  for(let i=0;i<10;i++){c.globalAlpha=.26;cluster(i*180-dx*66,535+rand()*86,.36+rand()*.58)}
  c.globalAlpha=1;hunter(v)
  cluster(250-dx*150,740,1.33);cluster(1315-dx*155,715,1.14)
  bubbles(1250-dx*155,534,16,.64);bubbles(367-dx*150,633,23,.71)
  trilobite(1010-v*260,506+v*86,1+.32*v,-.39+.06*sin(time))
  trilobite(370-v*91,791+v*21,.43,-.2)
 }
 for(let j=0;j<400;j++){
   let z=.5+rand()**3*2,x=(rand()*1680+v*136*z)%1680-95,y=(rand()*1200+v*108*z)%1200-50
   oval(x,y,z*.94,z*.94,j%6?'#f7ffbf65':'#fdfddbb4')
 }
 c.globalAlpha=.82
 if(early){c.drawImage(mound(),-496-dx*293,715,1090,831);c.drawImage(mound(),999-dx*293,688,950,724)}
 else{cluster(6-dx*270,1135,1.81);cluster(1432-dx*270,1132,1.55)}
 c.globalAlpha=1
 c.fillStyle=rad(848,440,911,'#000a1000','#00121c14','#020f19ad');c.fillRect(0,0,1440,1080)
 c.fillStyle=lin(0,710,0,1080,'#04162000','#02101aea');c.fillRect(0,710,1440,370)
 c.restore()
}
})()
;(()=>{
"use strict";
const {sin,cos,PI,pow,abs}=Math, tau=PI*2;
const R=i=>{let x=sin(i*71.331+12.52)*17254.73;return x-Math.floor(x)};
const clamp=x=>Math.max(0,Math.min(1,x));
const sm=x=>(x=clamp(x),x*x*(3-2*x));
window.meso=function({c,W,H,s,v,u}){
v=v??((s.progress0??0)+((s.progress1??1)-(s.progress0??0))*u);
const hit=s.mode==="impact",time=hit?8+5.33*v:8*v, drift=hit?1+.29*v:v;
const blast=hit?Math.max(0,(v-.405)/.595):0, ash=sm((blast-.31)*1.5);
const linear=(x,y,X,Y,...colors)=>{const g=c.createLinearGradient(x,y,X,Y);colors.forEach((a,i)=>g.addColorStop(i/(colors.length-1),a));return g};
function fill(color){c.fillStyle=color;c.fill()}
function line(color,w=1){c.strokeStyle=color;c.lineWidth=w;c.stroke()}
function rect(color,x=-50,y=-50,w=1540,h=1180){c.fillStyle=color;c.fillRect(x,y,w,h)}
function ellipse(x,y,w,h,color,a=0){c.beginPath();c.ellipse(x,y,w,h,a,0,tau);fill(color)}
function halo(x,y,r,color,ratio=1){
 c.save();c.translate(x,y);c.scale(1,ratio);const g=c.createRadialGradient(0,0,0,0,0,r);
 g.addColorStop(0,color);g.addColorStop(1,'rgba(0,0,0,0)');rect(g,-r,-r,r*2,r*2);c.restore()
}
function path(d,color,stroke,w){const p=new Path2D(d);if(color){c.fillStyle=color;c.fill(p)}if(stroke){c.strokeStyle=stroke;c.lineWidth=w;c.stroke(p)}}
c.save();c.scale(W/1440,H/1080);c.lineCap='round';c.lineJoin='round';
if(blast){const k=14*(1-sm(blast*2.7));c.translate(k*sin(time*72),k*cos(time*55))}
const sun=998-37*drift;
rect(linear(0,-20,0,830,'#051723','#154049','#778a79','#f4b468','#ffdb92','#527473'));
halo(sun,446,660,'#ffb247d9');
ellipse(sun,438+drift*21,171,171,linear(0,270,0,635,'#fff8cd','#ffdc7b','#ff974d'));
for(let i=0;i<44;i++){
 const x=R(i+503)*1870-215+time*(2+R(i+36)*4),y=150+R(i+823)*375;
 const w=36+R(i+921)*233;
 ellipse(x,y,w,1+R(i+39)*7,linear(x-w,y,x+w,y,'#e89e5600',i%3?'#ffcd7b33':'#733d362c','#dc755300'),-.03)
}
function ridge(y,h,z,color,seed){
 c.beginPath();c.moveTo(-40,1150);
 for(let x=-50;x<1520;x+=8){
 let q=x+z*drift;
 c.lineTo(x,y+h*(.35*sin(q*.012+seed)+.22*sin(q*.034+seed)+.48*cos(q*.005+seed)+.05*sin(q*.19)+.035*cos(q*.49)))}
 c.lineTo(1520,1150);fill(color)
}
ridge(563,76,23,'#9c7f63',4);
c.save();c.translate(436-drift*39,398);
for(let i=0;i<33;i++){
 const j=(i/33+time*.047)%1;
 halo(-310*j*j+sin(j*11)*14,-221*j,31+136*j,'rgba(28,51,52,'+(.31*(1-j))+')',.6)
}
path('M-550 265 Q-269 196 -164 118 L-112 93 -36 2 -17 3 6 -2 35 1 76 57 99 69 146 117 Q270 187 474 236 L500 355 -550 355Z',linear(0,-20,0,264,'#344d50','#697365','#ad9970'));
path('M5 1 L37 1 74 56 99 68 147 116 294 191 97 131 44 82 77 128 13 48 26 46Z','#efae644d');
for(let i=0;i<28;i++){
 let q=(R(i+332)-.5)*360;
 c.beginPath();c.moveTo(q*.12,8+R(i+30)*40);c.quadraticCurveTo(q*.43,94,q*1.45,183);line(i%3?'#162f3621':'#ffd98b22',R(i+332)*4)
}
c.restore();
ridge(636,57,55,'#526963',2);
function fern(x,y,len,count,color,highlight,seed){
 c.save();c.translate(x,y);
 for(let k=0;k<count;k++){
  let angle=(k/(count-1)-.5)*2.87+.12*sin(time*1.36+k+seed)+.15*R(k+seed), l=len*(.66+.48*R(k+seed+76));
  let bow=l*(.15+.2*R(k+48+seed));
  const bend=p=>l*p*sin(angle),rise=p=>-l*p*cos(angle)+bow*p*p;
  c.beginPath();c.moveTo(0,0);c.quadraticCurveTo(.5*l*sin(angle),-.5*l*cos(angle),bend(1),rise(1));line(color,l*.018);
  c.beginPath();
  for(let j=1;j<17;j++){
   let p=j/17,X=bend(p),Y=rise(p),dx=sin(angle),dy=-cos(angle)+2*bow*p/l;
   let a=l*(.018+.086*sin(PI*Math.pow(p,.75)));
   for(let d of [-1,1]){
    c.moveTo(X,Y);c.quadraticCurveTo(X-dy*a*d*.62,Y+dx*a*d*.62,X-dy*a*d+dx*a*.72,Y+dx*a*d+dy*a*.72);
    c.quadraticCurveTo(X-dy*a*d*.55+dx*l*.071,Y+dx*a*d*.55+dy*l*.071,X+dx*l*.048,Y+dy*l*.048)
   }
  }fill(color);
  if(highlight){c.beginPath();c.moveTo(0,0);c.quadraticCurveTo(.5*l*sin(angle),-.5*l*cos(angle),bend(1),rise(1));line(highlight,l*.006)}
 }
 c.restore()
}
function canopy(y,height,shift,color,seed){
 c.beginPath();c.moveTo(-300,1140);
 for(let i=0;i<185;i++){
  const x=i*11-185-shift*drift,h=height*(.22+R(seed+i)*.64+.28*cos(i*.225));
  const Y=y+13*sin(i*.17);c.lineTo(x-9,Y);c.lineTo(x,Y-h*.8);
  for(let j=0;j<6;j++){let a=j*.56;c.lineTo(x+cos(a)*h*.37,Y-h*(.87+.17*sin(a)));c.lineTo(x,Y-h*.79)}
  c.lineTo(x+7,Y)
 }
 c.lineTo(1800,1140);fill(color)
}
canopy(681,93,67,'#254949',157);
rect(linear(0,515,0,756,'#ffc68700','#ffd6974a','#92aba982'),-30,515,1500,255);
halo(888,673,817,'#ffdc90b3',.15);
for(let i=0;i<15;i++){
 let x=i*131-156*drift, h=(70+R(i+98)*159)*(x<315||x>1270?1:.39),y=738-h;
 c.beginPath();c.moveTo(x,790);c.quadraticCurveTo(x-11,y+55,x+4,y);line('#2e5050',h*.053);
 fern(x+4,y,h*.58,8,'#32524d',null,i+691)
}
canopy(735,66,120,'#214043',224);
ridge(740,16,161,linear(0,698,0,874,'#40615b','#213d3d','#10282d'),0);
halo(970,755,785,'#ffcf8377',.116);
for(let i=0;i<320;i++){
 let x=R(i+914)*1940-210*drift,y=739+R(i+33)*119;
 ellipse(x,y,1+R(i+64)*27,.35+R(i+71),i%2?'#fdd38738':'#07182155')
}
function ptero(x,y,k,phase){
 c.save();c.translate(x,y);c.scale(k,k);c.rotate(-.085+sin(phase*.6)*.14);
 const wing=(z,col)=>{
  c.beginPath();c.moveTo(-9,-1);c.lineTo(-19,-27*z);c.lineTo(1,-47*z);c.lineTo(-20,-91*z);
  c.quadraticCurveTo(20,-47*z,16,-7*z);c.lineTo(8,2);fill(col)
 };
 wing(-.44-.49*sin(phase+.61),'#283936');
 path('M-38 -6 L-14 -4 Q-6 -7 14 -3 L25 -2 19 -6 36 -3 22 2 Q9 9 -16 5 L-20 3 -46 6 -23 -1Z','#1a3031');
 wing(.39+.53*sin(phase),'#172b2d');
 c.restore()
}
for(let i=0;i<5;i++){
 let x=1535-time*(104+i*4)+sin(i*6.6)*360+i*53;
 ptero(x,288+41*sin(i*53)+i*15+sin(time*1.94+i)*23,1.1-i*.17,time*(3.2+i*.3)+i)
}
function sauropod(x,y,k,offset,far,young){
 c.save();c.translate(x,y);c.scale(k,k);
 const phase=offset+time*(young?1.02:.65), bob=4.5*sin(phase*tau*2), tint=far?'#294346':'#081b20',rim=far?'#d2af725c':'#f7bd6ba8';
 halo(-28,-2,287,'#031016dd',.071);
 function leg(front,rear){
  const p=(phase+(front?.34:0)+(rear?.5:0))%1;
  const r=clamp((p-.62)/.38), stride=young?64:63;
  const toe=(p<.62?.5-p/.62:sm(r)-.5)*stride;
  const lift=sin(r*PI),root=front?87:-115, Y=-186+bob;
  const X=root+toe+(front?7:-2),foot=-2-27*lift;
  const knee=root+.53*toe+(front?-10:20)+(front?-17:21)*lift,kn=(Y+foot)*.5+5;
  const w=front?27:41;
  c.beginPath();c.moveTo(root-w,Y-38);
  c.bezierCurveTo(root-w-12,Y+25,knee-29,kn-21,knee-23,kn);
  c.quadraticCurveTo(X-21,foot-36,X-21,foot-7);
  c.quadraticCurveTo(X-21,foot+4,X+27,foot);c.quadraticCurveTo(X+32,foot-8,X+17,foot-19);
  c.quadraticCurveTo(X+12,foot-44,knee+18,kn);
  c.bezierCurveTo(knee+21,kn-24,root+w,Y+16,root+w,Y-28);
  fill(rear?(far?'#324747':'#0f2225'):linear(root-39,0,root+36,0,tint,far?'#344f4b':'#162a29',tint));
  if(!rear){
   c.beginPath();c.moveTo(knee+18,kn);c.quadraticCurveTo(X+12,foot-44,X+17,foot-19);c.lineTo(X+25,foot-8);line(rim,1.25);
   for(let j=0;j<3;j++)ellipse(X+12+j*6,foot-4,2.6,3.2,'#c8a16c57')
  }
 }
 leg(false,true);leg(true,true);
 c.save();c.translate(0,bob);
 let sway=sin(phase*3.1);
 const tail=-162+sway*38;
 c.beginPath();c.moveTo(-77,-279);c.bezierCurveTo(-236,-283,-303,-139,-567,tail);
 c.bezierCurveTo(-370,-106+sway*14,-206,-209,-111,-142);c.lineTo(-60,-216);
 fill(linear(0,-273,0,-129,far?'#405453':'#30413a',tint,tint));
 c.beginPath();c.moveTo(-77,-279);c.bezierCurveTo(-236,-283,-303,-139,-567,tail);line(rim,2);
 const dx=10*sin(phase*tau*.5),dy=11*cos(phase*tau*.5)+(young?59:0),nx=248+dx,ny=-480+dy;
 const skin=linear(0,-309,6,-115,far?'#617065':'#4c5140',far?'#344f4e':'#173032',tint,tint);
 c.beginPath();c.moveTo(-192,-234);
 c.bezierCurveTo(-142,-306,-64,-293,-5,-272);
 c.bezierCurveTo(150,-241,108,ny+23,nx,ny-12);
 c.lineTo(nx+4,ny+13);c.bezierCurveTo(163,ny+26,198,-188,95,-152);
 c.bezierCurveTo(55,-104,-121,-80,-178,-183);c.quadraticCurveTo(-197,-202,-192,-234);
 fill(skin);
 c.beginPath();c.moveTo(-192,-234);c.bezierCurveTo(-142,-306,-64,-293,-5,-272);c.bezierCurveTo(150,-241,108,ny+23,nx,ny-12);line(rim,2.6);
 c.beginPath();c.moveTo(nx+4,ny+13);c.bezierCurveTo(163,ny+26,198,-188,95,-152);line(rim,1.7);
 for(let j=0;j<27;j++){
 let rx=R(j+39)*219-147,ry=-247+R(j+763)*40+rx*.065;
 ellipse(rx,ry,4+7*R(j+67),2+R(j+39)*8,'#0c1f223b',.42)
 }
 c.save();c.translate(nx,ny);c.rotate(.078+sin(phase*3)*.114);
 path('M-18 -8 Q-4 -23 13 -16 L24 -8 45 -5 Q52 -4 51 4 L49 10 36 13 13 12 Q3 20 -14 14 L-22 8Z',far?'#374c49':'#2a3831');
 path('M-14 -10 Q-4 -23 13 -16 L24 -8 45 -5 Q52 -4 51 4 L49 10 36 13',null,rim,2);
 path('M12 5 Q28 9 51 6',null,tint,1.5);ellipse(10,-6,5,4,tint);ellipse(11,-6,2,1.8,'#f9b456');ellipse(43,-2,2,1.6,tint);
 c.restore();c.restore();
 leg(false,false);leg(true,false);
 c.restore()
}
sauropod(373+drift*156,753,.54,.4,true,false);
sauropod(984+drift*138,741,.47,.8,true,false);
sauropod(617+drift*312,846,1.055,.1,false,false);
sauropod(977+drift*245,866,.466,.27,false,true);
if(hit){
 const p=clamp(v/.405), x=1260-588*p*p,y=137+459*p*p;
 c.save();c.globalCompositeOperation='screen';
 if(!blast){
 c.translate(x,y);c.rotate(-.665);const r=11+28*p*p;
 halo(0,0,r*6,'#ff7020');
 for(let i=0;i<48;i++){
 const a=(R(i+31)-.5)*r*1.7,L=120+R(i+6)*760;
 c.beginPath();c.moveTo(0,a);c.lineTo(L,a*3);c.lineTo(0,a+R(i+11)*r*.6);
 fill(linear(0,0,L,0,'#fff5b1','#ff75296b','#eb371600'))
 }
 ellipse(0,0,r*1.55,r,'#fffbee');halo(0,0,r*4,'#ffd176');
 }else{
 c.translate(672,596);const b=blast;
 halo(0,0,340+1430*b,'#ff6b14');
 halo(0,0,200+1430*b,'#ffba30',.68);
 halo(0,0,130+1680*b,'#ffec87',.34);
 halo(0,0,1600,'#ffeaaa',.061);
 for(let i=0;i<160;i++){
 const a=PI*(.055+.89*R(i+8)),L=b*(960+R(i+341)*2230),X=L*cos(a),Y=-L*sin(a)+b*b*1410;
 c.beginPath();c.moveTo(.68*X,Y*.66-b*b*275);c.lineTo(X,Y);line(linear(.68*X,.66*Y-b*b*275,X,Y,'#f6510500','#ffcc61'),R(i+84)*6+.3)
 }
 c.beginPath();c.ellipse(0,0,41+2040*b,9+480*b,0,0,tau);line('#ffefb0a0',7+15*b);
 halo(0,0,320+1285*b,'#ffedbf');
 }
 c.restore()
}
ridge(913,32,290,'#07191f',6);
for(let i=0;i<7;i++){
 const x=[-20,154,416,650,1193,1395,1583][i]-drift*168;
 fern(x,954+R(i)*74,[510,365,190,169,147,337,445][i],10,'#07191c','#315045',i+77)
}
fern(1510-112*drift,1033,340,9,'#031017','#25423a',73);
fern(130-drift*139,1062,451,9,'#020f15','#25423a',37);
for(let j=0;j<62;j++){
 let x=(R(j+926)*1480+time*(16+R(j+55)*27))%1480-20,y=784-R(j+682)*475+sin(time*1.7+j)*24;
 ellipse(x,y,.6+R(j)*2,.45+R(j)*1.3,'#ffdb8373')
}
if(blast){
 rect('rgba(255,241,188,'+(.72*(1-sm(blast*4))+.18*sin(blast*PI))+')');
 for(let i=0;i<65;i++){
 const a=R(i+437)*2-1,x=672+a*blast*1490,y=668-blast*(80+R(i+57)*936)+blast*blast*261;
 halo(x,y,30+blast*(147+302*R(i+331)),i%3?'#563f34cd':'#c17d3fcd')
 }
 rect(linear(0,0,0,1000,'rgba(7,19,30,'+ash*.94+')','rgba(33,38,39,'+ash*.82+')','rgba(9,22,31,'+ash*.93+')'));
 c.save();c.globalAlpha=sm(blast*3);
 for(let i=0;i<280;i++){
 let x=((R(i+60)+blast*(.35+R(i+763)*.43))%1)*1460-10,y=((R(i+411)+blast*.76)%1)*1100;
 ellipse(x,y,1+R(i)*5,1+R(i+99)*1.6,i%6?'#05131a99':'#efb561b0',i+blast*7)
 }c.restore()
}
const edge=c.createRadialGradient(824,518,210,787,527,981);
edge.addColorStop(0,'#01132000');edge.addColorStop(1,'#000e1adb');rect(edge);
rect(linear(0,831,0,1090,'#04101b00','#020d17cd'),-50,831,1540,310);
c.restore();return true
};
})();
// Planetarium. Frame-locked geometry and editorial graphics in 1440 x 1080 design space.
;(()=>{
const tau=2*Math.PI,F='"Songti SC","STSong","Noto Serif CJK SC",serif',D='Georgia,"Times New Roman",'+F;
const cream='#fff4de',gold='#f8cf83',jade='#8ee7d2';
const {sin,cos,abs,pow,exp,floor}=Math;
const frac=x=>x-floor(x),rand=n=>frac(sin(n*12.718+13)*48421.99);
const clamp=x=>Math.max(0,Math.min(x,1)),ease=x=>1-pow(1-clamp(x),3);
const code=h=>{const a=Math.min(24*60,Math.max(0,Math.round(h*60)));return String(floor(a/60)).padStart(2,'0')+':'+String(a%60).padStart(2,'0')};
window.drawScene=async args=>{
 const {c,W,H,s,n,u,t,T,plate,gradient,glow,disk,beat}=args;
 const v=s.a+(s.b-s.a)*u,mode=s.mode,hit=beat?.hit??0,idx=s.index;
 const txt=(word,x,y,size,col=cream,align='left',font=D,weight=600)=>{
   c.textBaseline='middle';c.textAlign=align;c.fillStyle=col;c.font=weight+' '+size+'px '+font;c.fillText(word,x,y)
 };
 const seg=(a,b,x,y,w,col)=>{c.strokeStyle=col;c.lineWidth=w;c.beginPath();c.moveTo(a,b);c.lineTo(x,y);c.stroke()};
 const arc=(x,y,r,a,b,w,col)=>{if(b<=a)return;c.strokeStyle=col;c.lineWidth=w;c.beginPath();c.arc(x,y,r,a-tau/4,b-tau/4);c.stroke()};
 const radial=(x,y,r,cols)=>{let a=c.createRadialGradient(x-r*.28,y-r*.32,0,x,y,r);cols.forEach((col,i)=>a.addColorStop(i/(cols.length-1),col));return a};
 const coord=(x,y,a,r)=>[x+r*sin(a),y-r*cos(a)];
 const body=async (k,a=1,z=1)=>{
   c.save();c.globalAlpha=a;
   const i=Math.floor(k),f=k-i;
   const img=await plate('g',i);
   const image=im=>c.drawImage(im,915*(1-z),498*(1-z),W*z,H*z);
   image(img);
   if(f>.025&&i<800){c.globalAlpha=a*f;image(await plate('g',i+1))}
   c.restore()
 };
 function space(){
   c.fillStyle=gradient(0,0,0,H,['#060b17','#0b202d','#050812']);c.fillRect(0,0,W,H);
   glow(960,471,618,'#1050685a');
   for(let i=0;i<460;i++)disk((rand(i*7)*W+T*(i%3+1))%W,H*rand(i*7+1),rand(i*7+2)*1.5+.4,i%6?'#d3f2ff66':'#f9db9695')
 }
 function clock(hour,top,center,foot,arcStart=0,colour=jade){
   const x=914,y=482,R=350,z=1+.012*hit,a=hour*tau/24;
   c.save();c.translate(x,y);c.scale(z,z);c.translate(-x,-y);
   disk(x,y,R+18,radial(x,y,R+18,['#0e2939d8','#0a1621d6','#010710ee']));
   for(const [r,w,col] of [[R+19,2,gold],[R+12,1,'#ffe3ad80'],[R-34,1.5,'#ffdd9955'],[R-90,2,'#8ee7d22c']])arc(x,y,r,0,tau,w,col);
   for(let j=0;j<240;j++){
     const ang=j*tau/240,d=j%10===0?34:j%5===0?24:12;
     seg(...coord(x,y,ang,R-d),...coord(x,y,ang,R),j%10?1.35:3.6,j%10?'#b5b59a9c':cream)
   }
   for(let j=0;j<24;j+=3)txt(('0'+j).slice(-2),...coord(x,y,j*tau/24,R-64),29,gold,'center');
   arc(x,y,R-37,arcStart*tau/24,a,6,colour);
   const p=coord(x,y,a,R-37);glow(...p,54,colour+'b0');disk(...p,8,cream);
   seg(...coord(x,y,a,225),...coord(x,y,a,R-29),3,colour);
   txt(top,x,y-104,35,gold,'center',F);
   txt(center,x,y-3,center.length>7?73:85,cream,'center');
   seg(x-72,y+65,x+72,y+65,1.5,gold);
   txt(foot,x,y+115,33,colour,'center',F);
   c.restore()
 }
 function micro(iron){
   const q=iron?1:0;
   c.fillStyle=gradient(0,0,W,H,['#041722',iron?'#1e4349':'#125861','#03131f']);c.fillRect(0,0,W,H);
   glow(1084,-36,885,iron?'#ffb66580':'#75eebfbd');
   for(let j=0;j<14;j++){
     const x=890+rand(j)*680+sin(v*4+j)*27;
     c.beginPath();c.moveTo(x,0);c.lineTo(x+42,0);c.lineTo(x-820,1080);c.lineTo(x-967,1080);c.fillStyle=gradient(0,0,0,1020,['#d9ffee0e','#d6f9de00']);c.fill()
   }
   for(let i=0;i<405;i++){
     const j=i*4,z=rand(j),x=(W*rand(j+1)+65*v*z)%W,y=H*frac(rand(j+2)-v*.29);
     disk(x,y,1+z*z*4,i%4?'#badfd637':'#fff3bb91')
   }
   if(!iron){
     for(let j=0;j<7;j++){
       c.save();c.translate((j===6?572:260*rand(j*54)+j*190)+63*v,j===6?632:140+j*126);
       c.rotate((j%2===0?-.39:.45)+.1*sin(v*5+j));
       let r=j===6?45:10+j*2.7;c.globalAlpha=j===6?1:.39;
       for(let k=0;k<20;k++){
         let x=k*1.62*r,y=r*1.6*sin(k*.48+v*5);
         disk(x,y,r*1.2,'#a2ecd422');disk(x,y,r,radial(x,y,r,['#dbf9aecf','#58be88','#144d41','#a9ecb9']));
         for(let h=0;h<11;h++){
           let a=rand(h+j*51)*tau,d=r*rand(h*13+j)*.69;
           disk(x+d*sin(a),y+d*cos(a),r*.057,'#0d463e99')
         }
       }c.restore()
     }
   }
   for(let k=0;k<(iron?56:32);k++){
     const x=540+rand(k+5)*846+36*cos(v*6+k),d=frac(v*1.6+rand(110+k*13)),r=(8+rand(k*14+1)**2*35)*Math.min(1,d*10,(1-d)*10);
     if(iron){
       const y=142+657*d;
       disk(x,y,r,radial(x,y,r,['#ffdcaf','#ac5336','#51180f','#bc7953']));
       if(k%10===0&&r>20)txt('Fe',x,y,23,cream,'center');
     }else{
       const y=647-600*d;disk(x,y,r,radial(x,y,r,['#dbfcff88','#0b797735','#13526357','#e5feffe0']));
       disk(x-r*.38,y-r*.55,r*.14,'#edfffee0')
     }
   }
   for(let i=0;i<4;i++){
     let x=724+i*149+42*sin(v*4+i*58),y=446+135*sin(i*17+v*7);
     if(iron)y=214+388*v+63*sin(i*14+v*4);
     const r=32+sin(i*4)*5;
     for(let dx of [-.66,.66])disk(x+dx*r,y,r,radial(x+dx*r,y,r,['#e9ffff','#58b5d2','#15719b','#7be4f9']));
     txt('O₂',x,y+1,29,'#f0fffc','center')
   }
   if(iron)for(let j=0;j<12;j++){
     c.fillStyle=['#773421','#b35931','#273537','#b07045'][j%4];c.beginPath();c.moveTo(0,H);
     for(let x=0;x<=W;x+=8)c.lineTo(x,832+j*21+14*cos(x*.019)+29*sin(x*.005+j*.07)-60*v+rand(x)*4);
     c.lineTo(W,H);c.closePath();c.fill()
   }
 }
 c.save();
 if(mode==='globe'){
   await body(v,1,1+.007*hit);
   if(v>=161&&v<335)glow(1089,331,642,'#fe550c1a');
 }else if(['cambrian','stromatolite'].includes(mode)){
   const z=mode==="stromatolite"?1+.25*ease(v):1+.115*sin(v*Math.PI);
   c.save();c.translate(900,490);c.scale(z,z);c.translate(-900,-490);
   window.marine({...args,v});c.restore();
 }else if(['dino','impact'].includes(mode)){
   window.meso({...args,v});
 }else if(mode==='micro'||mode==='iron')micro(mode==='iron');
 else{
   space();
   if(mode==='dial'){
     if(idx===3)clock(ease(v)*1,'一小时','189,166,667','年  ·  约值');
     else if(idx===4)clock((v-1)*.04,'一秒钟','52,546','年  ·  约值');
     else clock(24*(1-ease(v-2)),'地球时钟',code(24*(1-ease(v-2))),'回到起点')
   }
   if(mode==='wait'){
     const h=11.3128+(21.1517-11.3128)*v;
     clock(h,'从大氧化到寒武纪',code(h),'相隔约 9 小时 50 分',11.3128)
   }
   if(mode==='waitD'){
     const h=21.1517+(22.784-21.1517)*v;
     clock(h,'寒武纪到早期恐龙',code(h),'相隔约 1 小时 38 分',21.1517)
   }
   if(mode==='interval'){
     const h=v<.52?22.784:22.784+.867*clamp((v-.52)/.48);
     clock(h,'早期恐龙至撞击',v<.52?'22:47':Math.round((h-22.784)*60)+' 分钟',v<.52?'距今约 2.3 亿年':'22:47    —    23:39',v<.52?0:22.784,gold)
   }
   if(mode==='last'){
     const h=23.651+v*.332;
     clock(h,'离午夜还有',Math.round((24-h)*60)+' 分钟',code(h),23.651)
   }
   if(mode==='count'){
      await body(740+u*59,.46,1.028);
      const left=clamp((3721-n)/171)*5.7, a=1-left/5.7;
      c.fillStyle='#050e19a1';c.fillRect(0,0,W,H);
      const x=940,y=520;
      for(let j=0;j<60;j++){
        const a0=j*tau/60;seg(...coord(x,y,a0,333),...coord(x,y,a0,j%5?346:358),j%5?2:4,'#f6dc9fc4')
      }
      arc(x,y,318,0,tau,2,'#e0fff52b');arc(x,y,318,a*tau,tau,9,jade);
      const xy=coord(x,y,a*tau,318);glow(...xy,54,'#bff6d29e');disk(...xy,9,cream);
      txt(n<3550?'即 将 开 始':'距 离 午 夜',x,y-122,40,gold,'center',F);
      txt((Math.ceil(left*10-1e-8)/10).toFixed(1),x,y+6,172,cream,'center');
      txt('秒',x,y+137,43,jade,'center',F)
   }
 }
 c.restore();
 c.save();
 c.fillStyle=gradient(0,0,660,0,['#040a13eb','#050c16c7','#07111b57','#08112100']);c.fillRect(0,0,665,H);
 const x=87,p=idx===0||s.place===args.P.shots[idx-1]?.place?1:ease(.25+t*5);
 c.globalAlpha=.46+.54*p;c.shadowColor='#021019cc';c.shadowBlur=12;
 const head=idx===0,word=s.place,clocktext=s.clock;
 const drawClock=!['dial','wait','waitD','last','interval'].includes(mode);
 txt(word,x,drawClock?338:432,head?72:word.length>=7?45:55,cream,'left',F);
 const y=drawClock?397:495;
 c.shadowBlur=0;seg(x,y,x+200*p,y,2.2,gold);disk(x+200*p,y,4,gold);
 if(drawClock) {
   const sz=clocktext.length>=8?68:clocktext.length>=6?75:92;
   txt(clocktext,x,492+8*(1-p),sz,gold,'left',D,600);
 }else txt('地 质 时 钟',x,548,32,jade,'left',F);
 const age=s.age;
 let tag=drawClock&&typeof age==='number'?('距今约 '+(age>=100?(+(age/100).toFixed(2))+' 亿':age*100+' 万')+' 年'):'';
 if(idx===0)tag='45.4 亿年  /  24 小时';
 if(mode==='micro'||mode==='iron')tag='微观示意';
 if(idx===8||idx===9)tag='形成假说  ·  非等比例';
 if(idx===10||idx===11)tag='约 38 亿年前  ·  示意';
 if(idx===12||idx===13||idx===14||idx===15)tag='约 35 亿年前  ·  示意';
 if(idx===24)tag='约 5.39 亿年前';
 if(idx===30)tag='';if(idx===34||idx===35)tag='约 6600 万年前';
 if(idx===41)tag='距今约 30 万年';
 if(mode==='count')tag=n<3550?'即将开始':'23:59:54.3 起';
 if(idx===45)tag='地球的一天';
 if(tag)txt(tag,x,596,31,jade,'left',F,600);
 if(idx===0||idx===45){
   c.strokeStyle='#d55f36';c.lineWidth=2;c.strokeRect(x+2,667,91,49);txt('地史',x+47,691,34,'#fc9161','center',F)
 }
 c.restore();return true
}
})();
