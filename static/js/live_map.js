(() => {
  "use strict";
  const root = document.querySelector("[data-live-map]"); if (!root) return;
  const group = root.querySelector("[data-map-slots]"), status = root.querySelector("[data-map-status]");
  const form = root.querySelector("[data-map-form]"), colors = {free: "#49c59b", occupied: "#ed7788", unknown: "#b0bac7"};
  const maqueta = root.hasAttribute("data-maqueta-map");
  const editorStatus = root.querySelector('[data-map-editor-status]');
  const labels = {free: "Libre", occupied: "Ocupada", unknown: "Sin observación"};
  let slots = [], until = 0, selected = null, dirty = false, signature = "", saving = false, drag = null, currentLoad = null, draftVertices = [];
  const sameId = (a, b) => String(a) === String(b);
  root.querySelector('[data-map-expand]').addEventListener('click', event => {
    const expanded = root.classList.toggle('map-expanded');
    event.currentTarget.setAttribute('aria-pressed', String(expanded));
    event.currentTarget.textContent = expanded ? 'Vista completa' : 'Ampliar plano';
    signature=''; draw();
  });
  function svg(tag, attrs, parent, text) {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
    if (text !== undefined) el.textContent = text;
    parent.append(el); return el;
  }
  function draft() {return {
    ...Object.fromEntries(["x", "y", "width", "height", "angle"].map(key => [key, Number(form.elements[key].value)])),
    name: form.elements.name.value, visitor: form.elements.kind.value === 'visitor', accessible: form.elements.kind.value === 'accessible', vertices: draftVertices.map(point => [...point])
  };}
  const rectangle = [[0,0], [1,0], [1,1], [0,1]];
  const shape = value => value.vertices?.length === 4 ? value.vertices : rectangle;
  function worldCorners(value) {
    const a=value.angle*Math.PI/180, c=Math.cos(a), s=Math.sin(a), cx=value.x+value.width/2, cy=value.y+value.height/2;
    return shape(value).map(([u,v]) => {
      const x=(u-.5)*value.width, y=(v-.5)*value.height;
      return [cx+c*x-s*y, cy+s*x+c*y];
    });
  }
  function mapPoint(event) {
    const point=canvas.createSVGPoint(); point.x=event.clientX; point.y=event.clientY;
    const converted=point.matrixTransform(canvas.getScreenCTM().inverse());
    return [converted.x/10, converted.y/6];
  }
  function validShape(value) {
    if (![value.x,value.y,value.width,value.height,value.angle].every(Number.isFinite) || value.x<0 || value.x>100 || value.y<0 || value.y>100 || value.width<2 || value.width>30 || value.height<2 || value.height>40 || value.angle < -180 || value.angle > 180) return false;
    if (!worldCorners({...value,vertices:[]}).every(point => point.every(n => n>=-1e-8 && n<=100+1e-8))) return false;
    const points=shape(value), cross=points.map((a,i) => {
      const b=points[(i+1)%4], c=points[(i+2)%4];
      return (b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]);
    });
    return cross.every(n=>n>1e-6) || cross.every(n=>n<-1e-6);
  }
  function cornerCandidate(base, index, target) {
    const a=base.angle*Math.PI/180, c=Math.cos(a), s=Math.sin(a), cx=base.x+base.width/2, cy=base.y+base.height/2;
    const points=shape(base).map(([u,v]) => [u*base.width,v*base.height]);
    const dx=target[0]-cx, dy=target[1]-cy;
    points[index]=[c*dx+s*dy+base.width/2,-s*dx+c*dy+base.height/2];
    const left=Math.min(...points.map(p=>p[0])), top=Math.min(...points.map(p=>p[1]));
    const width=Math.max(...points.map(p=>p[0]))-left, height=Math.max(...points.map(p=>p[1]))-top;
    if (width<=0 || height<=0) return null;
    const mx=left+width/2-base.width/2, my=top+height/2-base.height/2, round=n=>Number(n.toFixed(6));
    return {...base,x:round(cx+c*mx-s*my-width/2),y:round(cy+s*mx+c*my-height/2),width:round(width),height:round(height),
      vertices:points.map(([x,y])=>[Number(((x-left)/width).toFixed(10)),Number(((y-top)/height).toFixed(10))])};
  }
  function moveCorner(base, index, target) {
    const start=worldCorners(base)[index];
    let result=cornerCandidate(base,index,target);
    if (!result || !validShape(result)) {
      let low=0,high=1; result=base;
      for(let i=0;i<24;i++) {
        const t=(low+high)/2, candidate=cornerCandidate(base,index,[start[0]+(target[0]-start[0])*t,start[1]+(target[1]-start[1])*t]);
        if(candidate && validShape(candidate)){low=t;result=candidate;}else high=t;
      }
    }
    for(const key of ['x','y','width','height','angle']) form.elements[key].value=result[key];
    draftVertices=shape(result).map(point=>[...point]); dirty=true;signature='';draw();
  }
  function handles() {
    if (!form || !selected) return;
    const value=draft(), scale=1000/canvas.getBoundingClientRect().width;
    worldCorners(value).forEach(([x,y],index) => {
      const handle=svg('g',{'class':'map-vertex','data-map-vertex':index,tabindex:0,role:'button','aria-label':`Vértice ${index+1} de ${value.name}`},group);
      svg('circle',{cx:x*10,cy:y*6,r:16*scale,fill:'transparent'},handle);
      svg('circle',{cx:x*10,cy:y*6,r:6*scale,fill:'#fff',stroke:'#315fa4','stroke-width':2*scale,'pointer-events':'none'},handle);
      handle.addEventListener('pointerdown',event=>{
        if(saving || event.button!==0)return;
        drag={kind:'vertex',pointer:event.pointerId,index,original:draft()};
        canvas.setPointerCapture(event.pointerId);event.preventDefault();event.stopPropagation();
      });
      handle.addEventListener('keydown',event=>{
        const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[event.key];
        if(!delta || saving)return;
        event.preventDefault();const step=event.shiftKey?1:.2;
        moveCorner(draft(),index,[x+delta[0]*step,y+delta[1]*step]);
        root.querySelector(`[data-map-vertex="${index}"]`)?.focus({preventScroll:true});
      });
    });
  }
  function drawMaquetaSlot(slot) {
    const kind = slot.accessible ? "ACCESIBLE" : slot.visitor ? "VISITA" : "";
    const accent = slot.accessible ? "#bce5e8" : slot.visitor ? "#ffdb79" : "#eff5f3";
    const base = slot.accessible ? "#37555d" : slot.visitor ? "#514d3c" : "#455159";
    const name = `${slot.name}: ${labels[slot.state]}${kind ? ', ' + kind.toLowerCase() : ''}`;
    const g = svg("g", {class:"map-slot", tabindex:"0", role:"img", "aria-label":name,
      transform:`translate(${slot.x} ${slot.y})`}, group);
    svg("title", {}, g, name);
    const bounds = {width:slot.width, height:slot.height};
    svg("rect", {...bounds, fill:base}, g);
    svg("rect", {...bounds, class:"map-space", fill:colors[slot.state], "fill-opacity":slot.state === "unknown" ? 0 : .24,
      stroke:slot.state === "unknown" ? accent : colors[slot.state], "stroke-width":.62}, g);
    const center = slot.width / 2;
    svg("text", {x:center, y:13, fill:accent, "text-anchor":"middle", "font-size":7.5, "font-weight":700}, g, slot.name);
    if (kind) svg("text", {x:center, y:21, fill:accent, "text-anchor":"middle", "font-size":4, "font-weight":700}, g, kind);
    if (slot.state !== "unknown") {
      svg("text", {x:center, y:35, fill:colors[slot.state], "text-anchor":"middle", "font-size":5.5, "font-weight":700},
        g, labels[slot.state].toUpperCase());
    } else if (slot.accessible) {
      const icon = svg("g", {transform:`translate(${center} 35)`, fill:"none", stroke:accent,
        "stroke-width":.85, "stroke-linecap":"round"}, g);
      svg("circle", {cx:-1, cy:1, r:3.6}, icon);
      svg("circle", {cy:-6, r:1.25, fill:accent, stroke:"none"}, icon);
      svg("path", {d:"M0 -3.8l.8 4H4l2 3.5"}, icon);
    } else if (slot.visitor) {
      for (let i=0; i<7; i++) {
        const x=8+11*i, y=slot.height-6;
        svg("path", {d:`M${x} ${y}l5 -5`, stroke:accent, "stroke-width":.7}, g);
      }
    }
  }
  function draw() {
    const fresh = performance.now() < until;
    const shown = selected?.id === null ? [...slots, selected] : slots;
    const view = shown.map(slot => ({...slot, state: fresh && labels[slot.state] ? slot.state : "unknown"}));
    const next = JSON.stringify([view, selected?.id, dirty]); if (next === signature) return; signature = next;
    group.replaceChildren(); const counts = {free: 0, occupied: 0, unknown: 0};
    for (const original of view) {
      if (original.id !== null) counts[original.state]++;
      if (maqueta) {
        drawMaquetaSlot(original);
        continue;
      }
      const slot = selected && sameId(selected.id, original.id) ? {...original, ...draft()} : original;
      if (![slot.x, slot.y, slot.width, slot.height, slot.angle].every(Number.isFinite)) continue;
      const x = slot.x * 10, y = slot.y * 6, w = slot.width * 10, h = slot.height * 10;
      const g = svg("g", {class: `map-slot${selected && sameId(selected.id, slot.id) ? " selected" : ""}`, tabindex: "0", role: form ? "button" : "img", "aria-label": `${slot.name}: ${labels[slot.state]}${slot.visitor ? ", visita" : slot.accessible ? ", accesible" : ""}`, transform: `translate(${x+w/2} ${y+h*.3}) scale(1 .6) rotate(${slot.angle})`}, group);
      svg("title", {}, g, `${slot.name} · ${labels[slot.state]}`);
      svg("polygon", {class: "map-space", points:shape(slot).map(([u,v])=>`${(u-.5)*w},${(v-.5)*h}`).join(' '), fill: colors[slot.state], "fill-opacity": ".13", stroke: colors[slot.state], "stroke-width": "2"}, g);
      svg("text", {x: 0, y: -h/2+20, "text-anchor": "middle", fill: "#fff", "font-size": "15"}, g, slot.name.length > 12 ? slot.name.slice(0, 11)+"…" : slot.name);
      if (slot.state === "occupied") {
        svg("rect", {x: -13, y: -24, width: 26, height: 48, rx: 8, fill: "#c84455", stroke: "#ffadad", "stroke-width": 2}, g);
        svg("rect", {x: -9, y: -13, width: 18, height: 13, rx: 2, fill: "#23303c"}, g);
        svg("rect", {x: -9, y: 9, width: 18, height: 10, rx: 2, fill: "#23303c"}, g);
      } else svg("text", {x: 0, y: 5, "text-anchor": "middle", fill: colors[slot.state], "font-size": "12"}, g, slot.state === "free" ? "LIBRE" : "—");
      if (slot.visitor || slot.accessible) svg("text", {x: 0, y: h/2-10, "text-anchor": "middle", fill: slot.visitor ? "#ffd05b" : "#80b8ff", "font-size": "13", "font-weight": "bold"}, g, slot.visitor ? "VISITA" : "ACCESIBLE");
      if (form) {
        g.addEventListener("pointerdown", event => {
          if (saving || event.button !== 0) return;
          if (!selected || !sameId(selected.id, original.id)) select(original.id);
          drag = {kind:'move',pointer: event.pointerId, origin:mapPoint(event), original: draft()};
          root.querySelector('[data-map-svg]').setPointerCapture(event.pointerId);
          event.preventDefault();
        });
        g.addEventListener("keydown", event => {if (event.key === "Enter" || event.key === " ") {event.preventDefault(); select(original.id);}});
      }
    }
    for (const key of Object.keys(counts)) root.querySelector(`[data-map-${key}]`).textContent = counts[key];
    handles();
  }
  function select(id) {
    if (saving) return;
    if (selected && sameId(selected.id, id)) return;
    selected = id === '' || id === null ? {id: null, name: 'Nueva plaza', x: 10, y: 10, width: 12, height: 24, angle: 0, visitor: false, accessible: false, revision: 0, state: 'unknown'} : slots.find(slot => sameId(slot.id, id));
    dirty = selected?.id === null;
    draftVertices=(selected?.vertices || []).map(point=>[...point]);
    if (!selected) {form?.reset(); draw(); return;}
    form.elements.zone.value = selected.id ?? '';
    form.elements.name.value = selected.name;
    form.elements.kind.value = selected.visitor ? 'visitor' : selected.accessible ? 'accessible' : 'standard';
    for (const key of ["x", "y", "width", "height", "angle"]) form.elements[key].value = selected[key];
    editorStatus.textContent = '';
    root.querySelector("[data-map-editor]").open = true; draw();
  }
  function load(force = false) {
    if (currentLoad) return currentLoad;
    if (saving && !force) return Promise.resolve();
    currentLoad = readState().finally(() => {currentLoad = null;});
    return currentLoad;
  }
  async function readState() {
    try {
      const sent = performance.now();
      const response = await fetch(root.dataset.url, {cache: "no-store", signal: AbortSignal.timeout(5000)});
      if (!response.ok || response.redirected) throw Error();
      const data = await response.json(); slots = data.slots;
      until = data.observed ? performance.now()+Math.max(0, data.remaining_ms-(performance.now()-sent)) : 0;
      status.textContent = !slots.length ? "No hay plazas configuradas." : data.observed ? "" : "Sin observación reciente";
      if (form && !dirty) {
        const ids = slots.map(s => `${s.id}:${s.name}`).join("|");
        if (form.elements.zone.dataset.ids !== ids) {
          form.elements.zone.replaceChildren(new Option("Nueva plaza", ""), ...slots.map(s => new Option(s.name, s.id)));
          form.elements.zone.dataset.ids = ids;
          if (selected) form.elements.zone.value = selected.id;
        }
      }
      if (selected && selected.id !== null && !slots.some(s => sameId(s.id, selected.id)) && !dirty) {selected = null;}
      draw();
    } catch {until = 0; draw(); status.textContent = "Sin conexión. Estado sin observación.";}
  }
  form?.elements.zone.addEventListener("change", () => select(form.elements.zone.value));
  root.querySelector('[data-map-new]')?.addEventListener('click', () => {if(saving)return; selected = null; select(''); form.elements.name.focus(); form.elements.name.select();});
  form?.addEventListener("input", () => {dirty = true; signature = ""; draw();});
  root.querySelector("[data-map-cancel]")?.addEventListener("click", () => {if(saving)return; selected = null; dirty = false; form.reset(); root.querySelector('[data-map-editor]').open=false; editorStatus.textContent=''; draw();});
  form?.addEventListener("submit", async event => {
    event.preventDefault(); if (saving) return; if (!selected) {editorStatus.textContent = "Selecciona una plaza o pulsa Nueva plaza."; return;}
    const button = form.querySelector('[type="submit"]'); button.disabled = true; saving = true;
    const values = {id: selected.id, revision: selected.revision, ...draft()};
    form.querySelectorAll('input,select,button').forEach(el => {el.disabled=true;});
    try {
      const res = await fetch(root.dataset.saveUrl, {method: "POST", headers: {"Content-Type": "application/json", "X-CSRFToken": form.querySelector('[name="csrfmiddlewaretoken"]').value}, body: JSON.stringify(values)});
      const data = await res.json(); if (!res.ok) throw Error(data.error || "No se guardó el plano.");
      dirty = false; selected = null; form.reset(); root.querySelector('[data-map-editor]').open=false;
      if (currentLoad) await currentLoad;
      await load(true); editorStatus.textContent=''; status.textContent = "Plaza guardada.";
    } catch (error) {editorStatus.textContent = error.message;}
    finally {saving = false; form.querySelectorAll('input,select,button').forEach(el => {el.disabled=false;});}
  });
  const canvas = root.querySelector('[data-map-svg]');
  canvas.addEventListener('pointermove', event => {
    if (!drag || event.pointerId !== drag.pointer) return;
    if (drag.kind==='vertex') {moveCorner(drag.original,drag.index,mapPoint(event));return;}
    const point=mapPoint(event);
    const value = drag.original, angle = value.angle * Math.PI / 180;
    const dx = (Math.abs(Math.cos(angle))*value.width + Math.abs(Math.sin(angle))*value.height)/2;
    const dy = (Math.abs(Math.sin(angle))*value.width + Math.abs(Math.cos(angle))*value.height)/2;
    const clamp = (number, low, high) => Math.min(Math.floor(high*10)/10, Math.max(Math.ceil(low*10)/10, number)).toFixed(1);
    form.elements.x.value = clamp(value.x+point[0]-drag.origin[0], dx-value.width/2, 100-dx-value.width/2);
    form.elements.y.value = clamp(value.y+point[1]-drag.origin[1], dy-value.height/2, 100-dy-value.height/2);
    dirty=true; signature=''; draw();
  });
  for (const event of ['pointerup', 'pointercancel', 'lostpointercapture']) canvas.addEventListener(event, () => {drag=null;});
  window.addEventListener('resize',()=>{signature='';draw();});
  setInterval(() => {if (until && performance.now() >= until) {until=0; draw(); status.textContent="Sin observación reciente";}}, 200);
  setInterval(() => {if (!document.hidden) load();}, 2000);
  document.addEventListener("visibilitychange", () => {if (!document.hidden) {until=0; draw(); load();}});
  load();
})();
