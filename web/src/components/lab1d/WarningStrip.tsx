import { LINE_HEIGHT, PAD, STAGE_FONT_SIZE, type WarningLayout } from './stageLayout'

/**
 * The warning strip at the top of the drawable area (spec §4.4, D14): ⚠ and
 * the server's first warning verbatim, the deliberate-demo note verbatim, and
 * 「另有 n 条（见可信度卡片）」. Drawn inside the stage svg, so an embedded
 * textbook figure shows it too; the <title> carries every text in full when a
 * narrow plot had to wrap or cut a line.
 */
export function WarningStrip({ layout }: { layout: WarningLayout | null }) {
  if (layout === null) return null
  const { box, lines, full } = layout
  return (
    <g className="qv-lab1d-warning" data-lab1d-warning="" data-box="warning">
      <title>{full}</title>
      <rect x={box.x} y={box.y} width={box.width} height={box.height} rx={6} />
      <rect className="qv-lab1d-warning-accent" x={box.x} y={box.y + 3} width={3} height={box.height - 6} rx={1.5} />
      <text>
        {lines.map((line, index) => (
          <tspan
            key={index}
            x={box.x + PAD}
            y={box.y + PAD / 2 + STAGE_FONT_SIZE + index * LINE_HEIGHT}
          >
            {line}
          </tspan>
        ))}
      </text>
    </g>
  )
}
