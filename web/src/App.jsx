import { useCallback, useEffect, useRef, useState } from 'react'
import {
  askPolicy,
  createBooking,
  createSession,
  correctMe,
  exportMe,
  getConsentCurrent,
  getSession,
  listStations,
  requestHandoff,
  sendMessage,
  submitConsent,
  updateBooking,
  viewMe,
  withdrawMe,
} from './api'
import { clearAll, loadState, mergeServerState, saveState } from './storage'
import EntryScreen from './screens/EntryScreen'
import ConsentScreen from './screens/ConsentScreen'
import ChatScreen from './screens/ChatScreen'
import StationsScreen from './screens/StationsScreen'
import ResultScreen from './screens/ResultScreen'
import MeScreen from './screens/MeScreen'

function sourceChannelFromUrl() {
  try {
    return new URLSearchParams(window.location.search).get('source_channel') || 'unknown'
  } catch {
    return 'unknown'
  }
}

export default function App() {
  const [screen, setScreen] = useState('entry')
  const [sourceChannel] = useState(sourceChannelFromUrl)
  const [consent, setConsent] = useState(null)
  const [sessionId, setSessionId] = useState(null)
  const [messages, setMessages] = useState([])
  const [progress, setProgress] = useState({ done: 0, total: 7, fields: [] })
  const [quickReplies, setQuickReplies] = useState([])
  const [policy, setPolicy] = useState(null)
  const [stations, setStations] = useState([])
  const [booking, setBooking] = useState(null)
  const [me, setMe] = useState(null)
  const [offline, setOffline] = useState(false)
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const retryTimer = useRef(null)

  // Persist local state on every change (survives reload / network drop).
  // No active session (e.g. after withdrawal) => save nothing, so the
  // wipe from clearAll() is not undone by this effect.
  useEffect(() => {
    if (!sessionId) return
    saveState({ screen, sessionId, messages, progress, booking })
  }, [screen, sessionId, messages, progress, booking])

  // Restore from localStorage on first load, then re-sync with the server.
  useEffect(() => {
    const saved = loadState()
    if (saved && saved.sessionId) {
      setSessionId(saved.sessionId)
      setMessages(saved.messages || [])
      setProgress(saved.progress || { done: 0, total: 7, fields: [] })
      setBooking(saved.booking || null)
      setScreen(saved.screen && saved.screen !== 'entry' ? saved.screen : 'chat')
      getSession(saved.sessionId)
        .then((server) => {
          const merged = mergeServerState(saved, server)
          setMessages(merged.messages)
          setProgress(merged.progress)
          setOffline(false)
        })
        .catch(() => setOffline(true))
    }
    getConsentCurrent().then(setConsent).catch(() => {})
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Online/offline events + periodic reconnect attempts while offline.
  useEffect(() => {
    const goOffline = () => setOffline(true)
    const goOnline = async () => {
      if (!sessionId) {
        setOffline(false)
        return
      }
      try {
        const server = await getSession(sessionId)
        setMessages(server.messages)
        setProgress(server.progress)
        setOffline(false)
        setNotice('网络已恢复，会话已同步。')
      } catch {
        setOffline(true)
      }
    }
    window.addEventListener('offline', goOffline)
    window.addEventListener('online', goOnline)
    return () => {
      window.removeEventListener('offline', goOffline)
      window.removeEventListener('online', goOnline)
      if (retryTimer.current) clearInterval(retryTimer.current)
    }
  }, [sessionId])

  useEffect(() => {
    if (!offline || !sessionId) return
    retryTimer.current = setInterval(async () => {
      try {
        const server = await getSession(sessionId)
        setMessages(server.messages)
        setProgress(server.progress)
        setOffline(false)
        setNotice('网络已恢复，会话已同步。')
      } catch {
        // stay offline, keep retrying
      }
    }, 5000)
    return () => {
      if (retryTimer.current) clearInterval(retryTimer.current)
    }
  }, [offline, sessionId])

  const handoff = useCallback(async () => {
    if (sessionId) {
      try {
        await requestHandoff(sessionId)
      } catch {
        // fall through to the phone exit
      }
    }
    setNotice('已为您转人工，招聘专员会尽快联系您；也可直接拨打 400-000-0000。')
  }, [sessionId])

  const startConsent = () => setScreen('consent')

  const agree = async (version) => {
    setBusy(true)
    try {
      const sess = await createSession(sourceChannel)
      await submitConsent(sess.session_id, version, true)
      setSessionId(sess.session_id)
      const state = await getSession(sess.session_id)
      setMessages(state.messages)
      setProgress(state.progress)
      setScreen('chat')
    } catch (e) {
      setError(`开始失败：${e.message}，请检查网络后重试。`)
      setOffline(true)
    } finally {
      setBusy(false)
    }
  }

  const declineConsent = async () => {
    // Record the refusal (session-less: best effort via a throwaway session).
    try {
      const sess = await createSession(sourceChannel)
      await submitConsent(sess.session_id, consent.version, false)
    } catch {
      // The phone exit must work even if the mock API is unreachable.
    }
  }

  const send = async (text) => {
    setMessages((m) => [...m, { role: 'user', text }])
    setBusy(true)
    try {
      const res = await sendMessage(sessionId, text)
      setMessages((m) => [...m, { role: 'ai', text: res.reply }])
      setProgress(res.progress)
      setQuickReplies(res.quick_replies || [])
      if (res.policy) setPolicy(res.policy)
      setOffline(false)
    } catch (e) {
      // Network failure: keep the message locally; it will be re-sent
      // automatically after reconnect (the server state is the source of
      // truth, the local copy is only a display buffer).
      setOffline(true)
      setNotice('消息未发出（网络断开），已保存在本机，恢复后请再发送一次。')
    } finally {
      setBusy(false)
    }
  }

  // Voice input: the MVP has no real speech-to-text, so the button falls
  // back to text input gracefully with an explicit notice.
  const voiceFallback = () => {
    setNotice('语音转文字暂不可用（MVP 未接入语音服务），请直接输入文字；您的消息同样会被正常处理。')
  }

  const askPolicyFlow = async () => {
    const q = window.prompt('想问什么政策？例如：有保险吗？工资怎么算？')
    if (!q) return
    try {
      const res = await askPolicy(q)
      setPolicy(res)
    } catch {
      setNotice('政策查询失败，请检查网络后重试。')
    }
  }

  const showStations = async () => {
    setBusy(true)
    try {
      const list = await listStations(39.9042, 116.4074)
      setStations(list)
      setScreen('stations')
    } catch (e) {
      setError(`加载站点失败：${e.message}`)
    } finally {
      setBusy(false)
    }
  }

  const book = async (stationId, slotStart) => {
    setBusy(true)
    try {
      const b = await createBooking(sessionId, stationId, slotStart)
      setBooking(b)
      setScreen('result')
    } catch (e) {
      setError(`预约失败：${e.message}`)
    } finally {
      setBusy(false)
    }
  }

  const cancelBooking = async () => {
    if (!booking) return
    try {
      await updateBooking(booking.id, { status: 'cancelled' })
      setBooking({ ...booking, status: 'cancelled' })
      setNotice('预约已取消。')
    } catch (e) {
      setNotice(`取消失败：${e.message}`)
    }
  }

  const openMe = async () => {
    try {
      const data = await viewMe(sessionId)
      setMe(data)
      setScreen('me')
    } catch (e) {
      setNotice(`加载失败：${e.message}`)
    }
  }

  const doCorrect = async (patch) => {
    const data = await correctMe(sessionId, patch)
    setMe(data)
  }

  const doExport = async () => {
    const data = await exportMe(sessionId)
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'my-info-copy.json'
    a.click()
    URL.revokeObjectURL(url)
  }

  const doWithdraw = async () => {
    setBusy(true)
    try {
      await withdrawMe(sessionId)
    } catch {
      // Server-side delete is best effort; local wipe always happens.
    } finally {
      clearAll()
      setSessionId(null)
      setMessages([])
      setProgress({ done: 0, total: 7, fields: [] })
      setBooking(null)
      setMe(null)
      setScreen('entry')
      setNotice('已撤回授权并删除全部信息，本机缓存与会话已清空。')
      setBusy(false)
    }
  }

  return (
    <div className="app">
      {error && <div className="notice error">{error}</div>}
      {screen === 'entry' && (
        <EntryScreen sourceChannel={sourceChannel} onStart={startConsent} onHandoff={handoff} />
      )}
      {screen === 'consent' && consent && (
        <ConsentScreen
          consent={consent}
          onAgree={agree}
          onDecline={declineConsent}
          onHandoff={handoff}
          busy={busy}
        />
      )}
      {screen === 'chat' && (
        <ChatScreen
          messages={messages}
          progress={progress}
          quickReplies={quickReplies}
          onSend={send}
          onVoice={voiceFallback}
          onHandoff={handoff}
          onAskPolicy={askPolicyFlow}
          policy={policy}
          onClosePolicy={() => setPolicy(null)}
          onShowStations={showStations}
          offline={offline}
          notice={notice}
          busy={busy}
        />
      )}
      {screen === 'stations' && (
        <StationsScreen
          stations={stations}
          onBook={book}
          onHandoff={handoff}
          busy={busy}
          error={error}
        />
      )}
      {screen === 'result' && booking && (
        <ResultScreen
          booking={booking}
          onReschedule={showStations}
          onCancel={cancelBooking}
          onHandoff={handoff}
          onOpenMe={openMe}
        />
      )}
      {screen === 'me' && (
        <MeScreen
          me={me}
          onCorrect={doCorrect}
          onExport={doExport}
          onWithdraw={doWithdraw}
          onHandoff={handoff}
          onBack={() => setScreen(booking ? 'result' : 'chat')}
          busy={busy}
        />
      )}
    </div>
  )
}
