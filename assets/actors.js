// Paper figure in 240 design units. Draw back to front. The scene owns travel.
(() => {
  const paths = new Map();
  function path(d) {
    if (!paths.has(d)) paths.set(d, new Path2D(d));
    return paths.get(d);
  }
  window.actor = function actor(c, opts = {}) {
    const { x=0, y=0, h=240, t=0, look=1, era='ancient', role='scholar',
      mood='calm', action='idle', seed=0 } = opts;
    const old = era !== 'modern', court = role === 'official', free = role === 'wanderer';
    const robe = opts.robe || (court ? '#A33D35' : free ? '#386C68' : '#35607C');
    const ink='#201A24', hair='#29222B', edge='#F1C781', shadow='#1B14234A';
    const {sin,cos,PI,sqrt} = Math;
    const step=phase => { const v=Math.min(1,Math.max(0,phase)); return v*v*(3-2*v); };
    const q=t*2*PI*.94 + seed*1.73, breath=sin(t*2.6+seed), walking=action==='walk';
    const sway=walking ? sin(q) : 0, talk=action==='talk', pose=step(t/.45);
    const bow=action==='bow'?pose:0, reach=action==='point'?pose:0;
    const surprised=mood==='shock', happy=mood==='joy', worried=mood==='worry';

    function group(x,y,a,draw) {
      c.save(); c.translate(x,y); c.rotate(a); draw(); c.restore();
    }
    function shade(x1,y1,x2,y2,...colors) {
      const g=c.createLinearGradient(x1,y1,x2,y2);
      colors.forEach((color,i)=>g.addColorStop(i/(colors.length-1),color));
      return g;
    }
    function paint(p,fill,line,w=1) {
      if (fill) { c.fillStyle=fill; c.fill(p); }
      if (line) { c.strokeStyle=line; c.lineWidth=w; c.stroke(p); }
    }
    function draw(d,...style) { paint(path(d),...style); }
    function oval(x,y,rx,ry,...style) {
      const p=new Path2D(); p.ellipse(x,y,rx,ry,0,0,2*PI); paint(p,...style);
    }
    function cloth(d,...axis) {
      draw(d,robe); draw(d,shade(...axis,'#FBDED344','#FFFFFF00','#100E2255'),'#E5BD8355',.9);
    }
    c.save(); c.translate(x,y); c.scale((look<0?-1:1)*h/240,h/240); c.translate(0,-240);
    c.lineJoin='round'; c.lineCap='round';
    const skin=shade(-28,35,25,98,'#FFF1C6','#FFDDAC','#ECA076');
    const light=shade(-28,24,30,75,'#48404A','#221F28','#181721');
    const bob=walking ? 3*cos(q*2) : .85*breath;
    oval(1,237,46-1.4*bob,4.6,'#0A0B1C54');

    function leg(side) {
      const hip=side*10, foot=side*(14-23*(walking?cos(q):0));
      const lift=10*Math.max(0,side*sway), ankle=232-lift, rise=ankle-170-bob;
      // Bend the knee forward while keeping the foot on the floor during stance.
      const dx=foot-hip, len=Math.hypot(dx,rise);
      const bend=sqrt(Math.max(0,34*34-len*len/4));
      const kx=hip+dx/2+bend*rise/len, ky=170+bob+rise/2-bend*dx/len;
      const p=new Path2D(); p.moveTo(hip,170+bob); p.lineTo(kx,ky); p.lineTo(foot,ankle);
      paint(p,null,side>0?'#211E29':'#413847',old?13:16);
      group(foot,ankle,lift*.023,()=>{
        draw('M-8 -6H7Q9 -2 16 -1Q21 0 20 6H-8Z',ink);
        draw('M-7 6H19',null,old?edge:'#F4E6CD',2);
      });
    }
    leg(1); leg(-1);
    if(old) group(0,169+bob,.042*sway,()=>{
      cloth('M-28 -9Q-32 18 -45 50Q-10 62 44 51Q30 21 28 -9Z',-38,2,36,49);
      draw('M-3 -6L13 55L-18 54Z M19 0L35 53L23 55Z',shadow);
      draw('M-42 47Q-10 57 42 48',null,edge,1.5);
    });
    function sleeve(len,width,cuff) {
      c.save(); c.scale(width/16,len/38);
      cloth('M-12 -1C-10 -17 10 -17 12 -1L16 36Q1 42 -16 36Z',-15,5,14,35);
      draw('M-12 0Q-9 22 0 39L-16 36Z','#120A262F');
      if(cuff) draw('M-15 29Q0 34 15 29L16 36Q0 42 -16 36Z',old?'#E7C690':'#F1E2CA');
      c.restore();
    }
    function arm(back) {
      const sign=back?1:-1, wave=talk?sin(t*6+seed)*.24:0;
      const upper=back ? -.20-.98*reach+.12*bow : .13-.61*bow;
      const lower=back ? .35-2.04*reach+.55*bow : (old?-1.13:-.34)-.72*bow-(talk?.82:0);
      const a=upper+sign*sway*.61+.024*breath, b=lower+sign*sway*.61+wave;
      const x=sign*26, ex=x-34*sin(a), ey=118+34*cos(a);
      group(x,118,a,()=>sleeve(34,old?17:13,false));
      group(ex,ey,b,()=>{
        group(0,41,-b-.12,()=>{
          if(back && reach>.45) draw('M-4 -6Q3 -10 19 -8Q23 -5 19 -3L9 -2Q9 10 -4 7Z','#FFD99C');
          else oval(0,0,8,8,'#FFD6A1');
          oval(3,-4,5,3.3,'#FFE8B0');
        });
        sleeve(37,old?19:12,true);
      });
    }
    function torso() {
      draw('M-10 85H13V112H-10Z','#C98665');
      cloth('M-11 99L-28 105Q-37 107 -35 128L-29 176Q0 182 31 176L35 121Q36 106 22 103L12 99L3 116Z',-31,104,33,172);
      draw('M-32 108Q-6 152 29 166L29 175H-28Z',shadow);
      draw('M-11 98L5 114L12 98L22 103L6 141L-20 103Z','#FCE3B4');
      if(old) {
        draw('M-19 103L12 139L30 156V166L-25 106Z',ink);
        draw('M20 102L-18 158H-28L14 101Z',ink);
        draw('M15 102L-24 157M-20 108L2 133',null,edge,1.5);
        draw('M-31 154Q2 158 31 154V167Q0 171 -30 167Z',ink,edge);
        oval(11,162,7,7,edge); oval(11,162,4,4,'#497E72');
      } else {
        draw('M-16 101L5 137L-17 120L-14 115L-22 109Z M17 101L6 137L24 119L21 114L26 109Z',shadow);
        draw('M6 136V178M15 141H25',null,'#FFF4E387',1.5);
        [147,158,169].forEach(y=>oval(9,y,1.6,1.6,edge));
      }
    }
    function head() {
      oval(-2,55,41,37,light,'#F6D27D66');
      if(old && free) {
        draw('M-37 40Q-43 76 -49 112Q-24 110 -15 82L-8 54Z',hair);
        group(-39,39,.15*sin(3*t+seed),()=>draw('M0 0Q-14 17 -28 6Q-17 24 4 8Z','#BD4738'));
      }
      oval(-31,67,9,11,'#E5976A');
      draw('M-29 44C-26 23 26 21 35 47Q39 57 36 74C33 98 6 101 -12 91Q-30 84 -29 44Z',skin);
      draw('M-30 45C-10 48 11 38 17 33L36 51L36 42L11 22L-28 29Z','#88381E2B');
      draw('M-34 69Q-49 25 -10 16Q27 7 38 38L39 54Q21 46 15 31Q1 42 -24 45L-25 72L-30 62Z',light);
      if(old && court) {
        draw('M-40 28L-71 22L-69 30L-38 36M34 27L65 20L65 29L34 35',ink,edge);
        draw('M-39 40L-31 8Q-3 -7 28 7L37 39Q0 30 -39 40Z',light,edge,1.5);
        draw('M-34 27Q0 19 34 26',null,edge,2); oval(7,27,5,6,'#81BFA6',edge);
      } else if(old && !free) {
        oval(-9,13,17,12,light,'#F4D38F9F');
        draw('M-24 16L5 21L4 26L-24 22Z',edge);
        draw('M-32 13L10 23',null,'#F3CCA1',2); oval(-32,13,3,3,'#6DB397');
      } else if(old) {
        draw('M-43 34Q-12 -8 23 17Q-7 6 -37 41Z',light);
        draw('M-44 35Q0 20 37 33L38 41Q-4 29 -43 44Z','#B84C37',edge,.7);
      } else {
        draw('M-41 51Q-54 23 -22 10L-29 4Q-2 0 14 14L13 6Q42 15 38 48Q26 43 20 31Q-6 44 -41 51Z',light);
        draw('M-32 35Q-18 19 4 18',null,'#FCDEB43D',2);
      }
      const blink=(t*1.07+seed*.59+1.54)%3.55;
      const open=.07+.93*step(Math.abs(blink-.14)/.085);
      function eye(side) {
        group(side>0?25:-6,63,0,()=>{
          oval(0,12,6,3,happy?'#F6856D99':'#D757402B');
          group(0,surprised?-14:-10,side*(worried?.35:happy?.04:-.10),()=>{
            draw('M-7 0Q0 -3 7 0',null,ink,3.2);
          });
          if(happy) draw('M-6 1Q0 -6 6 1',null,ink,2.6);
          else {
            c.scale(1,open);
            if(surprised) oval(0,0,8,9,'#FFF8E6',ink,1.2);
            oval(1+sin(t*1.4+seed),0,3.3,surprised?5.6:4.6,ink);
            oval(2,-2,1.2,1.3,'#FFF8DE');
          }
        });
      }
      eye(-1); eye(1);
      if(!old && court) {
        for(const x of [-6,25]) oval(x,63,12,10,'#FFF9E62A',ink,2);
        draw('M6 62H13M-18 61L-30 59',null,ink,2);
      }
      draw('M11 63L14 71L10 72',null,'#B5654C',1.4);
      if(talk || surprised) {
        const mt=talk?1+4*Math.abs(sin(11*t)*cos(4*t)) : 5;
        oval(11,82,surprised?4:6,mt,'#662D31'); oval(11,82+.55*mt,3,.31*mt,'#E37760');
      } else group(11,82,0,()=>{
        draw(worried?'M-6 2Q0 -3 6 2':happy?'M-7 -1Q0 7 7 -1':'M-5 0Q0 1 5 0',null,'#7D3936',2);
      });
      if(old && court) {
        draw('M10 76Q3 73 -5 81Q3 81 10 76M11 76Q16 72 24 81Q16 81 11 76',hair);
        draw('M-2 90Q9 95 21 91L12 111Q0 104 -2 90',hair);
      }
    }
    group(0,169+bob,.47*bow+.045*reach+.018*sway,()=>{
      c.translate(0,-169);
      arm(true); torso(); arm(false);
      group(1,94,.13*bow+.027*breath+(worried?.06:surprised?-.09:0)+(talk?.034*sin(t*8):0),()=>{
        c.translate(-1,-94); head();
      });
    });
    c.restore();
  };
})();
