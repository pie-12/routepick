import { useCallback, useEffect, useRef, useState } from 'react'
import maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'

const API = '/api'
const ALGO_LABEL = { dijkstra: 'Dijkstra', astar: 'A*', bidir: 'Bidirectional' }
const ALGO_COLOR = { dijkstra: '#1e3a5f', astar: '#a16207', bidir: '#4f6b57' }

function emptyStyle() {
  return {
    version: 8,
    sources: {},
    layers: [{ id: 'bg', type: 'background', paint: { 'background-color': '#efeade' } }],
  }
}

export default function App() {
  const mapEl = useRef(null)
  const mapRef = useRef(null)
  const markers = useRef({ source: null, target: null })
  const fitDone = useRef(false)
  const loadedCity = useRef(null)

  const [city, setCity] = useState(
    () => new URLSearchParams(window.location.search).get('city') || 'da_nang',
  )
  const cityRef = useRef(city)
  const [cities, setCities] = useState([])
  const [pick, setPick] = useState('source')
  const [points, setPoints] = useState({ source: null, target: null })
  const [result, setResult] = useState(null)
  const [summary, setSummary] = useState({ hold2: [], v1: [] })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [mapReady, setMapReady] = useState(false)

  // --- load a city's road network into the map -------------------------
  const loadCity = useCallback(async (slug) => {
    const map = mapRef.current
    if (!map) return
    if (loadedCity.current === slug) return
    loadedCity.current = slug
    window.__MAP_IDLE__ = false

    setResult(null)
    setPoints({ source: null, target: null })
    fitDone.current = false
    Object.values(markers.current).forEach((m) => m && m.remove())
    markers.current = { source: null, target: null }

    let geojson
    try {
      const res = await fetch(`/${slug}.geojson`)
      if (mapRef.current !== map) return
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      geojson = await res.json()
    } catch (err) {
      setError(`Chưa tải được bản đồ cho ${slug}: ${err.message}`)
      loadedCity.current = null
      return
    }
    if (mapRef.current !== map) return

    if (map.getSource('roads')) {
      map.getSource('roads').setData(geojson)
    } else {
      map.addSource('roads', { type: 'geojson', data: geojson })
      map.addLayer({
        id: 'roads-casing',
        type: 'line',
        source: 'roads',
        paint: { 'line-color': '#dcd5c4', 'line-width': 2.2 },
      })
      map.addLayer({
        id: 'roads',
        type: 'line',
        source: 'roads',
        paint: { 'line-color': '#b3aa96', 'line-width': 1 },
      })
      map.addSource('route', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } })
      map.addLayer({
        id: 'route-casing',
        type: 'line',
        source: 'route',
        paint: { 'line-color': '#ffffff', 'line-width': 7 },
      })
      map.addLayer({
        id: 'route-line',
        type: 'line',
        source: 'route',
        layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: { 'line-color': '#1e3a5f', 'line-width': 3.8 },
      })
    }

    const bounds = new maplibregl.LngLatBounds()
    for (const f of geojson.features) {
      for (const c of f.geometry.coordinates) bounds.extend(c)
    }
    if (!bounds.isEmpty()) {
      map.fitBounds(bounds, { padding: 40, maxZoom: 13.5, duration: 0 })
      fitDone.current = true
    }
  }, [])

  // --- create the map exactly once --------------------------------------
  useEffect(() => {
    if (mapRef.current) return
    let map
    try {
      map = new maplibregl.Map({
        container: mapEl.current,
        style: emptyStyle(),
        center: [108.22, 16.06],
        zoom: 11.5,
        attributionControl: false,
      })
    } catch (err) {
      setError(`Không khởi tạo được bản đồ (${err.message}). Panel bên trái vẫn dùng được.`)
      return
    }
    mapRef.current = map
    map.addControl(new maplibregl.ScaleControl({ maxWidth: 90, unit: 'metric' }), 'bottom-right')
    map.on('load', () => {
      setMapReady(true)
      loadCity(cityRef.current)
    })
    map.on('idle', () => {
      window.__MAP_IDLE__ = Boolean(
        map.getSource('roads') &&
        map.isSourceLoaded('roads') &&
        map.queryRenderedFeatures().length > 0,
      )
    })
    return () => {
      mapRef.current = null
      setMapReady(false)
      map.remove()
    }
  }, [loadCity])

  useEffect(() => {
    cityRef.current = city
  }, [city])

  useEffect(() => {
    if (mapReady) loadCity(city)
  }, [city, mapReady, loadCity])

  // --- reference data ----------------------------------------------------
  useEffect(() => {
    fetch(`${API}/cities`)
      .then((r) => r.json())
      .then((d) => setCities(Array.isArray(d) ? d : []))
      .catch(() => setCities([]))
    fetch(`${API}/benchmark/summary`)
      .then((r) => r.json())
      .then((d) => {
        const hold2 = d?.v2?.data?.section2_within_graph?.hold2
        const v1 = d?.v1 ?? d?.cities
        setSummary({
          hold2: Array.isArray(hold2) ? hold2 : [],
          v1: Array.isArray(v1) ? v1 : [],
        })
      })
      .catch(() => setSummary({ hold2: [], v1: [] }))
  }, [])

  // --- click to place A / B ----------------------------------------------
  useEffect(() => {
    const map = mapRef.current
    if (!map || !mapReady) return
    const onClick = async (e) => {
      if (!pick) return
      try {
        const r = await fetch(`${API}/nearest/${city}?lat=${e.lngLat.lat}&lon=${e.lngLat.lng}`)
        if (!r.ok) throw new Error(`HTTP ${r.status}`)
        const node = await r.json()
        const role = pick
        setPoints((prev) => ({
          ...prev,
          [role]: { node: node.source, lat: node.source_lat, lon: node.source_lon },
        }))

        const el = document.createElement('div')
        el.className = 'pin'
        el.style.background = role === 'source' ? '#1e3a5f' : '#a16207'
        el.textContent = role === 'source' ? 'A' : 'B'
        if (markers.current[role]) markers.current[role].remove()
        markers.current[role] = new maplibregl.Marker({ element: el })
          .setLngLat([node.source_lon, node.source_lat])
          .addTo(map)

        setPick(role === 'source' ? 'target' : 'source')
      } catch (err) {
        setError(err.message)
      }
    }
    map.on('click', onClick)
    return () => map.off('click', onClick)
  }, [pick, city, mapReady])

  const setRoute = useCallback((feature) => {
    const map = mapRef.current
    if (!map || !map.getSource('route')) return
    map.getSource('route').setData({ type: 'FeatureCollection', features: feature ? [feature] : [] })
    map.triggerRepaint()
  }, [])

  async function runQuery(pts = points) {
    if (!pts.source || !pts.target) {
      setError('Chọn đủ điểm A và B trên bản đồ')
      return
    }
    setLoading(true)
    setError('')
    try {
      const res = await fetch(`${API}/query`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ city, source: pts.source.node, target: pts.target.node }),
      })
      if (!res.ok) {
        const body = await res.json().catch(() => ({}))
        throw new Error(body.detail || `HTTP ${res.status}`)
      }
      const data = await res.json()
      setResult(data)
      setRoute({
        type: 'Feature',
        properties: {},
        geometry: { type: 'LineString', coordinates: data.path.map((p) => [p.lon, p.lat]) },
      })
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function applyQuery(q, autoRun) {
    const map = mapRef.current
    const s = { node: q.source, lat: q.source_lat, lon: q.source_lon }
    const t = { node: q.target, lat: q.target_lat, lon: q.target_lon }
    setPoints({ source: s, target: t })
    Object.values(markers.current).forEach((m) => m && m.remove())
    const mk = (role, color, label, p) => {
      const el = document.createElement('div')
      el.className = 'pin'
      el.style.background = color
      el.textContent = label
      markers.current[role] = new maplibregl.Marker({ element: el }).setLngLat([p.lon, p.lat]).addTo(map)
    }
    mk('source', '#1e3a5f', 'A', s)
    mk('target', '#a16207', 'B', t)
    fitDone.current = true
    map.fitBounds(
      [
        [Math.min(s.lon, t.lon), Math.min(s.lat, t.lat)],
        [Math.max(s.lon, t.lon), Math.max(s.lat, t.lat)],
      ],
      { padding: 90, maxZoom: 14.5, duration: 0 },
    )
    setResult(null)
    setRoute(null)
    if (autoRun) await runQuery({ source: s, target: t })
  }

  async function useSample(autoRun = false) {
    setError('')
    const r = await fetch(`${API}/queries/sample/${city}?n=1&seed=${Math.floor(Math.random() * 9999)}`)
    if (!r.ok) return
    const [q] = await r.json()
    await applyQuery(q, autoRun)
  }

  async function runById(id) {
    setError('')
    const r = await fetch(`${API}/queries/${city}/${id}`)
    if (!r.ok) return
    const q = await r.json()
    await applyQuery(q, true)
  }

  // ?demo=1 runs a random (or ?q=<id>) benchmark query on load
  useEffect(() => {
    if (!mapReady) return
    const params = new URLSearchParams(window.location.search)
    if (params.get('demo') !== '1') return
    const timer = setTimeout(() => {
      const qid = params.get('q')
      if (qid) runById(qid)
      else useSample(true)
    }, 500)
    return () => clearTimeout(timer)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mapReady, city])

  const maxMs = result ? Math.max(...result.results.map((r) => r.runtime_ms)) : 1
  // The frozen headline includes the companion metrics for the lower of the two net speedups.
  const v2 = summary.hold2.find((r) => r.graph === city && Number.isFinite(r.headline?.net_speedup))
  const row = v2 ? v2.headline : summary.v1.find((r) => r.city === city)
  const source = v2 ? `v2 · hold2 · ${v2.headline_baseline_which}` : row ? 'v1 · hold1' : null
  const info = cities.find((c) => c.city === city)
  const gateType = result?.model?.gate_type || info?.gate_type
  const gateLabel = gateType === 'G2' ? 'G2 · hồi quy T̂ > θ' : gateType === 'G1' ? 'G1 · 10 km' : gateType || '—'
  const applied = result?.model?.applied_algorithm
  const predicted = result?.model?.algorithm
  const km = result?.euclidean_m ? (result.euclidean_m / 1000).toFixed(2) : null

  return (
    <div className="app">
      <header className="masthead">
        <div className="brandmark">RP</div>
        <div className="brand-text">
          <div className="name">RoutePick</div>
          <div className="sub">
            Chọn thuật toán tìm đường theo từng truy vấn · Đồ án Chuyên ngành 2 · VKU 2026
          </div>
        </div>
        <div className="masthead-actions">
          <select className="select" value={city} onChange={(e) => setCity(e.target.value)}>
            {cities.length === 0 && <option value="da_nang">Đà Nẵng</option>}
            {cities.map((c) => (
              <option key={c.city} value={c.city}>
                {c.label}
              </option>
            ))}
          </select>
          <button className="btn btn-ghost" onClick={() => useSample(false)}>Truy vấn mẫu</button>
        </div>
      </header>

      <div className="metastrip">
        <div className="meta-item">
          Đồ thị <b>{info ? info.nodes.toLocaleString('vi-VN') : '—'}</b> đỉnh ·{' '}
          <b>{info ? info.edges.toLocaleString('vi-VN') : '—'}</b> cạnh
        </div>
        <div className="meta-item">Mô hình <b>MLP 64–32 · {info?.variant ?? '—'}</b></div>
        <div className="meta-item">Baseline (B_dev) <b>{info?.best_fixed ? ALGO_LABEL[info.best_fixed] || info.best_fixed : '—'}</b></div>
        <div className="meta-item">Cổng <b>{gateLabel}</b></div>
        <div className="meta-item" title={v2 ? 'Tốc độ tăng ròng thấp hơn giữa B_dev và B_hold trên hold2' : undefined}>
          Net speedup{source && ` (${source})`} <b>{row?.net_speedup != null ? `${row.net_speedup.toFixed(3)}×` : '—'}</b>
        </div>
        <div className="meta-item">
          Tổng thời gian <b>{row?.time_reduction_pct != null ? `${row.time_reduction_pct.toFixed(1)}%` : '—'}</b>
        </div>
        <div className="meta-item">
          p95 <b>{row?.p95_delta_pct != null ? `${row.p95_delta_pct.toFixed(1)}%` : '—'}</b>
        </div>
        <div className="meta-item">
          Oracle <b>{row?.oracle ? `${row.oracle.toFixed(3)}×` : '—'}</b>
        </div>
      </div>

      <main className="layout">
        <aside className="panel">
          <section className="section">
            <div className="section-head">
              <span className="section-num">01</span>
              <h2 className="section-title">Truy vấn</h2>
              <span className="section-note">{pick === 'source' ? 'đang đặt điểm A' : 'đang đặt điểm B'}</span>
            </div>

            <div className="point-row">
              <button className={pick === 'source' ? 'point active' : 'point'} onClick={() => setPick('source')}>
                <span className="point-top"><span className="badge a">A</span> Điểm đi</span>
                <small>{points.source ? `node ${points.source.node}` : 'chọn trên bản đồ'}</small>
              </button>
              <button className={pick === 'target' ? 'point active' : 'point'} onClick={() => setPick('target')}>
                <span className="point-top"><span className="badge b">B</span> Điểm đến</span>
                <small>{points.target ? `node ${points.target.node}` : 'chọn trên bản đồ'}</small>
              </button>
            </div>

            <button className="btn btn-run" onClick={() => runQuery()} disabled={loading}>
              {loading ? 'Đang chạy ba thuật toán…' : 'Chạy và so sánh'}
            </button>
            {error && <p className="error">{error}</p>}
          </section>

          {result && (
            <section className="section">
              <div className="section-head">
                <span className="section-num">02</span>
                <h2 className="section-title">Kết quả đo</h2>
                <span className="section-note">
                  {km ? `${km} km` : ''} · {result.path.length} điểm
                </span>
              </div>

              <div className="result-head">
                <span>thuật toán</span>
                <span>thời gian (trung vị)</span>
              </div>

              {result.results.map((r) => (
                <div className={`row ${r.is_model_choice ? 'chosen' : ''}`} key={r.name}>
                  <div className="row-top">
                    <span className="row-name">{ALGO_LABEL[r.name] || r.name}</span>
                    <span className="row-time">{r.runtime_ms?.toFixed(3)} ms</span>
                  </div>
                  <div className="rule-track">
                    <div
                      className={`rule-fill ${r.name}`}
                      style={{ width: `${Math.max(4, (r.runtime_ms / maxMs) * 100)}%` }}
                    />
                  </div>
                  <div className="row-meta">
                    <span>{(r.path_length_m / 1000).toFixed(2)} km</span>
                    {r.is_live_best && <span className="tag fast">nhanh nhất</span>}
                    {r.is_model_choice && <span className="tag pick">được chọn</span>}
                  </div>
                </div>
              ))}
            </section>
          )}

          {result && (
            <section className="section">
              <div className="section-head">
                <span className="section-num">03</span>
                <h2 className="section-title">Quyết định</h2>
                <span className="section-note">
                  {result.model.gated ? `dưới cổng ${result.model.gate_type}` : `qua cổng ${result.model.gate_type}`}
                </span>
              </div>

              <div className="decision-head">
                <span className="decision-algo">{ALGO_LABEL[applied] || applied}</span>
                <span className="confidence">
                  {result.model.gated ? `${result.model.decision_us.toFixed(1)} µs` : `${(result.model.confidence * 100).toFixed(1)}%`}
                </span>
              </div>
              <p className="decision-verdict">
                {result.model.gated
                  ? `Cổng ${result.model.gate_type} dự đoán T̂ = ${result.model.t_base_hat_ms?.toFixed(2)} ms ≤ θ = ${result.model.theta_ms?.toFixed(2)} ms: dùng baseline ${ALGO_LABEL[result.model.baseline] || result.model.baseline}, không gọi model.`
                  : `Cổng mở (T̂ = ${result.model.t_base_hat_ms?.toFixed(2)} ms > θ = ${result.model.theta_ms?.toFixed(2)} ms). MLP dự đoán ${ALGO_LABEL[predicted] || predicted} · chi phí quyết định ~${result.model.decision_us.toFixed(0)} µs.`}
              </p>

              {!result.model.gated && Object.entries(result.model.probabilities).map(([k, v]) => (
                <div className="prob" key={k}>
                  <span className="prob-label">{ALGO_LABEL[k] || k}</span>
                  <div className="prob-track">
                    <div className="prob-fill" style={{ width: `${Math.max(2, v * 100)}%`, background: ALGO_COLOR[k] }} />
                  </div>
                  <span className="prob-val">{(v * 100).toFixed(0)}%</span>
                </div>
              ))}

              <p className="note">{result.note}</p>
            </section>
          )}

          <div className="panel-foot">
            Đo trên i7-9850H · 11 lần/truy vấn, lấy trung vị · OSM 18/11/2026
          </div>
        </aside>

        <div className="map-wrap">
          <div ref={mapEl} className="map" />
          <div className="map-overlay">
            <div className="legend-title">Chú giải</div>
            <div className="legend-item">
              <span className="legend-swatch" style={{ background: ALGO_COLOR.dijkstra }} /> Dijkstra
            </div>
            <div className="legend-item">
              <span className="legend-swatch" style={{ background: ALGO_COLOR.astar }} /> A*
            </div>
            <div className="legend-item">
              <span className="legend-swatch" style={{ background: ALGO_COLOR.bidir }} /> Bidirectional
            </div>
            <div className="legend-item" style={{ marginTop: 10 }}>
              <span className="legend-swatch" style={{ background: '#1e3a5f', height: 4 }} /> Tuyến đang hiển thị
            </div>
          </div>
          <div className="map-caption">
            © OpenStreetMap contributors · ODbL
            {info?.simplified_map && ' · bản đồ giản lược (bỏ cạnh ngắn để giảm dung lượng; đường tìm được vẫn tính trên đồ thị đầy đủ)'}
          </div>
        </div>
      </main>

      <footer className="footer">
        <span>RoutePick · benchmark tái lập trên mạng đường OSM Việt Nam</span>
        <span>Nguyễn Tùng Lâm – 23IT138 · Đàm Thanh Phượng – 23IT219</span>
      </footer>
    </div>
  )
}
