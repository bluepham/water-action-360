import React, { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import L from 'leaflet';
import {
  CloudRain,
  Crosshair,
  Download,
  Flame,
  Layers,
  Maximize2,
  Minimize2,
  Plus,
  Search,
  AlertTriangle,
} from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';
import { apiFetch, uploadMediaFile } from '../../services/api';

const MARKER_META: Record<string, { color: string; vi: string; en: string }> = {
  water_survey: { color: '#009FE3', vi: 'Điểm khảo sát nguồn nước', en: 'Water Survey Point' },
  verified_action: { color: '#22A447', vi: 'Hoạt động xanh đã xác minh', en: 'Verified Eco Action' },
  needs_survey: { color: '#F59E0B', vi: 'Điểm cần khảo sát thêm', en: 'Needs Further Survey' },
  pollution_alert: { color: '#DC2626', vi: 'Điểm nghi ngờ ô nhiễm / phản ánh', en: 'Suspected Pollution Alert' },
  stem_project: { color: '#7C3AED', vi: 'Dự án STEM', en: 'STEM Project' },
  trash_collection: { color: '#0DA6A6', vi: 'Điểm thu gom rác', en: 'Litter Cleanup Point' },
  unverified: { color: '#64748B', vi: 'Dữ liệu chờ kiểm duyệt', en: 'Unverified / Pending' },
};

// Major Vietnamese river & lake reference polylines for the Hydrological Overlay layer
const VIETNAM_RIVERS_GEOJSON: any = {
  type: 'FeatureCollection',
  features: [
    {
      type: 'Feature',
      properties: { name: 'Sông Sài Gòn' },
      geometry: {
        type: 'LineString',
        coordinates: [
          [106.645, 10.905],
          [106.688, 10.848],
          [106.715, 10.818],
          [106.712, 10.775],
          [106.742, 10.742],
        ],
      },
    },
    {
      type: 'Feature',
      properties: { name: 'Kênh Tham Lương – Bến Cát' },
      geometry: {
        type: 'LineString',
        coordinates: [
          [106.615, 10.831],
          [106.652, 10.838],
          [106.682, 10.842],
        ],
      },
    },
    {
      type: 'Feature',
      properties: { name: 'Sông Hồng – Hồ Tây (Hà Nội)' },
      geometry: {
        type: 'LineString',
        coordinates: [
          [105.805, 21.085],
          [105.835, 21.058],
          [105.862, 21.028],
        ],
      },
    },
    {
      type: 'Feature',
      properties: { name: 'Sông Hàn (Đà Nẵng)' },
      geometry: {
        type: 'LineString',
        coordinates: [
          [108.218, 16.042],
          [108.225, 16.068],
          [108.229, 16.091],
        ],
      },
    },
  ],
};

export const GreenMapPage: React.FC = () => {
  const { i18n } = useTranslation();
  const isVi = i18n.language !== 'en';
  const { user, openAuthModal } = useAuth();

  const [markers, setMarkers] = useState<any[]>([]);
  const [regionalStats, setRegionalStats] = useState<any>(null);
  const [selectedMarker, setSelectedMarker] = useState<any>(null);
  const [provinceFilter, setProvinceFilter] = useState('all');
  const [sourceFilter, setSourceFilter] = useState('all');
  const [statusFilter, setStatusFilter] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [weather, setWeather] = useState<any>(null);

  // Advanced GIS Toggles
  const [showHeatmap, setShowHeatmap] = useState(false);
  const [clusterMode, setClusterMode] = useState(false);
  const [showRiversLayer, setShowRiversLayer] = useState(true);
  const [topoTerrain, setTopoTerrain] = useState(false);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [addingMode, setAddingMode] = useState(false);

  // New Survey Point Form
  const [formTitle, setFormTitle] = useState('');
  const [formType, setFormType] = useState('water_survey');
  const [formSource, setFormSource] = useState('river');
  const [formProvince, setFormProvince] = useState('TP. Hồ Chí Minh');
  const [formLat, setFormLat] = useState<number>(10.832);
  const [formLng, setFormLng] = useState<number>(106.678);
  const [formPh, setFormPh] = useState<string>('');
  const [formDesc, setFormDesc] = useState('');
  const [formSolution, setFormSolution] = useState('');
  const [formImgUrl, setFormImgUrl] = useState('');
  const [gpsStatus, setGpsStatus] = useState('');

  const mapDivRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const baseTileRef = useRef<L.TileLayer | null>(null);
  const layerGroupRef = useRef<L.LayerGroup | null>(null);
  const riverLayerRef = useRef<L.GeoJSON | null>(null);

  const loadMarkers = () => {
    const params = new URLSearchParams();
    if (provinceFilter !== 'all') params.set('province', provinceFilter);
    if (sourceFilter !== 'all') params.set('water_source_type', sourceFilter);
    if (statusFilter !== 'all') params.set('review_status', statusFilter);
    apiFetch(`/api/map/markers?${params.toString()}`)
      .then((res) => {
        setMarkers(res.markers || []);
        setRegionalStats(res.regional_stats || null);
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadMarkers();
    apiFetch('/api/map/weather?lat=10.832&lng=106.678').then(setWeather).catch(() => {});
  }, [provinceFilter, sourceFilter, statusFilter]);

  // Initialize Leaflet Map
  useEffect(() => {
    if (!mapDivRef.current || mapRef.current) return;
    const map = L.map(mapDivRef.current, {
      center: [14.5, 107.2],
      zoom: 6,
      zoomControl: true,
    });
    baseTileRef.current = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 18,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);
    layerGroupRef.current = L.layerGroup().addTo(map);

    map.on('click', (ev: L.LeafletMouseEvent) => {
      setFormLat(Number(ev.latlng.lat.toFixed(3)));
      setFormLng(Number(ev.latlng.lng.toFixed(3)));
    });

    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  // Switch Base Standard OSM vs Topographic Terrain Layer
  useEffect(() => {
    if (!mapRef.current || !baseTileRef.current) return;
    mapRef.current.removeLayer(baseTileRef.current);
    const url = topoTerrain
      ? 'https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png'
      : 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
    const attr = topoTerrain
      ? 'Map data: &copy; OpenStreetMap contributors, SRTM | Map style: &copy; OpenTopoMap (CC-BY-SA)'
      : '&copy; OpenStreetMap contributors';
    baseTileRef.current = L.tileLayer(url, { maxZoom: 17, attribution: attr }).addTo(mapRef.current);
  }, [topoTerrain]);

  // Render Markers, Heatmap Circles & River Layer
  useEffect(() => {
    const map = mapRef.current;
    const lg = layerGroupRef.current;
    if (!map || !lg) return;
    lg.clearLayers();

    if (riverLayerRef.current) {
      map.removeLayer(riverLayerRef.current);
      riverLayerRef.current = null;
    }
    if (showRiversLayer) {
      riverLayerRef.current = L.geoJSON(VIETNAM_RIVERS_GEOJSON, {
        style: { color: '#009FE3', weight: 3.5, opacity: 0.72, dashArray: '6 4' },
      })
        .bindTooltip((layer: any) => layer.feature?.properties?.name || 'Sông/Hồ')
        .addTo(map);
    }

    if (showHeatmap) {
      markers.forEach((m) => {
        L.circle([m.latitude, m.longitude], {
          radius: 4500,
          stroke: false,
          fillColor: m.marker_type === 'pollution_alert' ? '#DC2626' : '#009FE3',
          fillOpacity: 0.24,
        }).addTo(lg);
      });
    }

    if (clusterMode) {
      // Group points within ~0.12 deg cells
      const buckets: Record<string, any[]> = {};
      markers.forEach((m) => {
        const key = `${Math.round(m.latitude / 0.12)}_${Math.round(m.longitude / 0.12)}`;
        buckets[key] = buckets[key] || [];
        buckets[key].push(m);
      });
      Object.values(buckets).forEach((group) => {
        if (group.length === 1) {
          const m = group[0];
          const meta = MARKER_META[m.marker_type] || MARKER_META.water_survey;
          L.circleMarker([m.latitude, m.longitude], {
            radius: 10,
            color: '#FFFFFF',
            weight: 2.5,
            fillColor: meta.color,
            fillOpacity: 0.95,
          })
            .on('click', () => setSelectedMarker(m))
            .bindTooltip(m.title)
            .addTo(lg);
        } else {
          const avgLat = group.reduce((s, x) => s + x.latitude, 0) / group.length;
          const avgLng = group.reduce((s, x) => s + x.longitude, 0) / group.length;
          const icon = L.divIcon({
            className: '',
            html: `<div style="background:#0756A5;color:#fff;font-weight:800;font-size:12px;width:34px;height:34px;border-radius:999px;display:flex;align-items:center;justify-content:center;border:3px solid #fff;box-shadow:0 4px 12px rgba(0,0,0,0.25)">${group.length}</div>`,
            iconSize: [34, 34],
          });
          L.marker([avgLat, avgLng], { icon })
            .on('click', () => {
              map.setView([avgLat, avgLng], Math.min(15, map.getZoom() + 3));
            })
            .addTo(lg);
        }
      });
    } else {
      markers.forEach((m) => {
        const meta = MARKER_META[m.marker_type] || MARKER_META.water_survey;
        L.circleMarker([m.latitude, m.longitude], {
          radius: 10,
          color: '#FFFFFF',
          weight: 2.5,
          fillColor: meta.color,
          fillOpacity: 0.95,
        })
          .on('click', () => setSelectedMarker(m))
          .bindTooltip(m.title)
          .addTo(lg);
      });
    }
  }, [markers, showHeatmap, clusterMode, showRiversLayer]);

  useEffect(() => {
    setTimeout(() => mapRef.current?.invalidateSize(), 150);
  }, [isFullscreen]);

  const handleLocateGPS = () => {
    if (!('geolocation' in navigator)) {
      setGpsStatus('Trình duyệt không hỗ trợ Geolocation API.');
      return;
    }
    setGpsStatus('Đang xác định vị trí GPS một lần (không theo dõi liên tục)...');
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const rLat = Number(pos.coords.latitude.toFixed(3));
        const rLng = Number(pos.coords.longitude.toFixed(3));
        setFormLat(rLat);
        setFormLng(rLng);
        setGpsStatus(`Đã nhận GPS (làm tròn bảo mật): ${rLat}, ${rLng}`);
        mapRef.current?.setView([rLat, rLng], 14);
        apiFetch(`/api/map/weather?lat=${rLat}&lng=${rLng}`).then(setWeather).catch(() => {});
      },
      (err) => {
        setGpsStatus(`Chưa cấp quyền GPS (${err.message}). Em có thể chạm trực tiếp lên bản đồ để chọn vị trí.`);
      },
      { enableHighAccuracy: false, timeout: 8000 }
    );
  };

  const handleGeocodeSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    try {
      const res = await apiFetch<{ results: any[] }>(`/api/map/geocode?q=${encodeURIComponent(searchQuery)}`);
      if (res.results?.length) {
        const first = res.results[0];
        mapRef.current?.setView([first.lat, first.lon], 14);
      }
    } catch {
      // ignore
    }
  };

  const handleCreateSurveyPoint = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) {
      openAuthModal('login');
      return;
    }
    await apiFetch('/api/map/markers', {
      method: 'POST',
      body: JSON.stringify({
        title: formTitle,
        marker_type: formType,
        water_source_type: formSource,
        province: formProvince,
        latitude: formLat,
        longitude: formLng,
        measured_ph: formPh ? Number(formPh) : null,
        environment_description: formDesc,
        proposed_solution: formSolution,
        before_image_url: formImgUrl || undefined,
      }),
    });
    setFormTitle('');
    setFormDesc('');
    setFormSolution('');
    setAddingMode(false);
    loadMarkers();
  };

  return (
    <div
      className={`${
        isFullscreen ? 'fixed inset-0 z-50 bg-water-bg p-3 overflow-y-auto' : 'max-w-[1440px] mx-auto px-4 py-6'
      } space-y-4`}
    >
      {/* Top Toolbar */}
      <div className="aqua-card p-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg sm:text-xl font-extrabold text-water-deep">
            🗺️ {isVi ? 'BẢN ĐỒ XANH 360 – GIÁM SÁT NGUỒN NƯỚC CỘNG ĐỒNG' : 'GREEN MAP 360 – COMMUNITY WATER GIS'}
          </h1>
          <p className="text-xs text-slate-500">
            {isVi
              ? 'Dữ liệu OpenStreetMap mở · Tọa độ công khai được làm tròn bảo vệ quyền riêng tư học sinh · Không tự động theo dõi vị trí nền'
              : 'OpenStreetMap GIS · Privacy-rounded public coordinates · No background tracking'}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          {weather?.data?.current && (
            <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-sky-50 border border-sky-200 font-bold text-water-deep">
              <CloudRain className="w-4 h-4 text-water-bright" />
              {weather.data.current.temperature_2m}°C · Mưa: {weather.data.current.precipitation ?? 0} mm
            </span>
          )}
          <button
            type="button"
            onClick={handleLocateGPS}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-water-bright text-white font-bold shadow-sm hover:bg-sky-600"
          >
            <Crosshair className="w-3.5 h-3.5" />
            <span>{isVi ? 'Định vị GPS' : 'My GPS'}</span>
          </button>
          <button
            type="button"
            onClick={() => (user ? setAddingMode(!addingMode) : openAuthModal('login'))}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-water-green text-white font-bold shadow-sm hover:bg-emerald-600"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>{isVi ? 'Thêm điểm khảo sát' : 'Add Survey Point'}</span>
          </button>
          <a
            href="/api/map/export/geojson"
            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-slate-100 hover:bg-slate-200 font-bold text-slate-700"
          >
            <Download className="w-3.5 h-3.5" /> GeoJSON
          </a>
          <a
            href="/api/map/export/csv"
            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-slate-100 hover:bg-slate-200 font-bold text-slate-700"
          >
            <Download className="w-3.5 h-3.5" /> CSV
          </a>
          <button
            type="button"
            onClick={() => setIsFullscreen(!isFullscreen)}
            className="p-2 rounded-xl bg-sky-50 border border-sky-200 text-water-deep"
            title="Toàn màn hình"
          >
            {isFullscreen ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
          </button>
        </div>
      </div>

      {gpsStatus && (
        <div className="px-4 py-2 rounded-2xl bg-sky-50 border border-sky-200 text-xs font-semibold text-water-deep">
          📍 {gpsStatus}
        </div>
      )}

      {/* Filters & GIS Layer Controls */}
      <div className="aqua-card p-3.5 flex flex-wrap items-center justify-between gap-3 text-xs">
        <form onSubmit={handleGeocodeSearch} className="flex items-center gap-1.5">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder={isVi ? 'Tìm sông, hồ, trường học...' : 'Search river, lake, school...'}
            className="px-3 py-1.5 rounded-xl border border-slate-200 w-48 sm:w-60"
          />
          <button type="submit" className="p-2 rounded-xl bg-water-deep text-white">
            <Search className="w-3.5 h-3.5" />
          </button>
        </form>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={provinceFilter}
            onChange={(e) => setProvinceFilter(e.target.value)}
            className="px-2.5 py-1.5 rounded-xl border border-slate-200 bg-white font-semibold"
          >
            <option value="all">{isVi ? 'Tất cả Tỉnh/TP' : 'All Provinces'}</option>
            <option value="TP. Hồ Chí Minh">TP. Hồ Chí Minh</option>
            <option value="Hà Nội">Hà Nội</option>
            <option value="Đà Nẵng">Đà Nẵng</option>
          </select>

          <select
            value={sourceFilter}
            onChange={(e) => setSourceFilter(e.target.value)}
            className="px-2.5 py-1.5 rounded-xl border border-slate-200 bg-white font-semibold"
          >
            <option value="all">{isVi ? 'Mọi nguồn nước' : 'All Sources'}</option>
            <option value="river">Nước sông / kênh</option>
            <option value="lake">Nước hồ / ao</option>
            <option value="rain">Nước mưa</option>
            <option value="tap">Nước máy</option>
            <option value="well">Nước giếng</option>
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-2.5 py-1.5 rounded-xl border border-slate-200 bg-white font-semibold"
          >
            <option value="all">{isVi ? 'Tất cả trạng thái' : 'All Statuses'}</option>
            <option value="approved">Đã xác minh</option>
            <option value="pending">Chờ duyệt</option>
          </select>

          <button
            type="button"
            onClick={() => setShowHeatmap(!showHeatmap)}
            className={`px-2.5 py-1.5 rounded-xl font-bold border inline-flex items-center gap-1 ${
              showHeatmap ? 'bg-amber-500 text-white border-amber-500' : 'bg-white border-slate-200'
            }`}
          >
            <Flame className="w-3.5 h-3.5" /> Bản đồ nhiệt
          </button>
          <button
            type="button"
            onClick={() => setClusterMode(!clusterMode)}
            className={`px-2.5 py-1.5 rounded-xl font-bold border ${
              clusterMode ? 'bg-water-deep text-white border-water-deep' : 'bg-white border-slate-200'
            }`}
          >
            Gom cụm ({markers.length})
          </button>
          <button
            type="button"
            onClick={() => setShowRiversLayer(!showRiversLayer)}
            className={`px-2.5 py-1.5 rounded-xl font-bold border ${
              showRiversLayer ? 'bg-sky-100 text-water-deep border-sky-300' : 'bg-white border-slate-200'
            }`}
          >
            Lớp Sông/Hồ
          </button>
          <button
            type="button"
            onClick={() => setTopoTerrain(!topoTerrain)}
            className={`px-2.5 py-1.5 rounded-xl font-bold border inline-flex items-center gap-1 ${
              topoTerrain ? 'bg-emerald-600 text-white border-emerald-600' : 'bg-white border-slate-200'
            }`}
          >
            <Layers className="w-3.5 h-3.5" /> Địa hình
          </button>
        </div>
      </div>

      {/* Main Map + Side Inspector / Form */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-8 aqua-card p-3">
          <div ref={mapDivRef} className="w-full h-[520px] rounded-2xl overflow-hidden border border-sky-100" />
          {/* 7-Category Legend */}
          <div className="flex flex-wrap gap-3 mt-3 px-2 text-[11px] font-semibold text-slate-700">
            {Object.entries(MARKER_META).map(([key, meta]) => (
              <span key={key} className="inline-flex items-center gap-1.5">
                <i className="w-3 h-3 rounded-full inline-block" style={{ backgroundColor: meta.color }} />
                {isVi ? meta.vi : meta.en}
              </span>
            ))}
          </div>
        </div>

        <div className="lg:col-span-4 space-y-4">
          {addingMode ? (
            <form onSubmit={handleCreateSurveyPoint} className="aqua-card p-5 space-y-3 text-xs">
              <h2 className="font-extrabold text-sm text-water-deep">
                ➕ Ghi nhận điểm khảo sát nguồn nước mới
              </h2>
              <p className="text-[11px] text-slate-500">
                Chạm vào bản đồ hoặc bấm Định vị GPS. Tọa độ sẽ được làm tròn 3 chữ số thập phân (~110m) để bảo vệ quyền riêng tư.
              </p>
              <input
                type="text"
                required
                value={formTitle}
                onChange={(e) => setFormTitle(e.target.value)}
                placeholder="Tên điểm khảo sát (VD: Bờ kênh Tham Lương)"
                className="w-full px-3 py-2 rounded-xl border border-slate-200"
              />
              <div className="grid grid-cols-2 gap-2">
                <select
                  value={formType}
                  onChange={(e) => setFormType(e.target.value)}
                  className="px-2.5 py-2 rounded-xl border border-slate-200 bg-white"
                >
                  <option value="water_survey">Khảo sát nguồn nước</option>
                  <option value="verified_action">Hoạt động xanh</option>
                  <option value="needs_survey">Cần khảo sát thêm</option>
                  <option value="pollution_alert">Phản ánh ô nhiễm</option>
                  <option value="stem_project">Dự án STEM</option>
                  <option value="trash_collection">Điểm thu gom rác</option>
                </select>
                <select
                  value={formSource}
                  onChange={(e) => setFormSource(e.target.value)}
                  className="px-2.5 py-2 rounded-xl border border-slate-200 bg-white"
                >
                  <option value="river">Nước sông / kênh</option>
                  <option value="lake">Nước hồ / ao</option>
                  <option value="rain">Nước mưa</option>
                  <option value="tap">Nước máy</option>
                  <option value="well">Nước giếng</option>
                </select>
              </div>
              <div className="grid grid-cols-3 gap-2">
                <input
                  type="number"
                  step="0.001"
                  value={formLat}
                  onChange={(e) => setFormLat(Number(e.target.value))}
                  className="px-2.5 py-2 rounded-xl border border-slate-200"
                  placeholder="Vĩ độ"
                />
                <input
                  type="number"
                  step="0.001"
                  value={formLng}
                  onChange={(e) => setFormLng(Number(e.target.value))}
                  className="px-2.5 py-2 rounded-xl border border-slate-200"
                  placeholder="Kinh độ"
                />
                <input
                  type="number"
                  step="0.1"
                  min="0"
                  max="14"
                  value={formPh}
                  onChange={(e) => setFormPh(e.target.value)}
                  className="px-2.5 py-2 rounded-xl border border-slate-200"
                  placeholder="pH (nếu đo)"
                />
              </div>
              <input
                type="text"
                value={formProvince}
                onChange={(e) => setFormProvince(e.target.value)}
                placeholder="Tỉnh / Thành phố"
                className="w-full px-3 py-2 rounded-xl border border-slate-200"
              />
              <textarea
                rows={2}
                value={formDesc}
                onChange={(e) => setFormDesc(e.target.value)}
                placeholder="Mô tả tình trạng môi trường hiện trường..."
                className="w-full px-3 py-2 rounded-xl border border-slate-200"
              />
              <textarea
                rows={2}
                value={formSolution}
                onChange={(e) => setFormSolution(e.target.value)}
                placeholder="Đề xuất giải pháp xử lý / bảo vệ..."
                className="w-full px-3 py-2 rounded-xl border border-slate-200"
              />
              <div>
                <label className="block font-bold mb-1">Ảnh hiện trường (Tự động xóa EXIF GPS gốc)</label>
                <input
                  type="file"
                  accept="image/*"
                  onChange={async (e) => {
                    const f = e.target.files?.[0];
                    if (f) {
                      const up = await uploadMediaFile(f);
                      setFormImgUrl(up.url);
                    }
                  }}
                  className="text-xs"
                />
              </div>
              <div className="flex gap-2">
                <button
                  type="submit"
                  className="flex-1 py-2.5 rounded-xl bg-water-green text-white font-bold"
                >
                  Gửi báo cáo về Giáo viên
                </button>
                <button
                  type="button"
                  onClick={() => setAddingMode(false)}
                  className="px-3 py-2.5 rounded-xl bg-slate-100 font-bold"
                >
                  Hủy
                </button>
              </div>
            </form>
          ) : selectedMarker ? (
            <div className="aqua-card p-5 space-y-3 text-xs">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span
                    style={{ backgroundColor: MARKER_META[selectedMarker.marker_type]?.color || '#009FE3' }}
                    className="inline-block px-2.5 py-0.5 rounded-full text-white font-bold text-[10px] mb-1"
                  >
                    {isVi
                      ? MARKER_META[selectedMarker.marker_type]?.vi
                      : MARKER_META[selectedMarker.marker_type]?.en}
                  </span>
                  <h2 className="font-extrabold text-sm text-water-ink">{selectedMarker.title}</h2>
                </div>
                <span className="px-2 py-0.5 rounded-lg bg-sky-50 font-bold text-water-deep">
                  {selectedMarker.review_status === 'approved' ? '✓ Đã duyệt' : '⏳ Chờ duyệt'}
                </span>
              </div>

              {selectedMarker.before_image_url && (
                <img
                  src={selectedMarker.before_image_url}
                  alt={selectedMarker.title}
                  className="w-full h-36 object-cover rounded-xl border border-sky-100"
                />
              )}

              <div className="grid grid-cols-2 gap-2 bg-sky-50/70 p-2.5 rounded-xl">
                <div>
                  <span className="text-slate-500">Nguồn nước:</span>{' '}
                  <strong className="uppercase">{selectedMarker.water_source_type}</strong>
                </div>
                <div>
                  <span className="text-slate-500">Ngày khảo sát:</span>{' '}
                  <strong>{selectedMarker.survey_date}</strong>
                </div>
                <div>
                  <span className="text-slate-500">Chỉ số pH sàng lọc:</span>{' '}
                  <strong className="text-water-deep">
                    {selectedMarker.measured_ph != null ? `pH ≈ ${selectedMarker.measured_ph}` : 'Chưa đo'}
                  </strong>
                </div>
                <div>
                  <span className="text-slate-500">Khu vực:</span> <strong>{selectedMarker.province}</strong>
                </div>
              </div>

              {selectedMarker.analysis_summary && (
                <div>
                  <div className="font-bold text-water-deep">Kết quả phân tích mẫu nước:</div>
                  <p className="text-slate-600">{selectedMarker.analysis_summary}</p>
                </div>
              )}
              {selectedMarker.environment_description && (
                <div>
                  <div className="font-bold text-water-deep">Tình trạng môi trường:</div>
                  <p className="text-slate-600">{selectedMarker.environment_description}</p>
                </div>
              )}
              {selectedMarker.proposed_solution && (
                <div>
                  <div className="font-bold text-water-green">Đề xuất xử lý / Cải thiện:</div>
                  <p className="text-slate-600">{selectedMarker.proposed_solution}</p>
                </div>
              )}

              <div className="p-2.5 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 flex items-start gap-2 text-[11px]">
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{selectedMarker.scientific_disclaimer}</span>
              </div>
            </div>
          ) : (
            <div className="aqua-card p-5 space-y-3 text-xs">
              <h2 className="font-extrabold text-sm text-water-deep">📊 Thống kê khảo sát theo khu vực</h2>
              <p className="text-slate-500">
                Nhấn vào một điểm màu trên bản đồ để xem chi tiết ảnh trước/sau, chỉ số pH và đề xuất cải thiện môi trường.
              </p>
              {regionalStats && (
                <div className="space-y-2">
                  {Object.entries(regionalStats.by_province || {}).map(([prov, cnt]: any) => (
                    <div key={prov} className="flex items-center justify-between p-2.5 rounded-xl bg-sky-50/70">
                      <span className="font-bold">{prov}</span>
                      <span className="px-2 py-0.5 rounded-full bg-water-deep text-white font-bold">
                        {cnt} điểm
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
