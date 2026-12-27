import { useState } from 'react'
import AiBanner from '../components/AiBanner'

// Consent screen — one screen that states, in plain language, what is
// collected, what is NOT collected, the purpose, retention and rights.
// The user must tick the box before starting; declining shows the phone
// consultation exit instead of starting the flow.
export default function ConsentScreen({ consent, onAgree, onDecline, onHandoff, busy }) {
  const [checked, setChecked] = useState(false)
  const [declined, setDeclined] = useState(false)

  if (declined) {
    return (
      <div className="screen">
        <AiBanner onHandoff={onHandoff} />
        <div className="card">
          <h1>没关系</h1>
          <p>您可以直接电话咨询招聘专员，不用在线报名。</p>
          <p>
            咨询电话：<a href={`tel:${consent.phone_hotline}`}>{consent.phone_hotline}</a>
          </p>
          <button type="button" className="btn-secondary" onClick={() => setDeclined(false)}>
            返回
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="screen">
      <AiBanner onHandoff={onHandoff} />
      <div className="card" data-testid="consent-card">
        <h1>开始之前，请先了解</h1>
        <p className="muted small">告知同意书 v{consent.version}</p>

        <h2>我们收集什么（共 7 项）</h2>
        <ul>
          {consent.collects.map((c) => (
            <li key={c}>{c}</li>
          ))}
        </ul>

        <h2>我们不收集什么</h2>
        <ul>
          {consent.does_not_collect.map((c) => (
            <li key={c}>{c}</li>
          ))}
        </ul>

        <h2>用来做什么</h2>
        <p>{consent.purpose}</p>

        <h2>保存多久</h2>
        <p>自您同意之日起保存 {consent.retention_days} 天，到期删除；撤回授权后立即删除。</p>

        <h2>您的权利</h2>
        <ul>
          {consent.rights.map((r) => (
            <li key={r}>{r}</li>
          ))}
        </ul>

        <label className="consent-check">
          <input
            type="checkbox"
            checked={checked}
            onChange={(e) => setChecked(e.target.checked)}
            data-testid="consent-checkbox"
          />
          <span>我已阅读并同意以上内容（版本 v{consent.version}）</span>
        </label>

        <button
          type="button"
          className="btn-primary"
          disabled={!checked || busy}
          onClick={() => onAgree(consent.version)}
          data-testid="consent-agree"
        >
          {busy ? '提交中…' : '同意并开始报名'}
        </button>
        <button
          type="button"
          className="btn-secondary"
          onClick={() => {
            setDeclined(true)
            onDecline()
          }}
          data-testid="consent-decline"
        >
          不同意，电话咨询
        </button>
      </div>
    </div>
  )
}
