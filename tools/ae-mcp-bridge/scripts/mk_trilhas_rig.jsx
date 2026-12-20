// Trilhas GG template comps: 1920x1080 60 fps, blue house BG (Ramp + faint Grid, 3D, far), optional faint trilha art
// (bgArt:true; rejected by the user, off by default), and the house camera rig (Null at [960,540,-2000] + Camera at [0,0,-1400]).
// $.global.RIG = {comps:[{name, dur}], folder}
(function(){
var R=$.global.RIG, out=[], ZOOM=2344.5466, P=[960,540,-2000], CAMOFF=1400;
function K(z){return (z-(P[2]-CAMOFF))/ZOOM;}
function find(n){for(var i=1;i<=app.project.numItems;i++){var it=app.project.item(i);if(it.name===n)return it;}return null;}
var fold=find(R.folder||"Trilhas GG comps"); if(!fold) fold=app.project.items.addFolder(R.folder||"Trilhas GG comps");
var DARK=[0.043,0.086,0.31], LIGHT=[0.08,0.33,0.82], TRAIL=[0.36,0.62,1.0];
for(var n=0;n<R.comps.length;n++){
  var cfg=R.comps[n], old=find(cfg.name); if(old&&old instanceof CompItem) old.remove();
  var c=app.project.items.addComp(cfg.name,1920,1080,1,cfg.dur,60); c.parentFolder=fold; c.bgColor=DARK;
  // background
  var bg=c.layers.addSolid(DARK,"BG Trilhas",1920,1080,1,cfg.dur); bg.threeDLayer=true; var ZB=1200, kb=K(ZB);
  bg.property("ADBE Transform Group").property("ADBE Position").setValue([960,540,ZB]); bg.property("ADBE Transform Group").property("ADBE Scale").setValue([400,400,100]);
  var ramp=bg.property("ADBE Effect Parade").addProperty("ADBE Ramp");
  ramp.property("ADBE Ramp-0001").setValue([660,300]); ramp.property("ADBE Ramp-0002").setValue(DARK.concat([1]));
  ramp.property("ADBE Ramp-0003").setValue([1260,780]); ramp.property("ADBE Ramp-0004").setValue(LIGHT.concat([1])); ramp.property("ADBE Ramp-0005").setValue(1);
  var grid=bg.property("ADBE Effect Parade").addProperty("ADBE Grid");
  try{grid.property("Size From").setValue(2);}catch(e){} try{grid.property("Width").setValue(28);}catch(e){} try{grid.property("Border").setValue(1.2);}catch(e){}
  try{grid.property("Color").setValue([1,1,1,1]);}catch(e){} try{grid.property("Opacity").setValue(9);}catch(e){} try{grid.property("Blending Mode").setValue(2);}catch(e){}
  // faint trilha art on the BG plane: OFF by default (user 2026-12-20: "take the trail drawing off the background")
  if(R.bgArt){
  var zt=ZB-10, kt=K(zt), pts=[[80,980],[520,760],[900,900],[1300,520],[1660,420],[1880,120]];
  var tr=c.layers.addShape(); tr.name="BG trilha"; tr.threeDLayer=true; tr.property("ADBE Transform Group").property("ADBE Anchor Point").setValue([0,0,0]); tr.property("ADBE Transform Group").property("ADBE Position").setValue([960,540,zt]);
  var vc=tr.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group").property("ADBE Vectors Group"), sh=new Shape(), v=[], it=[], ot=[];
  for(var i=0;i<pts.length;i++){var a=pts[Math.max(0,i-1)],b=pts[Math.min(pts.length-1,i+1)],tx=(b[0]-a[0])/6,ty=(b[1]-a[1])/6; v.push([(pts[i][0]-960)*kt,(pts[i][1]-540)*kt]); it.push([-tx*kt,-ty*kt]); ot.push([tx*kt,ty*kt]);}
  sh.vertices=v; sh.inTangents=it; sh.outTangents=ot; sh.closed=false; vc.addProperty("ADBE Vector Shape - Group").property("ADBE Vector Shape").setValue(sh);
  var st=vc.addProperty("ADBE Vector Graphic - Stroke"); st.property("ADBE Vector Stroke Color").setValue(TRAIL); st.property("ADBE Vector Stroke Width").setValue(10*kt); st.property("ADBE Vector Stroke Line Cap").setValue(2);
  var ds=st.property("ADBE Vector Stroke Dashes"); ds.addProperty("ADBE Vector Stroke Dash 1").setValue(26*kt); ds.addProperty("ADBE Vector Stroke Gap 1").setValue(20*kt);
  tr.property("ADBE Transform Group").property("ADBE Opacity").setValue(16);
  var ends=[pts[0],pts[pts.length-1]];
  for(var f=0;f<2;f++){var F=c.layers.addShape(); F.name="BG bandeira "+(f+1); F.threeDLayer=true; var g=F.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group").property("ADBE Vectors Group");
    var pole=g.addProperty("ADBE Vector Shape - Rect"); pole.property("ADBE Vector Rect Size").setValue([8*kt,90*kt]); pole.property("ADBE Vector Rect Position").setValue([0,-45*kt]);
    var tri=g.addProperty("ADBE Vector Shape - Group"), s2=new Shape(); s2.vertices=[[4*kt,-90*kt],[58*kt,-72*kt],[4*kt,-54*kt]]; s2.closed=true; tri.property("ADBE Vector Shape").setValue(s2);
    g.addProperty("ADBE Vector Graphic - Fill").property("ADBE Vector Fill Color").setValue(TRAIL);
    F.property("ADBE Transform Group").property("ADBE Anchor Point").setValue([0,0,0]); F.property("ADBE Transform Group").property("ADBE Position").setValue([960+(ends[f][0]-960)*kt,540+(ends[f][1]-540)*kt,zt-2]);
    F.property("ADBE Transform Group").property("ADBE Opacity").setValue(22);}
  }
  // camera rig
  var nul=c.layers.addNull(cfg.dur); nul.name="Camera Null"; nul.threeDLayer=true; nul.property("ADBE Transform Group").property("ADBE Anchor Point").setValue([0,0,0]); nul.property("ADBE Transform Group").property("ADBE Position").setValue(P);
  var cam=c.layers.addCamera("Camera",[960,540]); cam.autoOrient=AutoOrientType.NO_AUTO_ORIENT; cam.parent=nul;
  cam.property("ADBE Transform Group").property("ADBE Position").setValue([0,0,-CAMOFF]); cam.property("ADBE Camera Options Group").property("ADBE Camera Zoom").setValue(ZOOM);
  out.push(c.name+" "+cfg.dur);
}
app.project.save();
return JSON.stringify({status:"success",o:out});
})();
