"""
Generador del canvas HTML del reloj CURREN.

Los datos calculados por Python se inyectan como bloque JS al inicio del script.
El canvas gestiona su propio bucle RAF a 60fps sin necesidad de reload.

ACCESIBILIDAD (WCAG 2.1):
  - role="img" + aria-label en el canvas
  - aria-live="polite" en el indicador de zona
  - Elemento sr-only con hora digital para lectores de pantalla
  - Contraste mínimo AA para textos informativos
"""
import json


# ═══════════════════════════════════════════════════════════
#  Template HTML  (raw string — los {} de JS son literales)
#  Placeholder  /*PYTHON_DATA*/  se reemplaza en runtime
# ═══════════════════════════════════════════════════════════
_TEMPLATE = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>CURREN Chronograph</title>
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;500;600;700;900&display=swap" rel="stylesheet">
<style>
*{margin:0;padding:0;box-sizing:border-box;}
html,body{
  width:100%;height:100%;
  display:flex;flex-direction:column;
  align-items:center;justify-content:center;
  overflow:hidden;font-family:'Orbitron',monospace;
  transition:background .8s;
  padding:0;margin:0;
}
body.modo-dia{
  background:radial-gradient(ellipse at 35% 25%,#e8dfc0 0%,#d4c89a 50%,#c0b080 100%);
}
body.modo-noche{
  background:radial-gradient(ellipse at 35% 25%,#0d1628 0%,#060a14 50%,#020508 100%);
}
/* ── Barra superior ── */
#topbar{
  position:fixed;top:0;left:0;right:0;
  display:flex;justify-content:space-between;align-items:center;
  padding:8px 16px;z-index:200;
}
.brand{font-size:8px;letter-spacing:3px;color:#d4af37;opacity:.6;}
#modo-btns{display:flex;gap:5px;}
.mbtn{
  background:transparent;border:1px solid #d4af37;
  color:#d4af37;font-family:'Orbitron',monospace;
  font-size:7px;letter-spacing:2px;padding:4px 10px;
  cursor:pointer;transition:all .2s;
}
.mbtn.active{background:#d4af37;color:#020508;}
.mbtn:hover{background:rgba(212,175,55,.2);}
/* ── Lector de pantalla only ── */
.sr-only{
  position:absolute;width:1px;height:1px;padding:0;margin:-1px;
  overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0;
}
/* ── Resto del UI ── */
#api-badge{
  position:fixed;bottom:6px;left:50%;transform:translateX(-50%);
  font-size:7px;letter-spacing:2px;color:rgba(212,175,55,.45);
  z-index:200;white-space:nowrap;
}
#panel{
  position:fixed;bottom:24px;right:12px;
  background:rgba(8,12,22,.96);border:1px solid #d4af37;
  padding:12px;width:192px;z-index:100;
  box-shadow:0 0 28px rgba(212,175,55,.15);
}
body.modo-dia #panel{background:rgba(240,230,200,.97);}
#panel h3{color:#d4af37;font-size:9px;letter-spacing:3px;margin-bottom:10px;}
.tr{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;}
.tl{color:rgba(212,175,55,.7);font-size:8px;letter-spacing:1px;}
.ts{
  background:#0a1020;border:1px solid rgba(212,175,55,.4);
  color:#d4af37;font-family:'Orbitron',monospace;
  font-size:7px;padding:3px 4px;outline:none;cursor:pointer;
}
body.modo-dia .ts{background:#e8dfc0;color:#7a5010;}
/* ── Responsive breakpoints ── */
@media(max-width:480px){
  #panel{display:none;}
  #topbar{padding:4px 8px;}
  .brand{display:none;}
}
@media(min-width:481px) and (max-width:767px){
  #panel{width:160px;padding:8px;right:6px;bottom:8px;}
  #panel h3{font-size:8px;}
  .ts{font-size:6px;}
  .tb{font-size:7px;padding:4px;}
}
</style>
</head>
<body class="modo-dia">

<div id="topbar" role="banner">
  <span class="brand">CURREN CHRONOGRAPH — DDD EDITION</span>
  <div id="modo-btns" role="group" aria-label="Modo de visualización">
    <button class="mbtn active" id="btn-dia"   onclick="setModo('dia')"
            aria-pressed="true">&#9728; DI&#193;A</button>
    <button class="mbtn"        id="btn-noche" onclick="setModo('noche')"
            aria-pressed="false">&#9789; NOCHE</button>
  </div>
</div>

<!-- Descripción para lectores de pantalla -->
<span class="sr-only" id="sr-desc" aria-live="polite">
  Reloj analógico CURREN Chronograph
</span>

<!-- WCAG 2.1: role="img" con aria-label descriptivo -->
<canvas id="c"
  role="img"
  aria-label="Reloj analógico CURREN Chronograph"
  aria-describedby="sr-desc"
  tabindex="0">
</canvas>

<div id="panel" role="complementary" aria-label="Ajustes del reloj">
  <h3>Tweaks</h3>
  <div class="tr">
    <span class="tl" id="lbl-dial">ESFERA</span>
    <select class="ts" id="tw-dial" onchange="TW.dial=this.value"
            aria-labelledby="lbl-dial">
      <option value="champan">CHAMP&#193;N</option>
      <option value="navy">AZUL MARINO</option>
      <option value="negro">NEGRO</option>
    </select>
  </div>
  <div class="tr">
    <span class="tl" id="lbl-acc">ACENTO</span>
    <select class="ts" id="tw-acc" onchange="TW.accent=this.value"
            aria-labelledby="lbl-acc">
      <option value="gold">ORO</option>
      <option value="rose">ORO ROSA</option>
      <option value="silver">PLATEADO</option>
    </select>
  </div>
  <div class="tr">
    <span class="tl" id="lbl-lume">LUMINIS.</span>
    <select class="ts" id="tw-lume" onchange="TW.lume=this.value"
            aria-labelledby="lbl-lume">
      <option value="on">ACTIVADA</option>
      <option value="off">DESACTIVADA</option>
    </select>
  </div>
  <div class="tr">
    <span class="tl" id="lbl-sw">2DA MANO</span>
    <select class="ts" id="tw-sw" onchange="TW.sweep=this.value"
            aria-labelledby="lbl-sw">
      <option value="tick">TICTAC</option>
    </select>
  </div>
  <div style="margin-bottom:8px;">
    <div class="tl" style="margin-bottom:4px;" id="lbl-tz">ZONA HORARIA</div>
    <select class="ts" id="tw-tz" onchange="cambiarZona(this.value)"
            style="width:100%" aria-labelledby="lbl-tz"></select>
  </div>
</div>

<div id="api-badge" role="status" aria-live="off">
  <span id="api-txt">PYTHON DDD · cargando...</span>
</div>

<script>
/*PYTHON_DATA*/

/* ═══════════════════════════════════════════════
   SETUP CANVAS — responsive
═══════════════════════════════════════════════ */
const CV  = document.getElementById('c');
const CX2 = CV.getContext('2d');
const W = 540, H = 580;
CV.width = W; CV.height = H;

function getBreakpoint(){
  const w = window.innerWidth;
  if(w < 480) return 'xs';
  if(w < 768) return 'sm';
  if(w < 1024) return 'md';
  return 'lg';
}
function resize(){
  const bp = getBreakpoint();
  const maxW = bp === 'xs' ? innerWidth : bp === 'sm' ? innerWidth * .85 : innerWidth;
  const s = Math.min(maxW / W, innerHeight / H) * (bp === 'xs' ? .98 : .94);
  CV.style.width  = (W * s) + 'px';
  CV.style.height = (H * s) + 'px';
}
resize(); addEventListener('resize', resize);

/* ═══════════════════════════════════════════════
   ESTADO GLOBAL
═══════════════════════════════════════════════ */
let PY = {
  ang_hora:       DATOS_PY.ang_hora,
  ang_minuto:     DATOS_PY.ang_minuto,
  ang_segundo:    DATOS_PY.ang_segundo,
  ang_24h:        DATOS_PY.ang_24h,
  dia_num:        DATOS_PY.dia_num,
  fecha_completa: DATOS_PY.fecha_completa,
  zona_abrev:     DATOS_PY.zona_abrev,
  offset:         DATOS_PY.offset,
  timestamp:      DATOS_PY.timestamp,
};

let REF = { local: REF_PERF, server: DATOS_PY.timestamp };
let CUR = { angHor: PY.ang_hora, angMin: PY.ang_minuto,
            angSeg: PY.ang_segundo, ang24: PY.ang_24h };

let TW   = { dial:'negro', accent:'gold', lume:'on', sweep:'tick' };
let MODO = 'dia';

const WX=W/2, WY=302;
const RD=178, RB=RD+22, RC=RD+38;

/* ═══════════════════════════════════════════════
   ZONA + ACCESIBILIDAD
═══════════════════════════════════════════════ */
function actualizarZona(){
  const sr = document.getElementById('sr-desc');
  document.getElementById('api-txt').textContent =
    'PYTHON DDD · ' + PY.fecha_completa + ' · ' + (PY.zona_abrev||'--');
  if(sr && !sr._init){
    sr._init = true;
    sr.textContent = 'Reloj analógico CURREN. Zona: ' +
      (PY.zona_abrev||'LOCAL') + '. ' + PY.fecha_completa;
  }
}
actualizarZona();

/* ═══════════════════════════════════════════════
   INTERPOLACIÓN  (performance.now())
═══════════════════════════════════════════════ */
function getAngulos(now){
  const el = (now - REF.local) / 1000;
  return {
    angHor: (PY.ang_hora    + el * (0.5 / 60)) % 360,
    angMin: (PY.ang_minuto  + el * 0.1)        % 360,
    angSeg: (PY.ang_segundo + el * 6)          % 360,
    ang24:  (PY.ang_24h     + el * (15 / 3600))% 360,
  };
}

/* ═══════════════════════════════════════════════
   EASING  factor 0.22
═══════════════════════════════════════════════ */
function easeAngle(cur, tgt, f){
  let diff = ((tgt - cur) % 360 + 360) % 360;
  if(diff > 180) diff -= 360;
  return (cur + diff * f + 360) % 360;
}

/* ═══════════════════════════════════════════════
   PALETAS
═══════════════════════════════════════════════ */
const ACCENTS = {
  gold:   {base:'#d4af37',light:'#f0d060',dark:'#8a6810',rose:'#c47840'},
  rose:   {base:'#c4825a',light:'#e8a070',dark:'#7a4020',rose:'#e09060'},
  silver: {base:'#c0c0c0',light:'#e8e8e8',dark:'#707070',rose:'#a0a0b0'},
};
const DIALS = {
  champan:{d0:'#e8dfc0',d1:'#d4c89a',d2:'#c0b080',d3:'#a89060'},
  navy:   {d0:'#1e345a',d1:'#112042',d2:'#0c1838',d3:'#07102a'},
  negro:  {d0:'#2a2a2a',d1:'#1a1a1a',d2:'#111111',d3:'#080808'},
};
const G = () => ACCENTS[TW.accent];
const D = () => DIALS[TW.dial];

/* ═══════════════════════════════════════════════
   UTILIDADES
═══════════════════════════════════════════════ */
const ctx = CX2;
function arc(x,y,r){ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);}
function rad(deg){return (deg-90)*Math.PI/180;}
function pol(cx,cy,r,deg){const a=rad(deg);return[cx+r*Math.cos(a),cy+r*Math.sin(a)];}
function rrect(x,y,w,h,r){
  ctx.beginPath();
  ctx.moveTo(x+r,y);ctx.lineTo(x+w-r,y);ctx.arc(x+w-r,y+r,r,-Math.PI/2,0);
  ctx.lineTo(x+w,y+h-r);ctx.arc(x+w-r,y+h-r,r,0,Math.PI/2);
  ctx.lineTo(x+r,y+h);ctx.arc(x+r,y+h-r,r,Math.PI/2,Math.PI);
  ctx.lineTo(x,y+r);ctx.arc(x+r,y+r,r,Math.PI,-Math.PI/2);
  ctx.closePath();
}

/* ═══════════════════════════════════════════════
   MODO DÍA / NOCHE
═══════════════════════════════════════════════ */
function setModo(m){
  MODO = m;
  document.body.className = 'modo-' + m;
  const bd = document.getElementById('btn-dia');
  const bn = document.getElementById('btn-noche');
  bd.className = 'mbtn' + (m === 'dia' ? ' active' : '');
  bn.className = 'mbtn' + (m === 'noche' ? ' active' : '');
  bd.setAttribute('aria-pressed', m === 'dia' ? 'true' : 'false');
  bn.setAttribute('aria-pressed', m === 'noche' ? 'true' : 'false');
  TW.dial = 'negro';
  document.getElementById('tw-dial').value = TW.dial;
}

async function initZonas(){
  try {
    const r = await fetch((API_URL||'http://localhost:5001') + '/api/v1/zonas');
    const j = await r.json();
    if(j.status !== 'ok') return;
    const sel = document.getElementById('tw-tz');
    if(!sel) return;
    const opt0 = document.createElement('option');
    opt0.value = ''; opt0.textContent = 'LOCAL';
    if(ZONA_ACTIVA_INIT === '') opt0.selected = true;
    sel.appendChild(opt0);
    Object.entries(j.data.zonas).forEach(([region, lista]) => {
      const grp = document.createElement('optgroup');
      grp.label = region;
      lista.forEach(([tz_id, label]) => {
        const opt = document.createElement('option');
        opt.value = tz_id;
        opt.textContent = label.trim();
        if(tz_id === ZONA_ACTIVA_INIT) opt.selected = true;
        grp.appendChild(opt);
      });
      sel.appendChild(grp);
    });
  } catch(e){ console.warn('initZonas', e); }
}

async function cambiarZona(tz){
  try {
    const url = (API_URL||'http://localhost:5001') + '/api/v1/hora' +
                (tz ? '?tz=' + encodeURIComponent(tz) : '');
    const r = await fetch(url);
    const j = await r.json();
    if(j.status !== 'ok') return;
    const d = j.data;
    PY.ang_hora       = d.ang_hora;
    PY.ang_minuto     = d.ang_minuto;
    PY.ang_segundo    = d.ang_segundo;
    PY.ang_24h        = d.ang_24h;
    PY.dia_num        = d.dia_num;
    PY.fecha_completa = d.fecha_completa;
    PY.zona_abrev     = d.zona_abrev;
    PY.offset         = d.offset;
    PY.timestamp      = d.timestamp;
    REF = { local: performance.now(), server: d.timestamp };
    CUR = { angHor: d.ang_hora, angMin: d.ang_minuto,
            angSeg: d.ang_segundo, ang24: d.ang_24h };
    actualizarZona();
  } catch(e){ console.warn('cambiarZona', e); }
}

/* ═══════════════════════════════════════════════
   DIBUJO: CORREA
═══════════════════════════════════════════════ */
function drawStrap(){
  const sw=120;
  const c1=MODO==='dia'?'#8a6030':'#09152a';
  const c2=MODO==='dia'?'#b07840':'#1b3060';
  const c3=MODO==='dia'?'#c89050':'#1e3572';
  const g=ctx.createLinearGradient(WX-sw/2,0,WX+sw/2,0);
  g.addColorStop(0,c1);g.addColorStop(.15,c2);g.addColorStop(.5,c3);
  g.addColorStop(.85,c2);g.addColorStop(1,c1);
  ctx.fillStyle=g;
  rrect(WX-sw/2,0,sw,WY-RC+8,8);ctx.fill();
  rrect(WX-sw/2,WY+RC-8,sw,60,0);ctx.fill();
}

/* ═══════════════════════════════════════════════
   DIBUJO: CAJA
═══════════════════════════════════════════════ */
function drawCase(){
  ctx.shadowColor='rgba(0,0,0,.9)';ctx.shadowBlur=40;ctx.shadowOffsetY=10;
  const g=ctx.createRadialGradient(WX-RC*.3,WY-RC*.3,0,WX,WY,RC*1.15);
  g.addColorStop(0,'#f0d068');g.addColorStop(.25,'#d4a830');
  g.addColorStop(.55,'#a07820');g.addColorStop(.85,'#7a5a10');g.addColorStop(1,'#503808');
  ctx.fillStyle=g;arc(WX,WY,RC);ctx.fill();
  ctx.shadowBlur=0;ctx.shadowOffsetY=0;
}

/* ═══════════════════════════════════════════════
   DIBUJO: BISEL
═══════════════════════════════════════════════ */
function drawBezel(){
  const g=ctx.createLinearGradient(WX-RB,WY-RB,WX+RB,WY+RB);
  if(MODO==='dia'){
    g.addColorStop(0,'#e8d090');g.addColorStop(.4,'#d4bc70');
    g.addColorStop(.7,'#c0a050');g.addColorStop(1,'#a08030');
  } else {
    g.addColorStop(0,'#263d72');g.addColorStop(.4,'#1a2e60');
    g.addColorStop(.7,'#101f48');g.addColorStop(1,'#0a1535');
  }
  ctx.fillStyle=g;arc(WX,WY,RB);ctx.fill();
  [RB,RB-5].forEach((r,i)=>{
    const rg=ctx.createLinearGradient(WX-r,WY-r,WX+r,WY+r);
    rg.addColorStop(0,'#f0d060');rg.addColorStop(.3,'#c89820');
    rg.addColorStop(.6,'#e8c050');rg.addColorStop(1,'#987010');
    ctx.strokeStyle=rg;ctx.lineWidth=i?1:3.5;arc(WX,WY,r);ctx.stroke();
  });
  for(let i=0;i<60;i++){
    const deg=i*6,maj=i%5===0;
    const [x1,y1]=pol(WX,WY,RB-2,deg);
    const [x2,y2]=pol(WX,WY,maj?RB-13:RB-6,deg);
    ctx.strokeStyle=maj?'#f0d060':'rgba(212,175,55,.35)';
    ctx.lineWidth=maj?2:.8;
    ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke();
    if(maj){
      const [nx,ny]=pol(WX,WY,RB-20,deg);
      ctx.save();ctx.translate(nx,ny);ctx.rotate(deg*Math.PI/180);
      ctx.fillStyle=i%15===0?'#f0d060':'rgba(212,175,55,.65)';
      ctx.font=(i%15===0?'bold 9':'7')+"px 'Orbitron',monospace";
      ctx.textAlign='center';ctx.textBaseline='middle';
      if(i!==5&&i!==10&&i!==15&&i!==20&&i!==25&&i!==30&&i!==35&&i!==40&&i!==45&&i!==50&&i!==55&&i!==0) ctx.fillText(i,0,0);
      ctx.restore();
    }
  }
}

/* ═══════════════════════════════════════════════
   DIBUJO: ESFERA
═══════════════════════════════════════════════ */
function drawDial(){
  const dc=D();
  const g=ctx.createRadialGradient(WX-50,WY-55,15,WX,WY,RD);
  g.addColorStop(0,dc.d0);g.addColorStop(.35,dc.d1);
  g.addColorStop(.7,dc.d2);g.addColorStop(1,dc.d3);
  ctx.fillStyle=g;arc(WX,WY,RD);ctx.fill();
  ctx.save();arc(WX,WY,RD);ctx.clip();
  ctx.strokeStyle='rgba(0,0,0,.04)';ctx.lineWidth=.5;
  for(let x=WX-RD;x<=WX+RD;x+=9){ctx.beginPath();ctx.moveTo(x,WY-RD);ctx.lineTo(x,WY+RD);ctx.stroke();}
  for(let y=WY-RD;y<=WY+RD;y+=9){ctx.beginPath();ctx.moveTo(WX-RD,y);ctx.lineTo(WX+RD,y);ctx.stroke();}
  ctx.restore();
  ctx.strokeStyle='rgba(212,175,55,.3)';ctx.lineWidth=1;arc(WX,WY,RD-1);ctx.stroke();
  ctx.strokeStyle='rgba(212,175,55,.12)';arc(WX,WY,RD-7);ctx.stroke();
}

/* ═══════════════════════════════════════════════
   DIBUJO: MARCADORES DE HORA
   Usa MARCADORES_PY (lista circular doble serializada)
   Resalta la hora actual con glow dorado
═══════════════════════════════════════════════ */
function drawMarkers(angHor){
  const g = G();
  // Hora actual como entero 1-12 para resaltar el marcador activo
  const horaActual = Math.floor(((angHor % 360) / 30) + 0.5) % 12 || 12;

  MARCADORES_PY.forEach(function(mk){
    const deg     = mk.angle_deg;
    const activo  = mk.hour === horaActual;
    const baseClr = activo ? g.light : g.base;
    const blur    = activo ? 18 : 0;

    if(mk.hour===12||mk.hour===6){
      const [nx,ny]=pol(WX,WY,RD*.72,deg);
      ctx.font='900 '+(mk.hour===12?28:34)+"px 'Orbitron',monospace";
      ctx.textAlign='center';ctx.textBaseline='middle';
      ctx.shadowColor=baseClr;ctx.shadowBlur=blur||12;
      ctx.fillStyle=baseClr;ctx.fillText(mk.label,nx,ny);ctx.shadowBlur=0;
    } else {
      const [x1,y1]=pol(WX,WY,RD*.9,deg);
      const [x2,y2]=pol(WX,WY,RD*.79,deg);
      ctx.shadowColor=baseClr;ctx.shadowBlur=blur;
      ctx.strokeStyle=baseClr;
      ctx.lineWidth=activo?3.5:2.5;ctx.lineCap='round';
      ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke();
      ctx.shadowBlur=0;
    }
  });

  // Marcadores de minuto
  for(let m=0;m<60;m++){
    if(m%5===0) continue;
    const [x1,y1]=pol(WX,WY,RD*.9,m*6);
    const [x2,y2]=pol(WX,WY,RD*.86,m*6);
    ctx.strokeStyle='rgba(212,175,55,.22)';ctx.lineWidth=.7;
    ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke();
  }
}

/* ═══════════════════════════════════════════════
   DIBUJO: MARCA
═══════════════════════════════════════════════ */
function drawBrand(){
  const g=G();
  ctx.textAlign='center';ctx.textBaseline='middle';
  ctx.font="900 22px 'Orbitron',monospace";
  ctx.shadowColor=g.base;ctx.shadowBlur=16;
  ctx.fillStyle=g.base;ctx.fillText('CURREN',WX,WY-RD*.3);ctx.shadowBlur=0;
  ctx.font="500 7px 'Orbitron',monospace";
  ctx.fillStyle='rgba(212,175,55,.55)';
  ctx.fillText('C H R O N O G R A P H',WX,WY-RD*.16);
  ctx.font="400 5.5px 'Orbitron',monospace";
  ctx.fillStyle='rgba(212,175,55,.2)';
  ctx.fillText('PYTHON DDD EDITION',WX,WY+RD*.58);
}

/* ═══════════════════════════════════════════════
   DIBUJO: VENTANA FECHA
═══════════════════════════════════════════════ */
function drawDate(){
  const dx=WX+RD*.62,dy=WY,dw=25,dh=17;
  ctx.fillStyle='#122012';rrect(dx-dw/2,dy-dh/2,dw,dh,2);ctx.fill();
  ctx.strokeStyle=G().base;ctx.lineWidth=1.5;ctx.stroke();
  ctx.fillStyle='#80ff70';
  ctx.font="bold 9.5px 'Orbitron',monospace";
  ctx.textAlign='center';ctx.textBaseline='middle';
  ctx.fillText((PY.dia_num||new Date().getDate()).toString().padStart(2,'0'),dx,dy);
}

/* ═══════════════════════════════════════════════
   DIBUJO: MANECILLAS
═══════════════════════════════════════════════ */
function drawHand(deg,len,w,color,tail,lume){
  const r=rad(deg);
  const px=-Math.sin(r),py=Math.cos(r);
  const tx=WX-tail*Math.cos(r),ty=WY-tail*Math.sin(r);
  const hx=WX+len*Math.cos(r),hy=WY+len*Math.sin(r);
  ctx.shadowColor=color;ctx.shadowBlur=12;
  ctx.fillStyle=color;
  const w2=w,w1=w*.4;
  ctx.beginPath();
  ctx.moveTo(hx+px*w1,hy+py*w1);ctx.lineTo(hx-px*w1,hy-py*w1);
  ctx.lineTo(WX-px*w2,WY-py*w2);ctx.lineTo(tx-px*(w1*.7),ty-py*(w1*.7));
  ctx.lineTo(tx+px*(w1*.7),ty+py*(w1*.7));ctx.lineTo(WX+px*w2,WY+py*w2);
  ctx.closePath();ctx.fill();
  if(lume&&TW.lume==='on'){
    const lx1=WX+len*.45*Math.cos(r),ly1=WY+len*.45*Math.sin(r);
    const lx2=WX+len*.85*Math.cos(r),ly2=WY+len*.85*Math.sin(r);
    const lw=w1*.65;
    ctx.shadowColor='rgba(180,255,100,.6)';ctx.shadowBlur=8;
    ctx.fillStyle='rgba(195,240,140,.92)';
    ctx.beginPath();
    ctx.moveTo(lx2+px*lw,ly2+py*lw);ctx.lineTo(lx2-px*lw,ly2-py*lw);
    ctx.lineTo(lx1-px*lw,ly1-py*lw);ctx.lineTo(lx1+px*lw,ly1+py*lw);
    ctx.closePath();ctx.fill();
  }
  ctx.shadowBlur=0;
}
function drawHands(angHor,angMin,angSeg){
  const g=G();
  let sDeg=angSeg;
  if(TW.sweep==='tick') sDeg=Math.floor(angSeg/6)*6;
  drawHand(angHor,RD*.52,6,g.base,RD*.12,true);
  drawHand(angMin,RD*.73,4,g.base,RD*.14,true);
  const sr=rad(sDeg);
  ctx.shadowColor=g.rose;ctx.shadowBlur=10;
  ctx.strokeStyle=g.rose;ctx.lineWidth=1.5;ctx.lineCap='round';
  ctx.beginPath();
  ctx.moveTo(WX-RD*.22*Math.cos(sr),WY-RD*.22*Math.sin(sr));
  ctx.lineTo(WX+RD*.83*Math.cos(sr),WY+RD*.83*Math.sin(sr));
  ctx.stroke();
  ctx.fillStyle=g.rose;
  arc(WX-RD*.15*Math.cos(sr),WY-RD*.15*Math.sin(sr),5.5);ctx.fill();
  ctx.shadowBlur=0;
  const cg=ctx.createRadialGradient(WX-2,WY-2,0,WX,WY,10);
  cg.addColorStop(0,g.light);cg.addColorStop(1,g.dark);
  ctx.fillStyle=cg;arc(WX,WY,10);ctx.fill();
  ctx.strokeStyle='rgba(0,0,0,.7)';ctx.lineWidth=1;arc(WX,WY,10);ctx.stroke();
  ctx.fillStyle='#0a0a0a';arc(WX,WY,3);ctx.fill();
}

/* ═══════════════════════════════════════════════
   DIBUJO: CORONA
═══════════════════════════════════════════════ */
function drawCrown(){
  const crX=WX+RC+2,crY=WY;
  const g=ctx.createLinearGradient(crX,0,crX+16,0);
  g.addColorStop(0,G().light);g.addColorStop(.5,G().base);g.addColorStop(1,G().dark);
  ctx.fillStyle=g;rrect(crX,crY-9,16,18,4);ctx.fill();
  ctx.strokeStyle='rgba(0,0,0,.28)';ctx.lineWidth=.9;
  for(let i=0;i<6;i++){
    const ky=crY-7.5+i*2.7;
    ctx.beginPath();ctx.moveTo(crX+2,ky);ctx.lineTo(crX+14,ky);ctx.stroke();
  }
}

/* ═══════════════════════════════════════════════
   BUCLE PRINCIPAL — 60fps
═══════════════════════════════════════════════ */
function draw(now){
  ctx.clearRect(0,0,W,H);
  const TGT = getAngulos(now);
  const f   = 0.22;
  CUR.angHor = easeAngle(CUR.angHor, TGT.angHor, f);
  CUR.angMin = easeAngle(CUR.angMin, TGT.angMin, f);
  CUR.angSeg = easeAngle(CUR.angSeg, TGT.angSeg, f);
  CUR.ang24  = easeAngle(CUR.ang24,  TGT.ang24,  f);

  drawStrap();
  drawCase();
  drawBezel();
  drawDial();
  drawMarkers(CUR.angHor);
  drawBrand();
  drawDate();
  drawHands(CUR.angHor, CUR.angMin, CUR.angSeg);
  drawCrown();

  requestAnimationFrame(draw);
}
draw._lastSec = -1;

setModo(MODO_INIT);
initZonas();
requestAnimationFrame(draw);
</script>
</body>
</html>"""


# ═══════════════════════════════════════════════════════════
#  Función pública
# ═══════════════════════════════════════════════════════════
def generate_clock_html(clock_data: dict,
                        chrono_angle: float,
                        chrono_display: str,
                        chrono_running: bool,
                        mode: str,
                        markers: list,
                        api_url: str = '',
                        active_timezone: str = '') -> str:
    """
    Returns the complete HTML for the clock canvas.

    Parameters
    ----------
    clock_data       Angles and metadata calculated by Python.
    chrono_angle     Current angle of the chronograph hand (degrees).
    chrono_display   Formatted string 'MM:SS.cc'.
    chrono_running   True if the chronograph is running.
    mode             'dia' | 'noche'
    markers          List of dicts serialized from CircularDoublyLinkedList.
    api_url          Base URL of the REST API (optional, e.g. 'http://localhost:5001').
    active_timezone  Currently active IANA timezone string.
    """
    datos_py    = clock_data
    marcadores  = markers
    modo        = mode
    zona_activa = active_timezone
    datos_json      = json.dumps({
        'ang_hora':       datos_py.get('ang_hora',       0),
        'ang_minuto':     datos_py.get('ang_minuto',     0),
        'ang_segundo':    datos_py.get('ang_segundo',    0),
        'ang_24h':        datos_py.get('ang_24h',        0),
        'dia_num':        datos_py.get('dia_num',        1),
        'fecha_completa': datos_py.get('fecha_completa', '--'),
        'zona_abrev':     datos_py.get('zona_abrev',    '--'),
        'offset':         datos_py.get('offset',         ''),
        'timestamp':      datos_py.get('timestamp',      0),
    })
    marcadores_json  = json.dumps(list(marcadores))
    modo_safe        = modo if modo in ('dia', 'noche') else 'dia'
    api_url_safe     = str(api_url).replace("'", '')
    zona_activa_safe = str(zona_activa).replace("'", '')
    data_block = (
        f"const DATOS_PY             = {datos_json};\n"
        f"const MARCADORES_PY        = {marcadores_json};\n"
        f"const REF_PERF             = performance.now();\n"
        f"const MODO_INIT            = '{modo_safe}';\n"
        f"const API_URL              = '{api_url_safe}';\n"
        f"const ZONA_ACTIVA_INIT     = '{zona_activa_safe}';\n"
    )

    return _TEMPLATE.replace('/*PYTHON_DATA*/', data_block, 1)