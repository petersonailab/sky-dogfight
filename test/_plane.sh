#!/bin/bash
# usage: _plane.sh out.png acId yaw pitch dist [w h frames] [extra js]  : one aircraft in the sky, camera around it
S=/tmp/claude-0/s/656522291114/scratchpad
python3 test/_look.py $S/$1 "
const D=Math.PI/180; document.getElementById('tabPractice').click(); df.UI.prefs.pBots=0; const d=df.AC_BY_ID['$2']; if(d.era==='prop') df.UI.prefs.acProp='$2'; else df.UI.prefs.acJet='$2'; df.UI.setEra(d.era); 
if (df.HD.lite()) {} else if (!['idf','zero'].includes('$2')) { const t=performance.now(); while((!df.HD.models['$2']||!df.HD.models.missiles)&&performance.now()-t<20000) await new Promise(r=>setTimeout(r,60)); }
document.getElementById('goBtn').click(); await new Promise(r=>setTimeout(r,60));
df.HUD.draw=()=>{df.HUD.clear()}; document.getElementById('ingame').style.display='none'; const me=df.Game.me; me.pos.set(500,2300,800); me.q.ident(); me.invUntil=0; me.vel.set(0,0,-220); me.speed=220;
df.Game.update=(dt,now)=>{ me.visual(dt,now); df.FX.update(dt); }; df.Input.apply=()=>{};
df.CAM.update=()=>{const C=df.R.cam, y=($3)*D, p=($4)*D, r=$5; C.pos.set(me.pos.x+Math.sin(y)*Math.cos(p)*r, me.pos.y+Math.sin(p)*r, me.pos.z+Math.cos(y)*Math.cos(p)*r); C.fov=40*D; C.near=0.5; C.far=70000; C.ox=C.oy=0; C.q.lookDir(new df.V3().subV(me.pos,C.pos).norm(), new df.V3(0,1,0));};
${9}
let n=0; while((df.AO.cur||df.AO.q.length)&&n++<400) await new Promise(r=>setTimeout(r,50));
" ${6:-960} ${7:-540} ${8:-10}
