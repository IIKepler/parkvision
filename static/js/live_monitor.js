(() => {
  const root=document.querySelector('[data-live-monitor]'); if(!root)return;
  if(location.hash==='#live-configuration')root.querySelector('#live-configuration')?.setAttribute('open','');
  let image=root.querySelector('[data-live-image]');
  const canvas=root.querySelector('canvas'), ctx=canvas.getContext('2d'), empty=root.querySelector('[data-live-empty]'), error=root.querySelector('[data-live-error]');
  const zoneForm=root.querySelector('[data-live-zone]'); let camera=null, requested='', busy=false, commandBusy=false, points=[];
  const token=root.querySelector('[name=csrfmiddlewaretoken]').value;
  let initialized=false, bundledFrame=null, stateTimer=null, closed=false;
  let displayed=null, frameBusy=false, displayUntil=0, analysisUntil=0;
  function controls(){
    const locked=!initialized || commandBusy;
    const vertical=root.querySelector('[name=vertical]');
    if(vertical)vertical.disabled=locked || !!camera && camera.desired!=='stopped';
    root.querySelectorAll('[data-live-action],form button[type=submit]').forEach(button=>{
      const action=button.dataset.liveAction;
      button.disabled=locked || (button.closest('[data-live-config]') && !!camera && camera.desired!=='stopped') ||
        (action==='stop'&&(!camera||camera.desired==='stopped')) ||
        (action==='start'&&(!camera||!camera.enabled||!['stopped','probe'].includes(camera.desired))) ||
        (action==='probe'&&(!camera||!camera.enabled||camera.desired!=='stopped'));
    });
  }
  controls();
  const key=c=>`${c.generation}/${c.image_seq}`;
  function videoState() {
    const preview = camera?.preview;
    return preview?.image_fresh && (!camera.image_fresh || preview.image_seq >= camera.image_seq) ? preview : camera;
  }
  const streamKey=value=>`${value.is_preview?'preview':'analysis'}:${key(value)}`;
  function hide(){image.hidden=true;empty.hidden=false;ctx.clearRect(0,0,canvas.width,canvas.height);}
  function draw(){const width=Math.round(canvas.clientWidth*devicePixelRatio),height=Math.round(canvas.clientHeight*devicePixelRatio);if(canvas.width!==width)canvas.width=width;if(canvas.height!==height)canvas.height=height;ctx.clearRect(0,0,canvas.width,canvas.height);
    if(!camera||image.hidden||!displayed||displayed.generation!==camera.generation)return;
    const ratio=Math.min(canvas.width/image.naturalWidth,canvas.height/image.naturalHeight),w=image.naturalWidth*ratio,h=image.naturalHeight*ratio,x=(canvas.width-w)/2,y=(canvas.height-h)/2;
    const polygon=(vertices,color,label)=>{if(!vertices.length)return;ctx.beginPath();vertices.forEach(([a,b],i)=>ctx[i?'lineTo':'moveTo'](x+a*w/100,y+b*h/100));ctx.closePath();ctx.strokeStyle=color;ctx.fillStyle=color+'26';ctx.lineWidth=3*devicePixelRatio;ctx.fill();ctx.stroke();if(label){ctx.fillStyle=color;ctx.font=`bold ${12*devicePixelRatio}px sans-serif`;ctx.fillText(label,x+vertices[0][0]*w/100,y+vertices[0][1]*h/100+18*devicePixelRatio);}};
    const analysis=camera;
    // Static plaza contours use the latest fresh analysis, never the transport frames as evidence.
    if(root.dataset.showZones&&analysis.observed){analysis.zones.forEach(z=>{const state=analysis.states[String(z.id)];polygon(z.vertices,state==='occupied'?'#ff616b':state==='free'?'#53dfae':'#b9c4ce',z.name);});}
    if(camera.desired==='running'&&analysis.observed&&analysis.result_seq===displayed.image_seq&&performance.now()<displayUntil){(analysis.boxes||[]).forEach(box=>{const [a,b,c,d]=box.xyxy;ctx.strokeStyle=box.kind==='person'?'#66c3ff':'#ffce62';ctx.lineWidth=2*devicePixelRatio;ctx.strokeRect(x+a*w,y+b*h,(c-a)*w,(d-b)*h);ctx.fillStyle=ctx.strokeStyle;ctx.font=`bold ${14*devicePixelRatio}px sans-serif`;ctx.fillText(box.label,x+a*w,y+Math.max(14*devicePixelRatio,b*h));});}
    if(zoneForm&&camera.desired==='probe')polygon(points,'#ffcc55','Dibujo');
  }
  function render(){controls();if(!camera){
    root.querySelector('[data-live-status]').textContent='Cámara sin configurar';
    root.querySelector('[data-live-counts]').textContent='Sin observación de detecciones';
    displayed=null;
    requested='';
    hide();
    return;
  }
    root.querySelector('[data-live-status]').textContent=`${camera.name} · ${camera.status}`;
    const diagnostic=root.querySelector('[data-live-diagnostic]');
    if(diagnostic)diagnostic.textContent=camera.reason||'';
    const video=videoState();
    root.querySelector('[data-live-time]').textContent=video.received_at?`Última imagen: ${new Date(video.received_at).toLocaleTimeString()}`:'';
    const boxes=camera.observed?camera.boxes:null;root.querySelector('[data-live-counts]').textContent=boxes===null||boxes===undefined?'Sin observación de detecciones':`Personas: ${boxes.filter(b=>b.kind==='person').length} · Vehículos: ${boxes.filter(b=>b.kind!=='person').length}`;
    if(!video.image_fresh){hide();requested='';displayed=null;return;}
    if(displayed&&displayed.generation!==camera.generation){hide();displayed=null;requested='';}
    updateFrame();
    draw();
  }
  async function updateFrame() {
    const snapshot=videoState();
    if(frameBusy||!snapshot?.image_fresh||requested===streamKey(snapshot))return;
    if(root.dataset.bundledFrame&&bundledFrame?.key!==streamKey(snapshot))return;
    if(displayed&&displayed.generation===snapshot.generation&&snapshot.image_seq<displayed.image_seq)return;
    frameBusy=true;
    const expires=performance.now()+snapshot.remaining_ms;
    const next=image.cloneNode(false);
    const url=snapshot.is_preview?root.dataset.previewUrl:root.dataset.imageUrl;
    next.dataset.frameKey=streamKey(snapshot);
    const localUrl=bundledFrame?.blob ? URL.createObjectURL(bundledFrame.blob) : null;
    next.src=localUrl || (root.dataset.bundledFrame?`data:image/jpeg;base64,${bundledFrame.jpeg}`:url.replace('/0/0/',`/${key(snapshot)}/`));
    let decodeTimeout;
    try {
      await Promise.race([next.decode(),new Promise((_,reject)=>{decodeTimeout=setTimeout(()=>{next.src='';reject(Error('La imagen tardó demasiado.'));},Math.min(1500,snapshot.remaining_ms));})]);
      if(!videoState()?.image_fresh||camera.generation!==snapshot.generation||performance.now()>=expires)return;
      if(displayed&&displayed.generation===snapshot.generation&&snapshot.image_seq<displayed.image_seq)return;
      next.hidden=false;
      image.replaceWith(next);
      image=next;displayed=snapshot;displayUntil=expires;requested=streamKey(snapshot);
      image.parentElement.classList.toggle('is-portrait',image.naturalHeight > image.naturalWidth);
      empty.hidden=true;draw();
    } catch (_) {
      // Retry the next frame while keeping the currently displayed fresh image.
    } finally {if(localUrl)URL.revokeObjectURL(localUrl);clearTimeout(decodeTimeout);frameBusy=false;}
  }
  let reader;
  async function refresh(){
    if(closed||document.hidden)return;
    if(busy||commandBusy){scheduleRefresh();return;}
    busy=true;
    const requestStarted=performance.now();
    const controller=reader=new AbortController();
    try{
      const url=new URL(root.dataset.stateUrl,location.href);
      if(root.dataset.bundledFrame){url.searchParams.set('with_frame','1');url.searchParams.set('after',requested);}
      url.searchParams.set('latest','1');
      for await (const [response,sent] of liveResponses(url,controller)) {
        if(closed||commandBusy||controller.signal.aborted)return;
        const result=await response.json(),elapsed=performance.now()-sent;camera=result.camera;
        if(camera){for(const snapshot of [camera,camera.preview].filter(Boolean)){snapshot.remaining_ms=Math.max(0,snapshot.remaining_ms-elapsed);snapshot.image_fresh=snapshot.image_fresh&&snapshot.remaining_ms>0;}camera.observed=camera.observed&&camera.image_fresh;}
        analysisUntil=camera?.observed ? performance.now()+camera.remaining_ms : 0;
        bundledFrame=result.frame||null;
        if(bundledFrame?.ref) bundledFrame.blob=window.mosaicFrames.get(bundledFrame.ref);
        initialized=true;render();
      }
    }catch(e){if(commandBusy||closed||document.hidden)return;if(performance.now()>=displayUntil)hide();error.textContent=e.name==='AbortError'?'La cámara no responde. Reintentando…':e.message;}
    finally{reader=null;busy=false;scheduleRefresh(Math.max(0,(camera?.desired==='stopped'?1000:50)-(performance.now()-requestStarted)));}
  }
  function scheduleRefresh(delay=50){clearTimeout(stateTimer);if(!closed)stateTimer=setTimeout(()=>{if(document.hidden)scheduleRefresh(250);else refresh();},delay);}
  async function send(data){if(commandBusy||!initialized)return;commandBusy=true;reader?.abort();controls();error.textContent='';try{const response=await fetch(root.dataset.controlUrl,{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':token},body:JSON.stringify({...data,generation:camera?.generation,revision:camera?.revision})});const result=await response.json();if(!response.ok)throw Error(result.error||'No se pudo completar la acción.');camera=result.camera;render();return true;}catch(e){error.textContent=e.message;return false;}finally{commandBusy=false;controls();scheduleRefresh(0);}}
  root.querySelectorAll('[data-live-action]').forEach(button=>button.addEventListener('click',()=>send({action:button.dataset.liveAction})));
  const config=root.querySelector('[data-live-config]');
  config?.addEventListener('submit',async event=>{
    event.preventDefault();
    const fields=config.elements;
    await send({action:'configure',name:fields.name.value,endpoint:fields.endpoint.value,
      vertical:fields.vertical.checked,enabled:fields.enabled.checked});
  });
  function updatePoints(){zoneForm.elements.vertices.value=JSON.stringify(points);draw();}
  zoneForm?.elements.vertices.addEventListener('input',()=>{try{const value=JSON.parse(zoneForm.elements.vertices.value);if(Array.isArray(value)&&value.every(p=>Array.isArray(p)&&p.length===2&&p.every(v=>Number.isFinite(v)&&v>=0&&v<=100)))points=value;draw();}catch(_){}});
  canvas.addEventListener('click',event=>{if(!zoneForm||camera?.desired!=='probe'||image.hidden||points.length>=20)return;const rect=canvas.getBoundingClientRect(),ratio=Math.min(rect.width/image.naturalWidth,rect.height/image.naturalHeight),w=image.naturalWidth*ratio,h=image.naturalHeight*ratio,x=(event.clientX-rect.left-(rect.width-w)/2)*100/w,y=(event.clientY-rect.top-(rect.height-h)/2)*100/h;if(x>=0&&x<=100&&y>=0&&y<=100){points.push([Math.round(x*100)/100,Math.round(y*100)/100]);updatePoints();}});
  root.querySelector('[data-live-undo]')?.addEventListener('click',()=>{points.pop();updatePoints();});root.querySelector('[data-live-clear]')?.addEventListener('click',()=>{points=[];updatePoints();});
  zoneForm?.elements.zone.addEventListener('change',()=>{const option=zoneForm.elements.zone.selectedOptions[0];points=option.value?JSON.parse(option.dataset.vertices):[];zoneForm.elements.name.value=option.dataset.name||'';zoneForm.elements.visitor.checked=option.dataset.visitor==='true';zoneForm.elements.accessible.checked=option.dataset.accessible==='true';zoneForm.elements.enabled.checked=option.dataset.enabled!=='false';zoneForm.elements.limit.value=Number(option.dataset.limit||7200)/60;updatePoints();});
  zoneForm?.addEventListener('submit',async event=>{event.preventDefault();try{const success=await send({action:'zone',zone:Number(zoneForm.elements.zone.value)||null,name:zoneForm.elements.name.value,vertices:JSON.parse(zoneForm.elements.vertices.value),limit:Number(zoneForm.elements.limit.value)*60,visitor:zoneForm.elements.visitor.checked,accessible:zoneForm.elements.accessible.checked,enabled:zoneForm.elements.enabled.checked,image_proof:camera?.image_proof});if(success)location.reload();}catch(_){error.textContent='Revisa el formato de los puntos.';}});
  root.querySelector('[data-live-delete]')?.addEventListener('click',async()=>{const option=zoneForm.elements.zone.selectedOptions[0];if(!option.value){error.textContent='Selecciona una plaza existente.';return;}if(confirm(`Eliminar «${option.textContent}» y sus estancias, alertas y registros de plaza. Esta acción no se puede deshacer desde la pantalla. ¿Continuar?`)){if(await send({action:'delete_zone',zone:Number(option.value),confirmed:true}))location.reload();}});
  root.querySelectorAll('[data-live-limit]').forEach(form=>form.addEventListener('submit',async event=>{event.preventDefault();await send({action:'limit',zone:Number(form.dataset.zone),limit:Number(form.elements.limit.value)*60});}));
  // One state request and one decoding image at a time; never build a frame backlog.
  const timer=setInterval(()=>{
    const now = performance.now();
    if(displayed && now >= displayUntil){hide();displayed=null;requested='';}
    if(camera?.observed && now >= analysisUntil){
      camera.observed=false;
      root.querySelector('[data-live-counts]').textContent='Sin observación de detecciones';
      draw();
    }
  },50);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)reader?.abort();else refresh();});
  refresh();addEventListener('resize',draw);addEventListener('pagehide',()=>{closed=true;reader?.abort();clearInterval(timer);clearTimeout(stateTimer);});
})();
