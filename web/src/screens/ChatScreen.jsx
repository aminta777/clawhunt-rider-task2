import { useState } from 'react'
import AiBanner from '../components/AiBanner'

// Chat screen: bubbles, quick replies, progress x/7 + collected fields,
// voice button (graceful text fallback), handoff, policy card, offline
// banner with reconnect state. All text input keeps working offline:
// the message is kept locally and sent when the connection returns.
export default function ChatScreen({
  messages,
  progress,
  quickReplies,
  onSend,
  onVoice,
  onHandoff,
  onAskPolicy,
  policy,
  onClosePolicy,
  onShowStations,
  offline,
  notice,
  busy,
}) {
  const [text, setText] = useState('')

  const send = (t) => {
    const v = (t ?? text).trim()
    if (!v || busy) return
    setText('')
    onSend(v)
  }

  return (
    <div className="screen chat-screen">
      <AiBanner onHandoff={onHandoff} />
      {offline && (
        <div className="offline-banner" data-testid="offline-banner">
          网络已断开，会话已保存在本机；恢复后自动继续，不会丢失进度。
        </div>
      )}
      {notice && <div className="notice" data-testid="notice">{notice}</div>}

      <div className="progress" data-testid="progress">
        <div className="progress-label">
          报名进度 {progress.done}/{progress.total}
        </div>
        <div className="progress-bar">
          <div
            className="progress-fill"
            style={{ width: `${(progress.done / progress.total) * 100}%` }}
          />
        </div>
        <div className="fields">
          {progress.fields.map((f) => (
            <span key={f} className="field-chip">
              ✓ {f}
            </span>
          ))}
        </div>
      </div>

      <div className="messages" data-testid="messages">
        {messages.map((m, i) => (
          <div key={i} className={`bubble ${m.role === 'user' ? 'user' : 'ai'}`}>
            {m.text}
          </div>
        ))}
      </div>

      {policy && (
        <div className="card policy-card" data-testid="policy-card">
          <div className="policy-source">出处：{policy.sources.join('；')}</div>
          <p>{policy.answer}</p>
          <p className="muted small">{policy.disclaimer}</p>
          <button type="button" className="link-btn" onClick={onClosePolicy}>
            收起
          </button>
        </div>
      )}

      {quickReplies.length > 0 && (
        <div className="quick-replies">
          {quickReplies.map((q) => (
            <button key={q} type="button" className="chip-btn" onClick={() => send(q)}>
              {q}
            </button>
          ))}
        </div>
      )}

      {progress.done >= progress.total && (
        <button type="button" className="btn-primary" onClick={onShowStations} data-testid="goto-stations">
          查看附近站点并预约
        </button>
      )}

      <div className="composer">
        <button
          type="button"
          className="voice-btn"
          onClick={onVoice}
          title="语音输入"
          data-testid="voice-btn"
          aria-label="语音输入"
        >
          🎙
        </button>
        <input
          type="text"
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && send()}
          placeholder="输入消息…（也可直接问政策，如：有保险吗？）"
          data-testid="chat-input"
          aria-label="输入消息"
        />
        <button type="button" className="btn-primary send-btn" onClick={() => send()} disabled={busy}>
          发送
        </button>
      </div>
      <button type="button" className="link-btn policy-ask" onClick={onAskPolicy}>
        问政策
      </button>
    </div>
  )
}
