#!/bin/bash
# full-resolution, no temporal accumulation: the true cloud shape
S=/tmp/claude-0/s/656522291114/scratchpad
python3 test/_look.py $S/$1 "
document.getElementById('tabPractice').click(); df.UI.prefs.pBots=0; document.getElementById('goBtn').click(); df.GFX.cloudDiv=${11:-1}; df.GFX.cloudSteps=${12:-110};
df.HUD.draw=()=>{df.HUD.clear()}; document.getElementById('ingame').style.display='none'; df.Game.update=()=>{};
const D=Math.PI/180; df.CAM.update=()=>{const C=df.R.cam; C.pos.set($2,$3,$4); C.fov=$7*D; C.near=1; C.far=70000; C.ox=C.oy=0; C.q.axisAngle(0,1,0,-($5)*D).mul(new df.Q().axisAngle(1,0,0,$6*D)); if(${13:-1}) df.Clouds.fresh=true;};
df.Game.me.pos.set(0,-500,0);
" ${8:-960} ${9:-540} ${10:-2}
