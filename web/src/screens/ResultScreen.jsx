import AiBanner from '../components/AiBanner'

// Booking result: navigation, reschedule / cancel, arrival notes,
// station virtual-number call button.
export default function ResultScreen({ booking, onReschedule, onCancel, onHandoff, onOpenMe }) {
  const navUrl = `https://uri.amap.com/navigation?to=${booking.station_name}&callnative=0`
  return (
    <div className="screen">
      <AiBanner onHandoff={onHandoff} />
      <div className="card" data-testid="result-card">
        <h1>预约成功</h1>
        <p>
          站点：{booking.station_name}
          <br />
          时间：{booking.slot_start.slice(0, 10)} {booking.slot_start.slice(11, 16)}
          <br />
          状态：{booking.status === 'booked' ? '已预约' : booking.status}
        </p>
        <a className="btn-primary btn-link" href={navUrl} target="_blank" rel="noreferrer">
          导航到站
        </a>
        <a className="btn-secondary btn-link" href="tel:400-000-0001">
          拨打站长虚拟号 400-000-0001
        </a>
      </div>

      <div className="card">
        <h2>到站须知</h2>
        <ul>
          <li>请带身份证原件、健康证（如有），提前 10 分钟到站。</li>
          <li>穿舒适的鞋子；到站后站长带您熟悉站点与配送流程，全程约 30 分钟。</li>
          <li>如需改约或取消，请至少提前 2 小时操作。</li>
        </ul>
        <button type="button" className="btn-secondary" onClick={onReschedule}>
          改约
        </button>
        <button
          type="button"
          className="btn-secondary danger"
          onClick={onCancel}
          data-testid="cancel-booking"
        >
          取消预约
        </button>
      </div>

      <div className="card">
        <h2>我的信息</h2>
        <p className="muted">查看、更正、下载副本或撤回授权。</p>
        <button type="button" className="btn-secondary" onClick={onOpenMe} data-testid="open-me">
          个人信息自助
        </button>
      </div>
    </div>
  )
}
