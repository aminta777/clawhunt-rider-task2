import { useState } from 'react'
import AiBanner from '../components/AiBanner'

// Self-service for personal information (task 5 rights, mock):
// view / correct / download a copy / withdraw consent + delete.
// Withdrawal also wipes the local cache and session (handled by App).
export default function MeScreen({ me, onCorrect, onExport, onWithdraw, onHandoff, onBack, busy }) {
  const [area, setArea] = useState(me?.area_text || '')
  const [start, setStart] = useState(me?.start_text || '')
  const [saved, setSaved] = useState('')
  const [confirmWithdraw, setConfirmWithdraw] = useState(false)

  if (!me) {
    return (
      <div className="screen">
        <AiBanner onHandoff={onHandoff} />
        <div className="card">
          <p>暂无可查看的信息（请先完成报名）。</p>
          <button type="button" className="btn-secondary" onClick={onBack}>
            返回
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="screen">
      <AiBanner onHandoff={onHandoff} />
      <div className="card" data-testid="me-card">
        <h1>我的信息</h1>
        <dl className="me-list">
          <div><dt>姓名</dt><dd>{me.name_masked || '—'}</dd></div>
          <div><dt>手机号</dt><dd>{me.phone_masked || '—'}</dd></div>
          <div><dt>出生年月</dt><dd>{me.birth_ym || '—'}</dd></div>
          <div><dt>所在区域</dt><dd>{me.area_text || '—'}</dd></div>
          <div><dt>工作类型</dt><dd>{me.job_type || '—'}</dd></div>
          <div><dt>有无电动车</dt><dd>{me.has_ebike === null || me.has_ebike === undefined ? '—' : me.has_ebike ? '有' : '没有'}</dd></div>
          <div><dt>可到岗时间</dt><dd>{me.start_text || '—'}</dd></div>
          <div><dt>状态</dt><dd>{me.status}</dd></div>
          <div><dt>同意版本</dt><dd>{me.consent_version || '—'}（{me.consent_at ? me.consent_at.slice(0, 19) : '—'}）</dd></div>
          <div><dt>保存至</dt><dd>{me.retention_until ? me.retention_until.slice(0, 10) : '—'}</dd></div>
        </dl>
      </div>

      <div className="card">
        <h2>更正信息</h2>
        <label className="field">
          所在区域
          <input type="text" value={area} onChange={(e) => setArea(e.target.value)} data-testid="me-area" />
        </label>
        <label className="field">
          可到岗时间
          <input type="text" value={start} onChange={(e) => setStart(e.target.value)} data-testid="me-start" />
        </label>
        <button
          type="button"
          className="btn-primary"
          disabled={busy}
          onClick={async () => {
            await onCorrect({ area_text: area, start_text: start })
            setSaved('已保存更正。')
          }}
          data-testid="me-save"
        >
          保存更正
        </button>
        {saved && <p className="muted">{saved}</p>}
      </div>

      <div className="card">
        <h2>下载副本</h2>
        <p className="muted">下载一份您提交给本服务的信息副本（JSON，姓名与手机号为掩码形式）。</p>
        <button type="button" className="btn-secondary" onClick={onExport} data-testid="me-export">
          下载信息副本
        </button>
      </div>

      <div className="card danger-card">
        <h2>撤回授权并删除</h2>
        <p>撤回后，您的报名信息、预约与会话记录将被删除，本机缓存与会话也会清空，且不可恢复。</p>
        {!confirmWithdraw ? (
          <button
            type="button"
            className="btn-secondary danger"
            onClick={() => setConfirmWithdraw(true)}
            data-testid="me-withdraw"
          >
            撤回授权并删除
          </button>
        ) : (
          <>
            <p><strong>确定要撤回并删除全部信息吗？</strong></p>
            <button
              type="button"
              className="btn-primary danger-btn"
              disabled={busy}
              onClick={onWithdraw}
              data-testid="me-withdraw-confirm"
            >
              确定删除
            </button>
            <button type="button" className="btn-secondary" onClick={() => setConfirmWithdraw(false)}>
              取消
            </button>
          </>
        )}
      </div>

      <button type="button" className="btn-secondary" onClick={onBack}>
        返回
      </button>
    </div>
  )
}
