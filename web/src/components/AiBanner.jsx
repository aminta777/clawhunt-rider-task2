// AI identity banner — rendered on EVERY screen (acceptance criterion 3).
export const AI_BANNER_TEXT = '本服务由 AI 提供 · 可随时转人工'

export default function AiBanner({ onHandoff }) {
  return (
    <div className="ai-banner" data-testid="ai-banner">
      <span>{AI_BANNER_TEXT}</span>
      <button type="button" className="link-btn" onClick={onHandoff}>
        转人工
      </button>
    </div>
  )
}
