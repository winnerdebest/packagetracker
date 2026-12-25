(function () {
  const initialScript = document.getElementById('cpd-telemetry-data');
  if (!initialScript) return;

  let telemetry = JSON.parse(initialScript.textContent);
  const apiUrl = initialScript.dataset.apiUrl;

  const TILE_LAYERS = {
    dark: {
      base: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}',
      labels: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}',
      paneClass: 'cpd-tiles-dark',
    },
    clean: {
      base: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}',
      labels: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}',
      paneClass: 'cpd-tiles-clean',
    },
    satellite: {
      base: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
      labels: 'https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}',
      paneClass: 'cpd-tiles-satellite',
    },
  };

  let map = null;
  let activeBaseLayer = null;
  let activeLabelLayer = null;
  let routeGroup = null;
  let liveMarker = null;
  let lastBounds = null;
  let hasInitialFit = false;

  function getFitPadding() {
    const isDesktop = window.matchMedia('(min-width: 1024px)').matches;
    if (isDesktop) {
      return { paddingTopLeft: [465, 76], paddingBottomRight: [56, 95], maxZoom: 11 };
    }
    const sheetEl = document.getElementById('cpd-manifest-drawer');
    const state = sheetEl ? sheetEl.dataset.sheetState : 'half';
    const bottomPad = state === 'peek' ? 175 : Math.round(window.innerHeight * 0.48);
    return { paddingTopLeft: [28, 72], paddingBottomRight: [28, bottomPad], maxZoom: 11 };
  }

  function computeHeadingDeg(fromLat, fromLon, toLat, toLon) {
    // Visual screen-space heading angle (0deg = North/up, 90deg = East/right)
    const dLat = toLat - fromLat;
    const dLon = (toLon - fromLon) * Math.cos(((fromLat + toLat) / 2) * (Math.PI / 180));
    if (Math.abs(dLat) < 1e-5 && Math.abs(dLon) < 1e-5) return 45;
    const rad = Math.atan2(dLon, dLat);
    return (rad * 180) / Math.PI;
  }

  function resolveHeading(data) {
    const rem = data.remaining_arc || [];
    if (rem.length >= 2) {
      return computeHeadingDeg(rem[0][0], rem[0][1], rem[1][0], rem[1][1]);
    }
    const done = data.completed_arc || [];
    if (done.length >= 2) {
      return computeHeadingDeg(done[done.length - 2][0], done[done.length - 2][1], done[done.length - 1][0], done[done.length - 1][1]);
    }
    return 45;
  }

  function createMap() {
    const el = document.getElementById('cpd-radar-map');
    if (!el) return;

    map = L.map(el, {
      zoomControl: false,
      attributionControl: false,
      worldCopyJump: true,
      minZoom: 2,
      maxZoom: 16,
    }).setView([telemetry.live_lat || 30, telemetry.live_lon || 10], 3);

    L.control.zoom({ position: 'topright' }).addTo(map);
    routeGroup = L.layerGroup().addTo(map);

    setLayer('dark');
    renderMapTelemetry(telemetry, true);

    setTimeout(() => map.invalidateSize(), 120);
  }

  function setLayer(layerKey) {
    const cfg = TILE_LAYERS[layerKey] || TILE_LAYERS.dark;
    if (activeBaseLayer) map.removeLayer(activeBaseLayer);
    if (activeLabelLayer) map.removeLayer(activeLabelLayer);

    activeBaseLayer = L.tileLayer(cfg.base, { maxZoom: 16 }).addTo(map);
    activeLabelLayer = L.tileLayer(cfg.labels, { maxZoom: 16, opacity: 0.72 }).addTo(map);

    const tilePane = map.getPane('tilePane');
    if (tilePane) {
      tilePane.classList.remove('cpd-tiles-dark', 'cpd-tiles-clean', 'cpd-tiles-satellite');
      tilePane.classList.add(cfg.paneClass);
    }

    document.querySelectorAll('[data-map-layer]').forEach((btn) => {
      const isMatch = btn.dataset.mapLayer === layerKey;
      btn.setAttribute('aria-pressed', isMatch ? 'true' : 'false');
      if (isMatch) {
        btn.style.backgroundColor = '#FAFAFA';
        btn.style.color = '#09090B';
      } else {
        btn.style.backgroundColor = 'transparent';
        btn.style.color = '#A1A1AA';
      }
    });
  }

  function escapeHtml(str) {
    return String(str || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function renderMapTelemetry(data, shouldFit) {
    if (!map || !routeGroup) return;
    routeGroup.clearLayers();
    liveMarker = null;

    const boundsPts = [];
    const completed = data.completed_arc || [];
    const remaining = data.remaining_arc || [];

    // Completed geodesic arc: soft ambient glow + crisp luminous gold/amber line
    if (completed.length > 1) {
      const strokeColor = data.is_paused ? '#F59E0B' : data.effective_status === 'DELIVERED' ? '#34D399' : '#DFC07D';
      L.polyline(completed, {
        color: strokeColor,
        weight: 10,
        opacity: 0.14,
        lineCap: 'round',
      }).addTo(routeGroup);

      L.polyline(completed, {
        color: strokeColor,
        weight: 3,
        opacity: 0.98,
        lineCap: 'round',
      }).addTo(routeGroup);

      completed.forEach((p) => boundsPts.push(p));
    }

    // Remaining corridor trajectory: animated dashed path
    if (remaining.length > 1) {
      L.polyline(remaining, {
        color: '#71717A',
        weight: 2.2,
        opacity: 0.88,
        dashArray: '6, 8',
        lineCap: 'round',
        className: data.is_paused ? '' : 'cpd-animated-dash',
      }).addTo(routeGroup);

      remaining.forEach((p) => boundsPts.push(p));
    }

    // Waypoints: origin, intermediate hubs, destination
    const waypoints = data.waypoints || [];
    waypoints.forEach((wp, idx) => {
      const isOrigin = idx === 0;
      const isDest = idx === waypoints.length - 1 && waypoints.length > 1;
      boundsPts.push([wp.lat, wp.lon]);

      const popupHtml = `
        <div style="min-width:175px;">
          <div style="font-family:'IBM Plex Mono',monospace;font-size:10px;font-weight:600;color:#DFC07D;margin-bottom:3px;">
            ${isOrigin ? 'ORIGIN GATEWAY' : isDest ? 'DESTINATION' : 'TRANSIT HUB'}
          </div>
          <div style="font-size:13px;font-weight:700;color:#FAFAFA;">${escapeHtml(wp.short_city || wp.city)}</div>
          <div style="font-size:11.5px;color:#A1A1AA;margin-top:2px;">${escapeHtml(wp.title)}</div>
          ${wp.scheduled_at ? `<div style="font-family:'IBM Plex Mono',monospace;font-size:10px;color:#DFC07D;margin-top:6px;">${escapeHtml(wp.scheduled_at)}</div>` : ''}
        </div>
      `;

      if (isOrigin) {
        L.circleMarker([wp.lat, wp.lon], {
          radius: 5.5,
          fillColor: '#DFC07D',
          color: '#09090B',
          weight: 2.5,
          fillOpacity: 1,
        })
          .bindTooltip(`${escapeHtml(data.origin_code)} · ${escapeHtml(wp.short_city.split(',')[0])}`, {
            permanent: true,
            direction: 'bottom',
            offset: [0, 9],
            className: 'cpd-map-tooltip',
          })
          .bindPopup(popupHtml)
          .addTo(routeGroup);
      } else if (isDest) {
        const destIcon = L.divIcon({
          className: '',
          html: `<div style="width:14px;height:14px;border-radius:50%;background:${data.effective_status === 'DELIVERED' ? '#34D399' : '#FAFAFA'};border:3px solid #09090B;box-shadow:0 0 0 1.5px rgba(255,255,255,0.45), 0 4px 12px rgba(0,0,0,0.5);"></div>`,
          iconSize: [14, 14],
          iconAnchor: [7, 7],
        });
        L.marker([wp.lat, wp.lon], { icon: destIcon })
          .bindTooltip(`${escapeHtml(data.destination_code)} · ${escapeHtml(wp.short_city.split(',')[0])}`, {
            permanent: true,
            direction: 'bottom',
            offset: [0, 10],
            className: 'cpd-map-tooltip',
          })
          .bindPopup(popupHtml)
          .addTo(routeGroup);
      } else {
        L.circleMarker([wp.lat, wp.lon], {
          radius: 4.5,
          fillColor: wp.passed ? '#DFC07D' : '#18181B',
          color: wp.passed ? '#09090B' : '#A1A1AA',
          weight: 2,
          fillOpacity: 1,
        })
          .bindTooltip(escapeHtml(wp.short_city.split(',')[0]), {
            direction: 'top',
            offset: [0, -7],
            className: 'cpd-map-tooltip',
          })
          .bindPopup(popupHtml)
          .addTo(routeGroup);
      }
    });

    // Live Directional Aircraft / Hold / Delivered Marker
    if (typeof data.live_lat === 'number' && typeof data.live_lon === 'number') {
      const heading = resolveHeading(data);
      const stateClass = data.is_paused
        ? 'is-paused'
        : data.effective_status === 'DELIVERED'
        ? 'is-delivered'
        : '';

      let innerSvg = '';
      if (data.is_paused) {
        // Hold / Pause icon
        innerSvg = `
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
            <rect x="6" y="4" width="4" height="16" rx="1"/>
            <rect x="14" y="4" width="4" height="16" rx="1"/>
          </svg>
        `;
      } else if (data.effective_status === 'DELIVERED') {
        innerSvg = `
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
            <path d="M20 6 9 17l-5-5"/>
          </svg>
        `;
      } else {
        // Top-down sleek directional aircraft pointing north (0deg), rotated to live flight heading
        innerSvg = `
          <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" style="transform: rotate(${heading.toFixed(1)}deg);">
            <path d="M12 2L14.2 9.2L21 11.8V14L14.2 12.6L13.7 18.2L16.5 20V21.5L12 20.3L7.5 21.5V20L10.3 18.2L9.8 12.6L3 14V11.8L9.8 9.2L12 2Z"/>
          </svg>
        `;
      }

      const liveIcon = L.divIcon({
        className: '',
        html: `
          <div class="cpd-aircraft-marker ${stateClass}">
            <div class="cpd-aircraft-ring"></div>
            <div class="cpd-aircraft-badge">${innerSvg}</div>
          </div>
        `,
        iconSize: [40, 40],
        iconAnchor: [20, 20],
      });

      const livePopup = `
        <div style="min-width:195px;">
          <div style="font-family:'IBM Plex Mono',monospace;font-size:10px;font-weight:700;color:${data.is_paused ? '#F59E0B' : data.effective_status === 'DELIVERED' ? '#34D399' : '#38BDF8'};margin-bottom:3px;">
            ${data.is_paused ? 'SHIPMENT ON HOLD' : escapeHtml(data.effective_status_display).toUpperCase()}
          </div>
          <div style="font-size:13px;font-weight:700;color:#FAFAFA;">${escapeHtml(data.active_leg_label)}</div>
          ${data.is_paused && data.pause_reason ? `<div style="font-size:11.5px;color:#FCD34D;margin-top:4px;line-height:1.4;">${escapeHtml(data.pause_reason)}</div>` : ''}
          <div style="font-family:'IBM Plex Mono',monospace;font-size:10px;color:#A1A1AA;margin-top:6px;">
            ${data.live_lat.toFixed(4)}°, ${data.live_lon.toFixed(4)}°
          </div>
        </div>
      `;

      liveMarker = L.marker([data.live_lat, data.live_lon], {
        icon: liveIcon,
        zIndexOffset: 500,
      })
        .bindPopup(livePopup)
        .addTo(routeGroup);

      boundsPts.push([data.live_lat, data.live_lon]);
    }

    if (boundsPts.length > 1) {
      lastBounds = L.latLngBounds(boundsPts);
      if (shouldFit && !hasInitialFit) {
        map.fitBounds(lastBounds, getFitPadding());
        hasInitialFit = true;
      }
    } else if (boundsPts.length === 1 && shouldFit && !hasInitialFit) {
      map.setView(boundsPts[0], 9);
      hasInitialFit = true;
    }
  }

  function updateDomFromTelemetry(data) {
    const statusPill = document.getElementById('cpd-live-status-pill');
    if (statusPill) {
      statusPill.className = `cpd-pill cpd-status-${data.effective_status}`;
      statusPill.innerHTML = `<span class="cpd-pill-dot"></span><span>${escapeHtml(data.effective_status_display)}</span>`;
    }

    const progLabel = document.getElementById('cpd-progress-label');
    if (progLabel) progLabel.textContent = `${data.progress_percent}%`;

    const progBar = document.getElementById('cpd-progress-bar');
    if (progBar) {
      progBar.style.width = `${data.progress_percent}%`;
      progBar.style.backgroundColor = data.is_paused
        ? '#F59E0B'
        : data.effective_status === 'DELIVERED'
        ? '#34D399'
        : '#DFC07D';
    }

    const hudLeg = document.getElementById('cpd-hud-leg');
    if (hudLeg) hudLeg.textContent = data.active_leg_label;

    const hudDist = document.getElementById('cpd-hud-remaining');
    if (hudDist) {
      hudDist.textContent = data.effective_status === 'DELIVERED' ? '0 km' : `${Number(data.remaining_km).toLocaleString()} km`;
    }

    const hudDot = document.getElementById('cpd-hud-dot');
    if (hudDot) {
      hudDot.style.backgroundColor = data.is_paused
        ? '#F59E0B'
        : data.effective_status === 'DELIVERED'
        ? '#34D399'
        : '#38BDF8';
    }

    const hudStatusLabel = document.getElementById('cpd-hud-status-label');
    if (hudStatusLabel) {
      hudStatusLabel.textContent = data.is_paused ? 'HOLD ACTIVE' : data.effective_status === 'DELIVERED' ? 'DELIVERED' : 'LIVE FLIGHT';
    }

    const etaShort = document.getElementById('cpd-eta-short');
    if (etaShort && data.estimated_delivery_short) {
      etaShort.textContent = data.is_paused ? 'Paused' : `ETA ${data.estimated_delivery_short}`;
    }

    const coordsEl = document.getElementById('cpd-live-coords');
    if (coordsEl && typeof data.live_lat === 'number') {
      coordsEl.textContent = `${data.live_lat.toFixed(4)}°, ${data.live_lon.toFixed(4)}°`;
    }

    const holdBanner = document.getElementById('cpd-hold-banner');
    const holdReasonText = document.getElementById('cpd-hold-reason-text');
    const holdTimeText = document.getElementById('cpd-hold-time-text');
    if (holdBanner) {
      if (data.is_paused && data.pause_reason) {
        holdBanner.classList.remove('hidden');
        if (holdReasonText) holdReasonText.textContent = data.pause_reason;
        if (holdTimeText) holdTimeText.textContent = data.paused_at_display ? `Logged ${data.paused_at_display}` : '';
      } else {
        holdBanner.classList.add('hidden');
      }
    }

    document.querySelectorAll('[data-milestone-step]').forEach((stepEl) => {
      const idx = parseInt(stepEl.dataset.milestoneStep, 10);
      const bar = stepEl.querySelector('.cpd-seg-bar');
      if (!bar) return;
      if (idx <= data.milestone_stage) {
        bar.style.backgroundColor = data.is_paused && idx === data.milestone_stage
          ? '#F59E0B'
          : data.effective_status === 'DELIVERED'
          ? '#34D399'
          : '#DFC07D';
      } else {
        bar.style.backgroundColor = 'rgba(255,255,255,0.12)';
      }
    });

    const timelineList = document.getElementById('cpd-timeline-list');
    if (timelineList && Array.isArray(data.events)) {
      if (data.events.length === 0) {
        timelineList.innerHTML = `<div class="text-sm text-[#A1A1AA] py-4">Awaiting first corridor scan.</div>`;
      } else {
        timelineList.innerHTML = data.events
          .map((ev, idx) => {
            const isLatest = idx === 0;
            const dotColor = ev.is_hold_event
              ? '#F59E0B'
              : ev.status === 'DELIVERED'
              ? '#34D399'
              : isLatest
              ? '#38BDF8'
              : '#DFC07D';
            const inner = ev.is_hold_event
              ? `<div class="cpd-alert-hold p-3.5">
                   <div class="flex items-center justify-between gap-2">
                     <div class="text-xs font-bold text-amber-300">${escapeHtml(ev.title)}</div>
                     <span class="font-mono-num text-[10px] text-amber-300/80">${escapeHtml(ev.timestamp_display)}</span>
                   </div>
                   <div class="text-xs text-amber-100/95 mt-1 leading-relaxed">${escapeHtml(ev.notes)}</div>
                   <div class="text-[11px] text-amber-200/75 mt-1.5">${escapeHtml(ev.city)}</div>
                 </div>`
              : `<div>
                   <div class="flex items-start justify-between gap-2">
                     <div class="text-[13px] font-semibold text-[#FAFAFA]">${escapeHtml(ev.title)}</div>
                     ${isLatest ? `<span class="font-mono-num text-[10px] px-2 py-0.5 rounded-full bg-white/[0.07] text-[#DFC07D] shrink-0">Now</span>` : ''}
                   </div>
                   <div class="text-xs text-[#A1A1AA] mt-0.5">${escapeHtml(ev.city)}</div>
                   ${ev.notes ? `<p class="text-xs text-[#71717A] mt-1 leading-relaxed">${escapeHtml(ev.notes)}</p>` : ''}
                   <div class="font-mono-num text-[10.5px] text-[#71717A] mt-1.5">${escapeHtml(ev.timestamp_display)}</div>
                 </div>`;
            return `
              <div class="relative pl-6 pb-5 last:pb-0">
                ${idx < data.events.length - 1 ? '<span class="absolute left-[4.5px] top-4 bottom-0 w-px bg-white/[0.09]"></span>' : ''}
                <span class="absolute left-0 top-1.5 w-[10px] h-[10px] rounded-full border-2 border-[#0E0E12]" style="background:${dotColor};"></span>
                ${inner}
              </div>
            `;
          })
          .join('');
      }
    }
  }

  async function pollTelemetry() {
    if (!apiUrl) return;
    try {
      const res = await fetch(apiUrl, { headers: { Accept: 'application/json' } });
      if (!res.ok) return;
      const fresh = await res.json();
      telemetry = fresh;
      renderMapTelemetry(telemetry, false);
      updateDomFromTelemetry(telemetry);
    } catch (_) {}
  }

  document.addEventListener('DOMContentLoaded', () => {
    createMap();

    document.querySelectorAll('[data-map-layer]').forEach((btn) => {
      btn.addEventListener('click', () => setLayer(btn.dataset.mapLayer));
    });

    const recenterBtn = document.getElementById('cpd-btn-recenter');
    const focusBtn = document.getElementById('cpd-btn-focus');
    const mobileFocusBtn = document.getElementById('cpd-mobile-focus');
    const mobileRecenterBtn = document.getElementById('cpd-mobile-recenter');

    function doRecenter() {
      if (map && lastBounds) {
        map.fitBounds(lastBounds, getFitPadding());
      }
    }

    function doFocusLive() {
      if (map && typeof telemetry.live_lat === 'number') {
        const isDesktop = window.matchMedia('(min-width: 1024px)').matches;
        if (!isDesktop) {
          setSheetState('peek');
        }
        map.flyTo([telemetry.live_lat, telemetry.live_lon], 6, { duration: 0.9 });
        if (liveMarker) liveMarker.openPopup();
      }
    }

    if (recenterBtn) recenterBtn.addEventListener('click', doRecenter);
    if (mobileRecenterBtn) mobileRecenterBtn.addEventListener('click', doRecenter);
    if (focusBtn) focusBtn.addEventListener('click', doFocusLive);
    if (mobileFocusBtn) mobileFocusBtn.addEventListener('click', doFocusLive);

    // Native-feeling Mobile Draggable Bottom Sheet (peek / half / full)
    const sheet = document.getElementById('cpd-manifest-drawer');
    const handle = document.getElementById('cpd-sheet-handle');
    const stateToggleBtn = document.getElementById('cpd-sheet-cycle-btn');
    const STATES = ['peek', 'half', 'full'];

    function setSheetState(nextState) {
      if (!sheet) return;
      sheet.dataset.sheetState = nextState;
      if (stateToggleBtn) {
        stateToggleBtn.textContent =
          nextState === 'full' ? 'Show Map' : nextState === 'peek' ? 'Expand' : 'Full View';
      }
      if (!window.matchMedia('(min-width: 1024px)').matches && map && lastBounds && nextState !== 'full') {
        setTimeout(() => map.fitBounds(lastBounds, getFitPadding()), 220);
      }
    }

    if (sheet && !sheet.dataset.sheetState) {
      sheet.dataset.sheetState = 'half';
    }

    if (stateToggleBtn) {
      stateToggleBtn.addEventListener('click', () => {
        const cur = sheet.dataset.sheetState || 'half';
        if (cur === 'half') setSheetState('full');
        else if (cur === 'full') setSheetState('peek');
        else setSheetState('half');
      });
    }

    if (handle && sheet) {
      let startY = 0;
      let dragging = false;

      handle.addEventListener('touchstart', (e) => {
        if (window.matchMedia('(min-width: 1024px)').matches) return;
        startY = e.touches[0].clientY;
        dragging = true;
        sheet.classList.add('is-dragging');
      }, { passive: true });

      handle.addEventListener('touchend', (e) => {
        if (!dragging) return;
        dragging = false;
        sheet.classList.remove('is-dragging');
        const endY = e.changedTouches[0].clientY;
        const dy = endY - startY;
        const curIdx = STATES.indexOf(sheet.dataset.sheetState || 'half');
        if (dy < -36 && curIdx < STATES.length - 1) {
          setSheetState(STATES[curIdx + 1]);
        } else if (dy > 36 && curIdx > 0) {
          setSheetState(STATES[curIdx - 1]);
        } else if (Math.abs(dy) < 12) {
          // Simple tap cycles cleanly
          setSheetState(curIdx === 2 ? 'half' : curIdx === 0 ? 'half' : 'full');
        }
      });

      handle.addEventListener('click', (e) => {
        if (window.matchMedia('(min-width: 1024px)').matches) return;
        if (e.target.closest('button')) return;
        const cur = sheet.dataset.sheetState || 'half';
        setSheetState(cur === 'full' ? 'half' : 'full');
      });
    }

    window.addEventListener('resize', () => {
      if (map) map.invalidateSize();
    });

    try {
      const key = 'cpd_recent_tracks';
      const existing = JSON.parse(localStorage.getItem(key) || '[]').filter(
        (item) => item.tracking_number !== telemetry.tracking_number
      );
      existing.unshift({
        tracking_number: telemetry.tracking_number,
        route: `${telemetry.origin_code} → ${telemetry.destination_code}`,
        status: telemetry.effective_status_display,
      });
      localStorage.setItem(key, JSON.stringify(existing.slice(0, 5)));
    } catch (_) {}

    setInterval(pollTelemetry, 6000);
  });
})();
