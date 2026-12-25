document.addEventListener('DOMContentLoaded', () => {
  const container = document.getElementById('cpd-globe-mount');
  if (!container || typeof Globe === 'undefined') {
    const fallback = document.getElementById('cpd-globe-fallback');
    if (fallback) fallback.classList.remove('hidden');
    return;
  }

  const HUBS = [
    { name: 'PVG · Shanghai', lat: 31.2304, lng: 121.4737 },
    { name: 'SZX · Shenzhen', lat: 22.5431, lng: 114.0579 },
    { name: 'DXB · Dubai', lat: 25.2532, lng: 55.3657 },
    { name: 'FRA · Frankfurt', lat: 50.0379, lng: 8.5622 },
    { name: 'LHR · London', lat: 51.5074, lng: -0.1278 },
    { name: 'JFK · New York', lat: 40.7128, lng: -74.0060 },
    { name: 'LOS · Lagos', lat: 6.5244, lng: 3.3792 },
    { name: 'ZRH · Zurich', lat: 47.3769, lng: 8.5417 },
  ];

  // Live animated transcontinental flight corridors
  const ARCS = [
    { startLat: 31.2304, startLng: 121.4737, endLat: 25.2532, endLng: 55.3657, color: ['#DFC07D', '#38BDF8'] },
    { startLat: 25.2532, startLng: 55.3657, endLat: 50.0379, endLng: 8.5622, color: ['#38BDF8', '#DFC07D'] },
    { startLat: 50.0379, startLng: 8.5622, endLat: 40.7128, endLng: -74.0060, color: ['#DFC07D', '#FAFAFA'] },
    { startLat: 22.5431, startLng: 114.0579, endLat: 51.5074, endLng: -0.1278, color: ['#DFC07D', '#38BDF8'] },
    { startLat: 51.5074, startLng: -0.1278, endLat: 40.7128, endLng: -74.0060, color: ['#38BDF8', '#DFC07D'] },
    { startLat: 51.5074, startLng: -0.1278, endLat: 6.5244, endLng: 3.3792, color: ['#DFC07D', '#38BDF8'] },
    { startLat: 25.2532, startLng: 55.3657, endLat: 47.3769, endLng: 8.5417, color: ['#FAFAFA', '#DFC07D'] },
  ];

  const getSize = () => Math.min(container.offsetWidth || 460, 500);
  const size = getSize();

  const globe = Globe()(container)
    .width(size)
    .height(size)
    .backgroundColor('rgba(0,0,0,0)')
    .globeImageUrl('https://unpkg.com/three-globe/example/img/earth-night.jpg')
    .bumpImageUrl('https://unpkg.com/three-globe/example/img/earth-topology.png')
    .showAtmosphere(true)
    .atmosphereColor('#DFC07D')
    .atmosphereAltitude(0.18)
    .arcsData(ARCS)
    .arcColor('color')
    .arcStroke(0.65)
    .arcAltitudeAutoScale(0.38)
    .arcDashLength(0.42)
    .arcDashGap(0.24)
    .arcDashInitialGap(() => Math.random())
    .arcDashAnimateTime(2600)
    .pointsData(HUBS)
    .pointColor(() => '#DFC07D')
    .pointAltitude(0.015)
    .pointRadius(0.55)
    .ringsData(HUBS)
    .ringColor(() => (t) => `rgba(223, 192, 125, ${Math.max(0, 1 - t)})`)
    .ringMaxRadius(3.8)
    .ringPropagationSpeed(1.6)
    .ringRepeatPeriod(1800);

  // Center initial camera overlooking Europe, Middle East, Asia & North Atlantic
  globe.pointOfView({ lat: 30, lng: 28, altitude: 2.15 }, 0);

  const controls = globe.controls();
  controls.enableZoom = false;
  controls.enablePan = false;
  controls.autoRotate = true;
  controls.autoRotateSpeed = 0.55;
  controls.dampingFactor = 0.08;

  // Gentle uniform illumination so the full sphere stays evenly legible (never half-black)
  const scene = globe.scene();
  if (scene && scene.children) {
    scene.children.forEach((child) => {
      if (child.isAmbientLight) {
        child.intensity = 2.6;
      }
      if (child.isDirectionalLight) {
        child.intensity = 1.15;
      }
    });
  }

  window.addEventListener('resize', () => {
    const s = getSize();
    globe.width(s).height(s);
  });
});
