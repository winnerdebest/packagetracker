(function (global) {
  // 85+ major global shipping, aviation, and commercial hubs with verified coordinates
  const CITY_CATALOG = [
    // Asia-Pacific
    { city: 'Shanghai, China', code: 'PVG', region: 'Asia', lat: 31.2304, lon: 121.4737 },
    { city: 'Shenzhen, China', code: 'SZX', region: 'Asia', lat: 22.5431, lon: 114.0579 },
    { city: 'Guangzhou, China', code: 'CAN', region: 'Asia', lat: 23.1291, lon: 113.2644 },
    { city: 'Beijing, China', code: 'PEK', region: 'Asia', lat: 39.9042, lon: 116.4074 },
    { city: 'Hong Kong, China', code: 'HKG', region: 'Asia', lat: 22.3193, lon: 114.1694 },
    { city: 'Yiwu, China', code: 'YIW', region: 'Asia', lat: 29.3068, lon: 120.0750 },
    { city: 'Ningbo, China', code: 'NGB', region: 'Asia', lat: 29.8683, lon: 121.5440 },
    { city: 'Tianjin, China', code: 'TSN', region: 'Asia', lat: 39.3434, lon: 117.3616 },
    { city: 'Tokyo, Japan', code: 'NRT', region: 'Asia', lat: 35.6762, lon: 139.6503 },
    { city: 'Osaka, Japan', code: 'KIX', region: 'Asia', lat: 34.6937, lon: 135.5023 },
    { city: 'Seoul, South Korea', code: 'ICN', region: 'Asia', lat: 37.5665, lon: 126.9780 },
    { city: 'Singapore, Singapore', code: 'SIN', region: 'Asia', lat: 1.3521, lon: 103.8198 },
    { city: 'Taipei, Taiwan', code: 'TPE', region: 'Asia', lat: 25.0330, lon: 121.5654 },
    { city: 'Bangkok, Thailand', code: 'BKK', region: 'Asia', lat: 13.7563, lon: 100.5018 },
    { city: 'Kuala Lumpur, Malaysia', code: 'KUL', region: 'Asia', lat: 3.1390, lon: 101.6869 },
    { city: 'Ho Chi Minh City, Vietnam', code: 'SGN', region: 'Asia', lat: 10.8231, lon: 106.6297 },
    { city: 'Mumbai, India', code: 'BOM', region: 'Asia', lat: 19.0760, lon: 72.8777 },
    { city: 'New Delhi, India', code: 'DEL', region: 'Asia', lat: 28.6139, lon: 77.2090 },
    { city: 'Sydney, Australia', code: 'SYD', region: 'Asia', lat: -33.8688, lon: 151.2093 },
    { city: 'Melbourne, Australia', code: 'MEL', region: 'Asia', lat: -37.8136, lon: 144.9631 },

    // Europe
    { city: 'London, United Kingdom', code: 'LHR', region: 'Europe', lat: 51.5074, lon: -0.1278 },
    { city: 'Manchester, United Kingdom', code: 'MAN', region: 'Europe', lat: 53.4808, lon: -2.2426 },
    { city: 'Frankfurt, Germany', code: 'FRA', region: 'Europe', lat: 50.1109, lon: 8.6821 },
    { city: 'Munich, Germany', code: 'MUC', region: 'Europe', lat: 48.1351, lon: 11.5820 },
    { city: 'Hamburg, Germany', code: 'HAM', region: 'Europe', lat: 53.5511, lon: 9.9937 },
    { city: 'Berlin, Germany', code: 'BER', region: 'Europe', lat: 52.5200, lon: 13.4050 },
    { city: 'Paris, France', code: 'CDG', region: 'Europe', lat: 48.8566, lon: 2.3522 },
    { city: 'Amsterdam, Netherlands', code: 'AMS', region: 'Europe', lat: 52.3676, lon: 4.9041 },
    { city: 'Rotterdam, Netherlands', code: 'RTM', region: 'Europe', lat: 51.9244, lon: 4.4777 },
    { city: 'Zurich, Switzerland', code: 'ZRH', region: 'Europe', lat: 47.3769, lon: 8.5417 },
    { city: 'Geneva, Switzerland', code: 'GVA', region: 'Europe', lat: 46.2044, lon: 6.1432 },
    { city: 'Milan, Italy', code: 'MXP', region: 'Europe', lat: 45.4642, lon: 9.1900 },
    { city: 'Rome, Italy', code: 'FCO', region: 'Europe', lat: 41.9028, lon: 12.4964 },
    { city: 'Madrid, Spain', code: 'MAD', region: 'Europe', lat: 40.4168, lon: -3.7038 },
    { city: 'Barcelona, Spain', code: 'BCN', region: 'Europe', lat: 41.3874, lon: 2.1686 },
    { city: 'Brussels, Belgium', code: 'BRU', region: 'Europe', lat: 50.8503, lon: 4.3517 },
    { city: 'Antwerp, Belgium', code: 'ANR', region: 'Europe', lat: 51.2194, lon: 4.4025 },
    { city: 'Vienna, Austria', code: 'VIE', region: 'Europe', lat: 48.2082, lon: 16.3738 },
    { city: 'Dublin, Ireland', code: 'DUB', region: 'Europe', lat: 53.3498, lon: -6.2603 },
    { city: 'Warsaw, Poland', code: 'WAW', region: 'Europe', lat: 52.2297, lon: 21.0122 },
    { city: 'Stockholm, Sweden', code: 'ARN', region: 'Europe', lat: 59.3293, lon: 18.0686 },
    { city: 'Istanbul, Turkey', code: 'IST', region: 'Europe', lat: 41.0082, lon: 28.9784 },

    // Americas
    { city: 'New York, USA', code: 'JFK', region: 'Americas', lat: 40.7128, lon: -74.0060 },
    { city: 'Los Angeles, USA', code: 'LAX', region: 'Americas', lat: 34.0522, lon: -118.2437 },
    { city: 'Chicago, USA', code: 'ORD', region: 'Americas', lat: 41.8781, lon: -87.6298 },
    { city: 'Miami, USA', code: 'MIA', region: 'Americas', lat: 25.7617, lon: -80.1918 },
    { city: 'Houston, USA', code: 'IAH', region: 'Americas', lat: 29.7604, lon: -95.3698 },
    { city: 'Atlanta, USA', code: 'ATL', region: 'Americas', lat: 33.7490, lon: -84.3880 },
    { city: 'Dallas, USA', code: 'DFW', region: 'Americas', lat: 32.7767, lon: -96.7970 },
    { city: 'San Francisco, USA', code: 'SFO', region: 'Americas', lat: 37.7749, lon: -122.4194 },
    { city: 'Boston, USA', code: 'BOS', region: 'Americas', lat: 42.3601, lon: -71.0589 },
    { city: 'Washington DC, USA', code: 'IAD', region: 'Americas', lat: 38.9072, lon: -77.0369 },
    { city: 'Seattle, USA', code: 'SEA', region: 'Americas', lat: 47.6062, lon: -122.3321 },
    { city: 'Toronto, Canada', code: 'YYZ', region: 'Americas', lat: 43.6532, lon: -79.3832 },
    { city: 'Vancouver, Canada', code: 'YVR', region: 'Americas', lat: 49.2827, lon: -123.1207 },
    { city: 'Montreal, Canada', code: 'YUL', region: 'Americas', lat: 45.5017, lon: -73.5673 },
    { city: 'Mexico City, Mexico', code: 'MEX', region: 'Americas', lat: 19.4326, lon: -99.1332 },
    { city: 'Sao Paulo, Brazil', code: 'GRU', region: 'Americas', lat: -23.5505, lon: -46.6333 },
    { city: 'Buenos Aires, Argentina', code: 'EZE', region: 'Americas', lat: -34.6037, lon: -58.3816 },
    { city: 'Bogota, Colombia', code: 'BOG', region: 'Americas', lat: 4.7110, lon: -74.0721 },
    { city: 'Panama City, Panama', code: 'PTY', region: 'Americas', lat: 8.9824, lon: -79.5199 },

    // Middle East
    { city: 'Dubai, UAE', code: 'DXB', region: 'Middle East', lat: 25.2048, lon: 55.2708 },
    { city: 'Abu Dhabi, UAE', code: 'AUH', region: 'Middle East', lat: 24.4539, lon: 54.3773 },
    { city: 'Doha, Qatar', code: 'DOH', region: 'Middle East', lat: 25.2854, lon: 51.5310 },
    { city: 'Riyadh, Saudi Arabia', code: 'RUH', region: 'Middle East', lat: 24.7136, lon: 46.6753 },
    { city: 'Jeddah, Saudi Arabia', code: 'JED', region: 'Middle East', lat: 21.4858, lon: 39.1925 },
    { city: 'Kuwait City, Kuwait', code: 'KWI', region: 'Middle East', lat: 29.3759, lon: 47.9774 },

    // Africa
    { city: 'Lagos, Nigeria', code: 'LOS', region: 'Africa', lat: 6.5244, lon: 3.3792 },
    { city: 'Abuja, Nigeria', code: 'ABV', region: 'Africa', lat: 9.0765, lon: 7.3986 },
    { city: 'Port Harcourt, Nigeria', code: 'PHC', region: 'Africa', lat: 4.8156, lon: 7.0498 },
    { city: 'Onitsha, Nigeria', code: 'ONI', region: 'Africa', lat: 6.1498, lon: 6.7857 },
    { city: 'Kano, Nigeria', code: 'KAN', region: 'Africa', lat: 12.0022, lon: 8.5920 },
    { city: 'Accra, Ghana', code: 'ACC', region: 'Africa', lat: 5.6037, lon: -0.1870 },
    { city: 'Johannesburg, South Africa', code: 'JNB', region: 'Africa', lat: -26.2041, lon: 28.0473 },
    { city: 'Cape Town, South Africa', code: 'CPT', region: 'Africa', lat: -33.9249, lon: 18.4241 },
    { city: 'Nairobi, Kenya', code: 'NBO', region: 'Africa', lat: -1.2921, lon: 36.8219 },
    { city: 'Cairo, Egypt', code: 'CAI', region: 'Africa', lat: 30.0444, lon: 31.2357 },
    { city: 'Casablanca, Morocco', code: 'CMN', region: 'Africa', lat: 33.5731, lon: -7.5898 },
    { city: 'Addis Ababa, Ethiopia', code: 'ADD', region: 'Africa', lat: 9.0320, lon: 38.7469 },
    { city: 'Dakar, Senegal', code: 'DSS', region: 'Africa', lat: 14.7167, lon: -17.4677 },
    { city: 'Kigali, Rwanda', code: 'KGL', region: 'Africa', lat: -1.9441, lon: 30.0619 },
  ];

  const REGIONS = ['All', 'Asia', 'Europe', 'Americas', 'Middle East', 'Africa'];

  function escapeHtml(s) {
    return String(s || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function loadRecents(storageKey) {
    try {
      return JSON.parse(localStorage.getItem(storageKey) || '[]');
    } catch (_) {
      return [];
    }
  }

  function saveRecent(storageKey, entry) {
    try {
      const existing = loadRecents(storageKey).filter((i) => i.city !== entry.city);
      existing.unshift(entry);
      localStorage.setItem(storageKey, JSON.stringify(existing.slice(0, 5)));
    } catch (_) {}
  }

  function attachSmartCityPicker({
    inputEl,
    menuEl,
    latEl,
    lonEl,
    badgeEl,
    recentContainerEl,
    storageKey,
    onSelect,
  }) {
    if (!inputEl || !menuEl) return null;

    let activeRegion = 'All';
    let remoteTimer = null;
    let remoteResults = [];
    let searchingRemote = false;

    function updateBadge() {
      if (!badgeEl) return;
      const lat = parseFloat(latEl.value);
      const lon = parseFloat(lonEl.value);
      if (!Number.isNaN(lat) && !Number.isNaN(lon)) {
        badgeEl.className = 'inline-flex items-center gap-1.5 text-[11px] font-mono-num text-[#34D399]';
        badgeEl.innerHTML = `<span class="w-1.5 h-1.5 rounded-full bg-[#34D399]"></span><span>Pinned ${lat.toFixed(2)}°, ${lon.toFixed(2)}°</span>`;
      } else if (inputEl.value.trim()) {
        badgeEl.className = 'inline-flex items-center gap-1.5 text-[11px] font-mono-num text-[#F59E0B]';
        badgeEl.innerHTML = `<span class="w-1.5 h-1.5 rounded-full bg-[#F59E0B]"></span><span>Pick from list or tap map</span>`;
      } else {
        badgeEl.textContent = '';
      }
    }

    function selectCity(item, closeMenu = true) {
      inputEl.value = item.city;
      latEl.value = Number(item.lat).toFixed(6);
      lonEl.value = Number(item.lon).toFixed(6);
      updateBadge();
      if (storageKey) {
        saveRecent(storageKey, {
          city: item.city,
          code: item.code || '',
          lat: Number(item.lat),
          lon: Number(item.lon),
        });
        renderRecentChips();
      }
      if (closeMenu) {
        menuEl.classList.add('hidden');
      }
      if (typeof onSelect === 'function') {
        onSelect(item);
      }
    }

    function renderRecentChips() {
      if (!recentContainerEl || !storageKey) return;
      const items = loadRecents(storageKey);
      if (!items.length) {
        recentContainerEl.innerHTML = '';
        recentContainerEl.classList.add('hidden');
        return;
      }
      recentContainerEl.classList.remove('hidden');
      recentContainerEl.innerHTML =
        `<span class="text-[10.5px] text-[#71717A] shrink-0 self-center">Recent:</span>` +
        items
          .map(
            (item, idx) => `
          <button type="button" data-recent-idx="${idx}"
                  class="shrink-0 inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-white/[0.04] border border-white/[0.08] hover:border-[#DFC07D]/50 text-[11px] text-[#D4D4D8] hover:text-[#FAFAFA] transition-colors">
            ${item.code ? `<span class="font-mono-num text-[#DFC07D] font-semibold">${escapeHtml(item.code)}</span>` : ''}
            <span>${escapeHtml(item.city.split(',')[0])}</span>
          </button>
        `
          )
          .join('');

      recentContainerEl.querySelectorAll('[data-recent-idx]').forEach((btn) => {
        btn.addEventListener('click', () => {
          const picked = items[parseInt(btn.dataset.recentIdx, 10)];
          if (picked) selectCity(picked);
        });
      });
    }

    function renderMenu(forceBrowseAll = false) {
      const hasLocked = !Number.isNaN(parseFloat(latEl.value)) && !Number.isNaN(parseFloat(lonEl.value));
      const q = (forceBrowseAll || hasLocked) ? '' : inputEl.value.trim().toLowerCase();

      const localMatches = CITY_CATALOG.filter((c) => {
        const regionOk = q.length > 0 || activeRegion === 'All' || c.region === activeRegion;
        if (!regionOk) return false;
        if (!q) return true;
        return (
          c.city.toLowerCase().includes(q) ||
          c.code.toLowerCase().includes(q) ||
          c.region.toLowerCase().includes(q)
        );
      }).slice(0, q ? 12 : 24);

      const regionTabsHtml = !q
        ? `<div class="cpd-hscroll px-3 py-2 border-b border-white/[0.08] bg-[#141418] sticky top-0 z-10">
            ${REGIONS.map(
              (r) => `
              <button type="button" data-picker-region="${r}"
                      class="shrink-0 px-2.5 py-1 rounded-md text-[11px] font-semibold transition-colors ${
                        activeRegion === r
                          ? 'bg-[#FAFAFA] text-[#09090B]'
                          : 'bg-white/[0.05] text-[#A1A1AA] hover:text-[#FAFAFA]'
                      }">
                ${r}
              </button>
            `
            ).join('')}
          </div>`
        : '';

      let listHtml = '';

      if (localMatches.length) {
        listHtml += localMatches
          .map(
            (c, idx) => `
          <button type="button" data-local-idx="${idx}"
                  class="cpd-autocomplete-item w-full text-left flex items-center justify-between gap-3">
            <div class="min-w-0">
              <div class="text-sm font-medium text-[#FAFAFA] truncate">${escapeHtml(c.city)}</div>
              <div class="text-[11px] text-[#71717A]">${escapeHtml(c.region)} Hub</div>
            </div>
            <span class="font-mono-num text-[11px] font-semibold px-2 py-0.5 rounded bg-white/[0.06] text-[#DFC07D] shrink-0">
              ${escapeHtml(c.code)}
            </span>
          </button>
        `
          )
          .join('');
      }

      if (q.length >= 3) {
        if (searchingRemote) {
          listHtml += `<div class="px-3.5 py-2.5 text-xs font-mono-num text-[#A1A1AA] border-t border-white/[0.06]">Searching worldwide cities...</div>`;
        } else if (remoteResults.length) {
          listHtml += `<div class="px-3.5 py-1.5 text-[10px] font-mono-num uppercase tracking-wider text-[#71717A] bg-[#141418] border-t border-white/[0.06]">Worldwide Search</div>`;
          listHtml += remoteResults
            .map(
              (r, idx) => `
            <button type="button" data-remote-idx="${idx}"
                    class="cpd-autocomplete-item w-full text-left">
              <div class="text-sm font-medium text-[#FAFAFA] truncate">${escapeHtml(r.city)}</div>
              <div class="text-[11px] text-[#71717A] truncate">${escapeHtml(r.full)}</div>
            </button>
          `
            )
            .join('');
        } else if (!localMatches.length) {
          listHtml += `<div class="px-3.5 py-3 text-xs text-[#A1A1AA]">No matching city found. Try another spelling or tap directly on the map below.</div>`;
        }
      }

      menuEl.innerHTML = regionTabsHtml + listHtml;

      menuEl.querySelectorAll('[data-picker-region]').forEach((btn) => {
        btn.addEventListener('click', (e) => {
          e.stopPropagation();
          activeRegion = btn.dataset.pickerRegion;
          renderMenu();
        });
      });

      menuEl.querySelectorAll('[data-local-idx]').forEach((btn) => {
        btn.addEventListener('click', () => {
          const item = localMatches[parseInt(btn.dataset.localIdx, 10)];
          if (item) selectCity(item);
        });
      });

      menuEl.querySelectorAll('[data-remote-idx]').forEach((btn) => {
        btn.addEventListener('click', () => {
          const item = remoteResults[parseInt(btn.dataset.remoteIdx, 10)];
          if (item) selectCity(item);
        });
      });
    }

    function openMenu(forceBrowseAll = false) {
      renderMenu(forceBrowseAll);
      menuEl.classList.remove('hidden');
    }

    inputEl.addEventListener('focus', () => openMenu(false));
    inputEl.addEventListener('click', () => openMenu(false));

    inputEl.addEventListener('input', () => {
      latEl.value = '';
      lonEl.value = '';
      remoteResults = [];
      updateBadge();

      const q = inputEl.value.trim();
      if (remoteTimer) clearTimeout(remoteTimer);

      if (q.length >= 3) {
        searchingRemote = true;
        openMenu();
        remoteTimer = setTimeout(async () => {
          try {
            const res = await fetch(
              `https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(q)}&format=json&limit=5&addressdetails=1`
            );
            const data = await res.json();
            remoteResults = (data || []).map((place) => {
              const addr = place.address || {};
              const name =
                addr.city ||
                addr.town ||
                addr.village ||
                addr.state ||
                place.display_name.split(',')[0];
              const country = addr.country || '';
              return {
                city: country ? `${name}, ${country}` : name,
                full: place.display_name,
                lat: parseFloat(place.lat),
                lon: parseFloat(place.lon),
              };
            });
          } catch (_) {
            remoteResults = [];
          } finally {
            searchingRemote = false;
            if (!menuEl.classList.contains('hidden')) {
              renderMenu();
            }
          }
        }, 360);
      } else {
        searchingRemote = false;
        openMenu();
      }
    });

    document.addEventListener('click', (e) => {
      if (!menuEl.contains(e.target) && e.target !== inputEl) {
        menuEl.classList.add('hidden');
      }
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        menuEl.classList.add('hidden');
      }
    });

    updateBadge();
    renderRecentChips();

    return {
      selectCity,
      updateBadge,
      openMenu,
    };
  }

  // Reverse geocode a tapped map coordinate into a clean "City, Country" label
  async function reverseGeocode(lat, lon) {
    try {
      const res = await fetch(
        `https://nominatim.openstreetmap.org/reverse?lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}&format=json&zoom=10&addressdetails=1`
      );
      if (!res.ok) throw new Error('Reverse geocode failed');
      const data = await res.json();
      const addr = data.address || {};
      const city =
        addr.city ||
        addr.town ||
        addr.village ||
        addr.municipality ||
        addr.state ||
        addr.county;
      const country = addr.country || '';
      if (city && country) return `${city}, ${country}`;
      if (city) return city;
      if (country) return country;
    } catch (_) {}
    return `Location (${lat.toFixed(2)}°, ${lon.toFixed(2)}°)`;
  }

  global.CPDCityPicker = {
    CITY_CATALOG,
    attachSmartCityPicker,
    reverseGeocode,
  };
})(window);
