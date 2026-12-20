// G0 cards for the trilhas GG (3840x2160, transparent; the user animates them with Smooth In/Out Text, scaled 50 %).
// Yellow rounded box (10 px stroke) with a dark-blue translucent fill + yellow Lato Black UPPERCASE term, centred. No glow.
// $.global.G0 = {cards:[{name, text}], folder}
(function(){
var G=$.global.G0, out=[], YEL=[1,0.8,0.01], DARK=[0.03,0.07,0.25];
function find(n){for(var i=1;i<=app.project.numItems;i++){var it=app.project.item(i);if(it.name===n)return it;}return null;}
var fold=find(G.folder||"Trilhas GG cards"); if(!fold) fold=app.project.items.addFolder(G.folder||"Trilhas GG cards");
for(var n=0;n<G.cards.length;n++){
  var cfg=G.cards[n], old=find(cfg.name); if(old&&old instanceof CompItem) old.remove();
  var c=app.project.items.addComp(cfg.name,3840,2160,1,10,60); c.parentFolder=fold;
  var T=c.layers.addText(cfg.text); T.name=cfg.text; var tp=T.property("ADBE Text Properties").property("ADBE Text Document"), d=tp.value;
  d.font="Lato-Black"; d.fontSize=170; d.fillColor=YEL; d.applyFill=true; d.applyStroke=false; d.tracking=15; d.justification=ParagraphJustification.CENTER_JUSTIFY; tp.setValue(d);
  var r=T.sourceRectAtTime(0,false); T.property("ADBE Transform Group").property("ADBE Anchor Point").setValue([r.left+r.width/2, r.top+r.height/2]);
  T.property("ADBE Transform Group").property("ADBE Position").setValue([1920,1080]);
  var B=c.layers.addShape(); B.name="Caixa"; B.moveAfter(T); var g=B.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group").property("ADBE Vectors Group");
  var rc=g.addProperty("ADBE Vector Shape - Rect"); rc.property("ADBE Vector Rect Size").setValue([r.width+320, r.height+190]); rc.property("ADBE Vector Rect Roundness").setValue(44);
  var fl=g.addProperty("ADBE Vector Graphic - Fill"); fl.property("ADBE Vector Fill Color").setValue(DARK); fl.property("ADBE Vector Fill Opacity").setValue(78);
  var st=g.addProperty("ADBE Vector Graphic - Stroke"); st.property("ADBE Vector Stroke Color").setValue(YEL); st.property("ADBE Vector Stroke Width").setValue(10);
  B.property("ADBE Transform Group").property("ADBE Position").setValue([1920,1080]);
  out.push(cfg.name+" w "+Math.round(r.width+320));
}
app.project.save(); return JSON.stringify({status:"success",o:out});
})();
