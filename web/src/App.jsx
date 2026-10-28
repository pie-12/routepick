import { useState } from 'react'

const CITIES = [
  { value: 'da_nang', label: 'Đà Nẵng' },
  { value: 'ha_noi', label: 'Hà Nội' },
]

const SAMPLE = {
  da_nang: { source: '123456789', target: '987654321' },
  ha_noi: { source: '223456789', target: '887654321' },
}

export default function App() {
  const [city, setCity] = useState('da_nang')
  const [source, setSource] = useState('')
  const [target, setTarget] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  async function runQuery(e) {
    e.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const res = await fetch('/api/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ city, source, target }),
      })
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      setResult(await res.json())
    } catch (err) {
      setError(err.message || 'Không gọi được API')
    } finally {
      setLoading(false)
    }
  }

  function fillSample() {
    const s = SAMPLE[city]
    setSource(s.source)
    setTarget(s.target)
  }

  return (
    <div className="page">
      <header className="header">
        <div>
          <div className="brand">RoutePick</div>
          <p className="subtitle">Chọn thuật toán tìm đường theo từng truy vấn</p>
        </div>
        <span className="badge">MVP scaffold</span>
      </header>

      <main className="grid">
        <section className="card">
          <h2>Truy vấn</h2>
          <form onSubmit={runQuery} className="form">
            <label>
              Thành phố
              <select value={city} onChange={(e) => setCity(e.target.value)}>
                {CITIES.map((c) => (
                  <option key={c.value} value={c.value}>{c.label}</option>
                ))}
              </select>
            </label>

            <label>
              Source node id
              <input value={source} onChange={(e) => setSource(e.target.value)} placeholder="vd: 123456789" required />
            </label>

            <label>
              Target node id
              <input value={target} onChange={(e) => setTarget(e.target.value)} placeholder="vd: 987654321" required />
            </label>

            <div className="actions">
              <button type="submit" disabled={loading}>
                {loading ? 'Đang chạy…' : 'Chạy 3 thuật toán'}
              </button>
              <button type="button" className="ghost" onClick={fillSample}>Điền mẫu</button>
            </div>
          </form>

          {error && <p className="error">{error}</p>}

          {result && (
            <div className="result">
              <div className="result-head">
                <span className={`status ${result.status}`}>{result.status}</span>
                <span className="muted">{result.message}</span>
              </div>
              <div className="algo-list">
                {result.results?.length ? result.results.map((r) => (
                  <div className="algo" key={r.name}>
                    <span>{r.name}</span>
                    <strong>{r.runtime_ms != null ? `${r.runtime_ms} ms` : '—'}</strong>
                  </div>
                )) : <p className="muted">Chưa có kết quả — API đang là scaffold.</p>}
              </div>
              {result.model && (
                <p className="muted">
                  Model: {result.model.algorithm || '—'} · confidence: {result.model.confidence ?? '—'}
                  {result.model.fallback ? ' · fallback Dijkstra' : ''}
                </p>
              )}
            </div>
          )}
        </section>

        <section className="card map-card">
          <h2>Bản đồ</h2>
          <div className="map-placeholder">
            <span>MapLibre sẽ gắn ở đây</span>
            <small>Chọn source/target trên bản đồ (TODO)</small>
          </div>
        </section>
      </main>

      <footer className="footer">
        <span>OSM © OpenStreetMap contributors (ODbL)</span>
        <span>RoutePick · 2026</span>
      </footer>
    </div>
  )
}
