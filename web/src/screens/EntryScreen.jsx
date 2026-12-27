import AiBanner from '../components/AiBanner'

// Entry screen: channel landing (source_channel from the URL).
// One tap moves to the consent screen; nothing is collected here.
export default function EntryScreen({ sourceChannel, onStart, onHandoff }) {
  return (
    <div className="screen">
      <AiBanner onHandoff={onHandoff} />
      <div className="card hero">
        <h1>骑手报名</h1>
        <p>和 AI 招聘助手聊几分钟，完成报名、问清政策、预约到站面试。</p>
        <p className="muted">渠道：{sourceChannel || 'unknown'}</p>
        <button type="button" className="btn-primary" onClick={onStart} data-testid="entry-start">
          开始报名
        </button>
        <p className="muted small">报名全程约 3 分钟 · 录用与淘汰始终由人确认</p>
      </div>
      <div className="card">
        <h2>三步完成</h2>
        <ol className="steps">
          <li>勾选同意，开始对话报名（7 项信息）</li>
          <li>问政策、选附近站点</li>
          <li>选时段预约，到站面试</li>
        </ol>
      </div>
    </div>
  )
}
