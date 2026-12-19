(() => {
  const root = document.querySelector('[data-monitor-metrics]');
  if (!root) return;
  const content = root.querySelector('[data-metrics-content]');
  const status = root.querySelector('[data-metrics-status]');
  let busy = false, stopped = false, signature = '';
  let current, occupancyUntil = Infinity, vehiclesUntil = Infinity, expiry;
  const node = (tag, text, cls) => {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  };
  const value = number => number === null || number === undefined ? '—' : String(number);
  function cards(entries) {
    const row = node('div', undefined, 'dashboard-kpis');
    entries.forEach(([label, count, kind]) => {
      const card = node('article', undefined, 'dashboard-kpi ' + (kind || ''));
      card.append(node('span', label), node('strong', value(count)));
      row.append(card);
    });
    return row;
  }
  function panel(title) {
    const box = node('section', undefined, 'dashboard-panel');
    box.append(node('h2', title));
    return box;
  }
  function distribution(camera) {
    const box = panel('Ocupación');
    const total = camera?.total || 0;
    const circle = node('div', undefined, 'occupancy-ring');
    const occupied = total ? 100 * camera.occupied / total : 0;
    const free = total ? 100 * camera.free / total : 0;
    circle.style.background = total
      ? `conic-gradient(var(--chart-occupied) 0 ${occupied}%,var(--chart-free) ${occupied}% ${occupied + free}%,var(--chart-unknown) ${occupied + free}% 100%)`
      : 'var(--surface)';
    circle.setAttribute('role', 'img');
    circle.setAttribute('aria-label', total
      ? `${camera.occupied} ocupadas, ${camera.free} libres, ${camera.unknown} sin observación`
      : 'Sin plazas configuradas');
    const center = node('div', undefined, 'occupancy-center');
    center.append(node('strong', camera?.occupancy === null || !total ? '—' : value(camera.occupancy) + '%'));
    center.append(node('span', 'de observadas'));
    circle.append(center);
    const legend = node('div', undefined, 'occupancy-legend');
    [['Libres', camera?.free, 'free'], ['Ocupadas', camera?.occupied, 'occupied'], ['Sin observación', camera?.unknown, 'unknown']].forEach(([label, count, kind]) => {
      const entry = node('div', undefined, 'legend-row');
      const dot = node('span', '', 'legend-dot ' + kind);
      dot.setAttribute('aria-hidden', 'true');
      entry.append(dot, node('span', label), node('strong', total ? value(count) : '—'));
      legend.append(entry);
    });
    const chart = node('div', undefined, 'occupancy-layout');
    chart.append(circle, legend);
    box.append(chart);
    const footer = node('div', undefined, 'occupancy-footer');
    footer.append(node('span', `Plazas ${total}`), node('span', `Cobertura ${camera?.coverage === null || !total ? '—' : camera.coverage + '%'}`));
    box.append(footer);
    return box;
  }
  function cameraCard(camera) {
    const box = node('article', undefined, 'dashboard-camera');
    const heading = node('div', undefined, 'camera-metric-heading');
    heading.append(node('h3', camera.name), node('span', camera.status || (camera.origin === 'manual' ? 'Ensayo' : 'Grabación'), 'camera-status'));
    box.append(heading);
    const bar = node('div', undefined, 'camera-distribution');
    bar.setAttribute('aria-hidden', 'true');
    ['occupied', 'free', 'unknown'].forEach(kind => {
      const segment = node('span', undefined, kind);
      segment.style.width = `${camera.total ? 100 * camera[kind] / camera.total : 0}%`;
      bar.append(segment);
    });
    box.append(bar);
    const row = node('div', undefined, 'camera-metric-values');
    [['Libres', camera.free], ['Ocupadas', camera.occupied], ['Sin observación', camera.unknown]].forEach(([label, count]) => {
      const item = node('span');
      item.append(node('strong', value(count)), node('small', label));
      row.append(item);
    });
    box.append(row);
    return box;
  }
  function render(data) {
    const live = data.live.camera;
    const occupancy = data.live.occupancy || live;
    const liveDisplay = live && [live.name, live.status, live.total, live.free, live.occupied, live.unknown,
      live.coverage, live.occupancy];
    const occupancyDisplay = occupancy && [occupancy.total, occupancy.free, occupancy.occupied,
      occupancy.unknown, occupancy.coverage, occupancy.occupancy];
    const next = JSON.stringify([liveDisplay, occupancyDisplay, data.live.channels, data.live.visible_vehicles, data.pending,
      data.visits_open, data.cameras, data.administration]);
    if (next === signature) return;
    signature = next;
    const fragment = document.createDocumentFragment();
    const hasZones = occupancy && occupancy.total > 0;
    const indicators = cards([
      ['Libres', hasZones ? occupancy.free : null, 'free'],
      ['Ocupadas', hasZones ? occupancy.occupied : null, 'occupied'],
      ['Sin observación', hasZones ? occupancy.unknown : null, 'unknown'],
      ['Alertas pendientes', data.pending_total, 'alerts'],
      ['Visitas en curso', data.visits_open, 'visits']
    ]);
    if (data.administration) {
      const card = node('article', undefined, 'dashboard-kpi vehicles');
      card.append(node('span', 'Vehículos visibles'), node('strong', value(data.live.visible_vehicles)),
        node('small', data.live.visible_vehicles == null ? 'Sin observación' : 'Máximo por cámara'));
      indicators.classList.add('with-vehicles');
      indicators.prepend(card);
    }
    fragment.append(indicators);
    const grid = node('div', undefined, 'dashboard-overview');
    grid.append(distribution(occupancy));
    const cameras = panel('Cámaras');
    if (live) cameras.append(cameraCard(live));
    for (const channel of data.live.channels || []) {
      const card = node('article', undefined, 'dashboard-camera');
      const heading = node('div', undefined, 'camera-metric-heading');
      heading.append(node('h3', channel.name), node('span', channel.status, 'camera-status'));
      card.append(heading);
      cameras.append(card);
    }
    if (!live && !data.live.channels?.length) cameras.append(node('p', 'Sin cámaras configuradas', 'dashboard-empty'));
    grid.append(cameras);
    fragment.append(grid);
    const alertPanel = panel('Avisos');
    const items = node('div', undefined, 'dashboard-alert-types');
    [
      ['Zonas', data.pending.presence],
      ['Permanencia', data.pending.visits + data.pending.parking + data.pending.live],
      ['Fallos', data.pending.processing]
    ].forEach(([label, count]) => {
      const row = node('div', undefined, 'dashboard-count-row');
      row.append(node('span', label), node('strong', value(count)));
      items.append(row);
    });
    alertPanel.append(items);
    fragment.append(alertPanel);
    // Legacy sources remain visibly labelled and independent of live metrics.
    [['mp4', 'Grabaciones'], ['manual', 'Ensayos']].forEach(([origin, title]) => {
      const sources = data.cameras.filter(camera => camera.origin === origin);
      if (!sources.length) return;
      const group = panel(title);
      sources.forEach(camera => group.append(cameraCard(camera)));
      fragment.append(group);
    });
    if (data.administration) {
      const admin = data.administration;
      const section = panel('Administración');
      section.append(cards([['Usuarios activos', admin.users], ['Guardias', admin.guards]]));
      const list = node('ul', undefined, 'dashboard-activity');
      admin.activity.slice(0, 4).forEach(event => {
        const item = node('li');
        const time = node('time', new Date(event.at).toLocaleTimeString('es-CL', {hour:'2-digit', minute:'2-digit'}));
        time.dateTime = event.at;
        time.title = new Date(event.at).toLocaleString('es-CL');
        item.append(node('span', event.action), time);
        list.append(item);
      });
      section.append(list);
      fragment.append(section);
    }
    content.replaceChildren(fragment);
  }
  function updateLive(disconnected = false) {
    clearTimeout(expiry);
    if (!current || stopped) return;
    const now = performance.now();
    const live = {...current.live};
    if (live.occupancy && (disconnected || now >= occupancyUntil)) {
      live.occupancy = {...live.occupancy, free:0, occupied:0, unknown:live.occupancy.total, coverage:0, occupancy:null};
    }
    if (live.camera && (disconnected || now >= occupancyUntil)) {
      live.camera = {...live.camera, free:0, occupied:0, unknown:live.camera.total,
        coverage: live.camera.total ? 0 : null, occupancy:null};
      if (disconnected) live.camera.status = 'Sin conexión';
    }
    if (disconnected || now >= vehiclesUntil) live.visible_vehicles = null;
    if (disconnected) live.channels = live.channels?.map(channel => ({...channel, status:'Sin conexión'}));
    render({...current, live});
    const next = Math.min(occupancyUntil > now ? occupancyUntil : Infinity,
      vehiclesUntil > now ? vehiclesUntil : Infinity);
    if (!disconnected && Number.isFinite(next)) expiry = setTimeout(updateLive, next - now);
  }
  async function refresh() {
    if (stopped || busy || document.hidden) return;
    busy = true;
    const sent = performance.now();
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 5000);
    try {
      const response = await fetch(root.dataset.metricsUrl, {cache:'no-store', signal:controller.signal});
      if (!response.ok || response.redirected) throw Error();
      const data = await response.json();
      if (stopped) return;
      current = data;
      occupancyUntil = sent + (data.live.occupancy?.observation_ms ?? data.live.camera?.observation_ms ?? Infinity);
      vehiclesUntil = sent + (data.live.vehicles_ms ?? Infinity);
      updateLive();
      root.dataset.stale = 'false';
      status.textContent = 'Actualizado ' + new Date(data.queried_at).toLocaleTimeString('es-CL', {hour:'2-digit', minute:'2-digit'});
    } catch (_) {
      root.dataset.stale = 'true';
      updateLive(true);
      status.textContent = 'Sin conexión · valores sin actualizar';
    } finally { clearTimeout(timeout); busy = false; }
  }
  refresh();
  const timer = setInterval(refresh, 2000);
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden) {
      updateLive(root.dataset.stale === 'true');
      refresh();
    }
  });
  addEventListener('pagehide', () => { stopped = true; clearInterval(timer); clearTimeout(expiry); });
})();
