(() => {
  const root=document.querySelector('[data-live-monitor]'); if(!root)return;
  let image=root.querySelector('[data-live-image]');
  const canvas=root.querySelector('canvas'), ctx=canvas.getContext('2d'), empty=root.querySelector('[data-live-empty]'), error=root.querySelector('[data-live-error]');
  const zoneForm=root.querySelector('[data-live-zone]'); let camera=null, requested='', busy=false, commandBusy=false, points=[];
  const token=root.querySelector('[name=csrfmiddlewaretoken]').value;
  let initialized=false;
  let displayed=null, frameBusy=false, displayUntil=0;
  function controls(){root.querySelectorAll('[data-live-action],form button[type=submit]').forEach(button=>{const action=button.dataset.liveAction;button.disabled=!initialized||commandBusy||(action==='stop'&&(!camera||camera.desired==='stopped'))||(action==='start'&&(!camera||!camera.enabled||!['stopped','probe'].includes(camera.desired)))||(action==='probe'&&(!camera||!camera.enabled||camera.desired!=='stopped'));});}
  controls();
  const key=c=>`${c.generation}/${c.image_seq}`;
  const videoState=()=>camera?.preview||camera;
  const streamKey=value=>`${value.is_preview?'preview':'analysis'}:${key(value)}`;
  function hide(){image.hidden=true;empty.hidden=false;ctx.clearRect(0,0,canvas.width,canvas.height);}
  function draw(){canvas.width=canvas.clientWidth*devicePixelRatio;canvas.height=canvas.clientHeight*devicePixelRatio;ctx.clearRect(0,0,canvas.width,canvas.height);
    if(!camera||image.hidden||!displayed||displayed.generation!==camera.generation)return;
    const ratio=Math.min(canvas.width/image.naturalWidth,canvas.height/image.naturalHeight),w=image.naturalWidth*ratio,h=image.naturalHeight*ratio,x=(canvas.width-w)/2,y=(canvas.height-h)/2;
    const polygon=(vertices,color,label)=>{if(!vertices.length)return;ctx.beginPath();vertices.forEach(([a,b],i)=>ctx[i?'lineTo':'moveTo'](x+a*w/100,y+b*h/100));ctx.closePath();ctx.strokeStyle=color;ctx.fillStyle=color+'26';ctx.lineWidth=3*devicePixelRatio;ctx.fill();ctx.stroke();if(label){ctx.fillStyle=color;ctx.font=`bold ${16*devicePixelRatio}px sans-serif`;ctx.fillText(label,x+vertices[0][0]*w/100,y+vertices[0][1]*h/100+18*devicePixelRatio);}};
    const analysis=displayed.is_preview?camera:displayed;
    // Static plaza contours use the latest fresh analysis, never the transport frames as evidence.
    if(camera.observed&&analysis.observed&&(displayed.is_preview||camera.result_seq===displayed.image_seq)){analysis.zones.forEach(z=>{const state=analysis.states[String(z.id)];polygon(z.vertices,state==='occupied'?'#ff616b':state==='free'?'#53dfae':'#b9c4ce',`${z.name}: ${state==='occupied'?'Ocupado':state==='free'?'Libre':'Sin observación'}`);});}
    if(zoneForm&&camera.desired==='probe')polygon(points,'#ffcc55','Dibujo');
  }
  function render(){controls();if(!camera){root.querySelector('[data-live-status]').textContent='Cámara sin configurar';hide();return;}
    root.querySelector('[data-live-status]').textContent=`${camera.name} · ${camera.status}`;
    const diagnostic=root.querySelector('[data-live-diagnostic]');
    if(diagnostic)diagnostic.textContent=camera.reason||'';
    const video=videoState();
    root.querySelector('[data-live-time]').textContent=video.received_at?`Última imagen: ${new Date(video.received_at).toLocaleTimeString()}`:'';
    const states=Object.values(camera.states);root.querySelector('[data-live-counts]').textContent=`${states.filter(s=>s==='occupied').length} ocupados · ${states.filter(s=>s==='free').length} libres estimados · ${states.filter(s=>s==='unknown').length} sin observación`;
    if(!video.image_fresh){hide();requested='';displayed=null;return;}
    if(displayed&&displayed.generation!==camera.generation){hide();displayed=null;requested='';}
    updateFrame();
    draw();
  }
  async function updateFrame() {
    const snapshot=videoState();
    if(frameBusy||!snapshot?.image_fresh||requested===streamKey(snapshot))return;
    frameBusy=true;
    const expires=performance.now()+snapshot.remaining_ms;
    const next=image.cloneNode(false);
    const url=snapshot.is_preview?root.dataset.previewUrl:root.dataset.imageUrl;
    next.src=url.replace('/0/0/',`/${key(snapshot)}/`);
    try {
      await next.decode();
      if(!videoState()?.image_fresh||camera.generation!==snapshot.generation||performance.now()>=expires)return;
      next.hidden=false;
      image.replaceWith(next);
      image=next;displayed=snapshot;displayUntil=expires;requested=streamKey(snapshot);
      empty.hidden=true;draw();
    } catch (_) {
      // Retry the next frame while keeping the currently displayed fresh image.
    } finally {frameBusy=false;}
  }
  async function refresh(){
    if(busy||commandBusy)return;
    busy=true;
    const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),5000);
    try{
      const response=await fetch(root.dataset.stateUrl,{cache:'no-store',signal:controller.signal});
      if(!response.ok||response.redirected)throw Error('No se pudo consultar la cámara.');
      camera=(await response.json()).camera;initialized=true;render();
    }catch(e){if(performance.now()>=displayUntil)hide();error.textContent=e.name==='AbortError'?'La cámara no responde. Reintentando…':e.message;}
    finally{clearTimeout(timeout);busy=false;}
  }
  async function send(data){if(commandBusy||!initialized)return;commandBusy=true;controls();error.textContent='';try{const response=await fetch(root.dataset.controlUrl,{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':token},body:JSON.stringify({...data,generation:camera?.generation,revision:camera?.revision})});const result=await response.json();if(!response.ok)throw Error(result.error||'No se pudo completar la acción.');camera=result.camera;render();return true;}catch(e){error.textContent=e.message;return false;}finally{commandBusy=false;controls();}}
  root.querySelectorAll('[data-live-action]').forEach(button=>button.addEventListener('click',()=>send({action:button.dataset.liveAction})));
  const config=root.querySelector('[data-live-config]');config?.addEventListener('submit',async event=>{event.preventDefault();await send({action:'configure',name:config.elements.name.value,endpoint:config.elements.endpoint.value,enabled:config.elements.enabled.checked});});
  function updatePoints(){zoneForm.elements.vertices.value=JSON.stringify(points);draw();}
  zoneForm?.elements.vertices.addEventListener('input',()=>{try{const value=JSON.parse(zoneForm.elements.vertices.value);if(Array.isArray(value)&&value.every(p=>Array.isArray(p)&&p.length===2&&p.every(v=>Number.isFinite(v)&&v>=0&&v<=100)))points=value;draw();}catch(_){}});
  canvas.addEventListener('click',event=>{if(!zoneForm||camera?.desired!=='probe'||image.hidden||points.length>=20)return;const rect=canvas.getBoundingClientRect(),ratio=Math.min(rect.width/image.naturalWidth,rect.height/image.naturalHeight),w=image.naturalWidth*ratio,h=image.naturalHeight*ratio,x=(event.clientX-rect.left-(rect.width-w)/2)*100/w,y=(event.clientY-rect.top-(rect.height-h)/2)*100/h;if(x>=0&&x<=100&&y>=0&&y<=100){points.push([Math.round(x*100)/100,Math.round(y*100)/100]);updatePoints();}});
  root.querySelector('[data-live-undo]')?.addEventListener('click',()=>{points.pop();updatePoints();});root.querySelector('[data-live-clear]')?.addEventListener('click',()=>{points=[];updatePoints();});
  zoneForm?.elements.zone.addEventListener('change',()=>{const option=zoneForm.elements.zone.selectedOptions[0];points=option.value?JSON.parse(option.dataset.vertices):[];zoneForm.elements.name.value=option.dataset.name||'';zoneForm.elements.visitor.checked=option.dataset.visitor==='true';zoneForm.elements.enabled.checked=option.dataset.enabled!=='false';zoneForm.elements.limit.value=Number(option.dataset.limit||7200)/60;updatePoints();});
  zoneForm?.addEventListener('submit',async event=>{event.preventDefault();try{const success=await send({action:'zone',zone:Number(zoneForm.elements.zone.value)||null,name:zoneForm.elements.name.value,vertices:JSON.parse(zoneForm.elements.vertices.value),limit:Number(zoneForm.elements.limit.value)*60,visitor:zoneForm.elements.visitor.checked,enabled:zoneForm.elements.enabled.checked,image_proof:camera?.image_proof});if(success)location.reload();}catch(_){error.textContent='Revisa el formato de los puntos.';}});
  root.querySelectorAll('[data-live-limit]').forEach(form=>form.addEventListener('submit',async event=>{event.preventDefault();await send({action:'limit',zone:Number(form.dataset.zone),limit:Number(form.elements.limit.value)*60});}));
  // Match the capture supervisor's 100 ms cadence; in-flight guards prevent a request backlog.
  const timer=setInterval(()=>{if(displayed&&performance.now()>=displayUntil){hide();displayed=null;requested='';root.querySelector('[data-live-counts]').textContent='Sin observación reciente';}if(!document.hidden)refresh();},100);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh();});
  refresh();addEventListener('resize',draw);addEventListener('pagehide',()=>clearInterval(timer));
})();
