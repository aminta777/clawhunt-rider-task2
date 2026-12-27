import { useState } from 'react'
import AiBanner from '../components/AiBanner'

// Station recommendation cards: distance, open quota, bookable slots.
// Pick a station -> pick a slot -> confirm booking.
export default function StationsScreen({ stations, onBook, onHandoff, busy, error }) {
  const [selected, setSelected] = useState(null)
  const [slot, setSlot] = useState('')

  const station = stations.find((s) => s.id === selected) || null

  return (
    <div className="screen">
      <AiBanner onHandoff={onHandoff} />
      <div className="card">
        <h1>附近站点</h1>
        <p className="muted">按距离排序 · 在招人数与可约时段为模拟数据</p>
      </div>

      {error && <div className="notice">{error}</div>}

      {stations.map((s) => (
        <div
          key={s.id}
          className={`card station-card ${selected === s.id ? 'selected' : ''}`}
          data-testid={`station-${s.id}`}
        >
          <h2>{s.name}</h2>
          <p>
            距离约 {s.distance_km} 公里 · 在招 {s.open_quota} 人
          </p>
          <p className="muted small">
            可约时段：{s.slots.slice(0, 3).map((x) => x.start.slice(11, 16)).join('、')}
            {s.slots.length > 3 ? '…' : ''}
          </p>
          <button
            type="button"
            className="btn-secondary"
            onClick={() => {
              setSelected(s.id)
              setSlot('')
            }}
          >
            {selected === s.id ? '已选择' : '选这个站点'}
          </button>
        </div>
      ))}

      {station && (
        <div className="card" data-testid="slot-picker">
          <h2>选择到站时间（{station.name}）</h2>
          <div className="slot-grid">
            {station.slots.map((s) => (
              <button
                key={s.start}
                type="button"
                className={`slot-btn ${slot === s.start ? 'selected' : ''}`}
                disabled={s.remaining <= 0}
                onClick={() => setSlot(s.start)}
              >
                {s.start.slice(0, 10)} {s.start.slice(11, 16)}
                <span className="muted small"> 余 {s.remaining}</span>
              </button>
            ))}
          </div>
          <button
            type="button"
            className="btn-primary"
            disabled={!slot || busy}
            onClick={() => onBook(station.id, slot)}
            data-testid="confirm-booking"
          >
            {busy ? '预约中…' : '确认预约'}
          </button>
        </div>
      )}
    </div>
  )
}
