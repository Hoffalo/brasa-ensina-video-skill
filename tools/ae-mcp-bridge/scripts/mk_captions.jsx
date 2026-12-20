// Burned-in captions as one AE comp (Premiere's caption styling is not scriptable, so captions are built here and
// placed in Premiere through Dynamic Link). One text layer per caption block, trimmed to its in/out.
// $.global.CAP = {file, name, w, h, fps, dur, font, size, leading, bottom, stroke, folder}
// file: JSON [{t0, t1, lines:[...]}] in sequence seconds. Style (user, Trilhas GG): Lato Italic, white fill, black
// border. AE centres the stroke on the glyph edge, so stroke = 2x the visible border with the fill drawn over it.
(function () {
    var C = $.global.CAP;
    var f = new File(C.file);
    f.encoding = "UTF-8";
    f.open("r");
    var cues = eval("(" + f.read() + ")");
    f.close();

    app.beginUndoGroup("Legendas");
    var folder = null, comp = null;
    for (var i = 1; i <= app.project.numItems; i++) {
        var it = app.project.item(i);
        if (it instanceof FolderItem && it.name === C.folder) folder = it;
        if (it instanceof CompItem && it.name === C.name) comp = it;
    }
    if (!folder) folder = app.project.items.addFolder(C.folder);
    if (comp) {
        // rebuild INSIDE the same comp: Premiere's Dynamic Link points at this comp, a new one would break it
        while (comp.numLayers > 0) comp.layer(1).remove();
    } else {
        comp = app.project.items.addComp(C.name, C.w, C.h, 1, C.dur, C.fps);
    }
    comp.parentFolder = folder;

    for (var k = 0; k < cues.length; k++) {
        var cue = cues[k];
        var layer = comp.layers.addText(cue.lines.join("\r"));
        var prop = layer.property("ADBE Text Properties").property("ADBE Text Document");
        var doc = prop.value;
        doc.resetCharStyle();
        doc.font = C.font;
        doc.fontSize = C.size;
        doc.applyFill = true;
        doc.fillColor = [1, 1, 1];
        doc.applyStroke = true;
        doc.strokeColor = [0, 0, 0];
        doc.strokeWidth = C.stroke;
        doc.strokeOverFill = false;
        doc.justification = ParagraphJustification.CENTER_JUSTIFY;
        doc.autoLeading = false;
        doc.leading = C.leading;
        prop.setValue(doc);
        // bottom-anchored: the LAST line's baseline sits on C.bottom whether the cue has one or two lines
        var firstBaseline = C.bottom - (cue.lines.length - 1) * C.leading;
        layer.property("ADBE Transform Group").property("ADBE Position").setValue([C.w / 2, firstBaseline]);
        layer.name = "L" + (k + 1) + " " + cue.lines[0].substr(0, 24);
        layer.inPoint = cue.t0;
        layer.outPoint = cue.t1;
    }
    app.endUndoGroup();
    app.project.save();
    var fontUsed = comp.layer(1).property("ADBE Text Properties").property("ADBE Text Document").value.font;
    return JSON.stringify({status: "success", comp: comp.name, layers: comp.numLayers, font: fontUsed});
})();
