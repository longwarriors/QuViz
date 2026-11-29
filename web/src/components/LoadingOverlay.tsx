/** What the 3D scene is doing while the card is up. */
export const SCENE_LOADING_DETAIL = '采样 · 网格构建 · GPU 上传'

export function LoadingOverlay({ visible, detail = SCENE_LOADING_DETAIL }: { visible: boolean; detail?: string }) {
  if (!visible) return null
  return (
    <div className="loading-overlay qv-glass-strong" data-chrome="">
      <div className="loader-orbit"><i /><i /><i /></div>
      <strong>正在构建量子场</strong>
      <span>{detail}</span>
    </div>
  )
}
