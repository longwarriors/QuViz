import { serializeStageSvg, stageSvgFileName } from './lab1d/exportSvg'

/** Save the ready plot, including its computed paint and the paper background. */
export function captureLab1dStage(experimentId: string | null, root: ParentNode = document, now = new Date()): boolean {
  const svg = root.querySelector<SVGSVGElement>('[data-lab1d-stage][data-scene-ready]:not([data-scene-ready=""]) > svg')
  if (!experimentId || !svg) return false
  try {
    const link = svg.ownerDocument.createElement('a')
    link.download = stageSvgFileName(experimentId, now)
    link.href = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(serializeStageSvg(svg))}`
    link.click()
    return true
  } catch {
    return false
  }
}
