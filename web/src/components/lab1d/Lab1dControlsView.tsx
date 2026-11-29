import { Eye, FlaskConical, SlidersHorizontal, X, type LucideIcon } from 'lucide-react'
import { useEffect, useRef, useState, type ReactNode } from 'react'

import { ControlGroup } from '../controls/ControlGroup'
import { OptionRow } from '../controls/rows'
import { LevelList, revealListSelection } from './LevelList'
import {
  OVERLAY_LABELS,
  snapToLattice,
  unitLabel,
  VIEW_LABELS,
  type ExperimentOption,
  type Lab1dSelection,
  type LevelModel,
  type OverlayOption,
  type ParameterControl,
} from './model'

type GroupId = 'experiment' | 'parameters' | 'display'

const GROUPS: readonly { id: GroupId; label: string; icon: LucideIcon }[] = [
  { id: 'experiment', label: '实验', icon: FlaskConical },
  { id: 'parameters', label: '参数', icon: SlidersHorizontal },
  { id: 'display', label: '显示', icon: Eye },
]

export interface Lab1dControlsViewProps {
  experiments: readonly ExperimentOption[]
  selection: Lab1dSelection
  parameters: readonly ParameterControl[]
  /** The experiment's views, catalogue order. */
  views: readonly string[]
  overlays: readonly OverlayOption[]
  /** The stationary levels, for the keyboard level list; absent for an evolution. */
  levels?: readonly LevelModel[]
  staticMode: boolean
  /** Why the chosen combination has no data in the static build (shown verbatim), or null. */
  notPrecomputed?: string | null
  /** Expanded panel, or the round 调节 button. Uncontrolled default: open. */
  open?: boolean
  /** What the shell puts first in the panel head (the workbench switch at ≤ 1180 px). */
  headSlot?: ReactNode
  onOpenChange?(open: boolean): void
  onExperiment(id: string): void
  onParameter(id: string, value: number | string): void
  onView(view: string): void
  onOverlay(id: string, active: boolean): void
  onLevel(level: number): void
}

/**
 * One 参数 row (spec §4.4 控件): a live lattice is a native range snapped to
 * the lattice; a list of more than three values (the static values, or a
 * live Δx list) is an index slider whose aria-valuetext names the physical
 * value. Up to three choices are chips, including a single fixed choice.
 */
function ParameterRow({
  control,
  staticMode,
  onChange,
}: {
  control: ParameterControl
  staticMode: boolean
  onChange: (id: string, value: number | string) => void
}) {
  const { id, domain } = control
  const unit = unitLabel(control.unit)
  const suffix = unit === '' ? '' : ` ${unit}`
  const label = unit === '' ? control.label : `${control.label} / ${unit}`
  const currentValueText = `${control.label} = ${control.value}${suffix}`
  if (domain.kind === 'lattice') {
    const value = Number(control.value)
    return (
      <label className="qv-param-row" data-lab1d-parameter={id}>
        <span className="qv-param-label">{label}</span>
        <input
          type="range"
          min={domain.min}
          max={domain.max}
          step={domain.step}
          value={value}
          aria-valuetext={currentValueText}
          onChange={(event) => onChange(id, snapToLattice(Number(event.target.value), domain.min, domain.max, domain.step))}
        />
        <span className="qv-param-value">{String(value)}</span>
      </label>
    )
  }
  const values = domain.values
  const text = (index: number): string => domain.labels?.[index] ?? String(values[index])
  const valueText = (index: number): string => control.valueTexts?.[index] ?? `${control.label} = ${String(values[index])}${suffix}`
  const index = values.indexOf(control.value)
  if (values.length === 0) {
    return (
      <div className="qv-param-row" data-lab1d-parameter={id}>
        <span className="qv-param-label">{label}</span>
        <output>—</output>
      </div>
    )
  }
  if (values.length <= 3) {
    const fixed = values.length === 1 && index === 0
    const fixedReason = staticMode ? '静态教材版固定此参数' : '此实验的合法取值只有这一个'
    return (
      <div className="qv-choice-row" data-lab1d-parameter={id}>
        <span className="qv-param-label">{label}</span>
        <div className="qv-chips" role="group" aria-label={control.label}>
          {index === -1 ? <span className="qv-param-value">{currentValueText}</span> : null}
          {values.map((option, at) => (
            <button
              type="button"
              key={String(option)}
              data-choice-value={String(option)}
              className={option === control.value ? 'active' : ''}
              aria-pressed={option === control.value}
              disabled={fixed}
              title={fixed ? fixedReason : valueText(at)}
              onClick={() => onChange(id, option)}
            >
              {text(at)}
            </button>
          ))}
        </div>
      </div>
    )
  }
  return (
    <label className="qv-param-row" data-lab1d-parameter={id}>
      <span className="qv-param-label">{label}</span>
      <input
        type="range"
        min={index === -1 ? -1 : 0}
        max={values.length - 1}
        step={1}
        value={index}
        aria-valuetext={index === -1 ? currentValueText : valueText(index)}
        data-index-slider="true"
        onChange={(event) => {
          const option = values[Number(event.target.value)]
          if (option !== undefined) onChange(id, option)
        }}
      />
      <span className="qv-param-value">{index === -1 ? String(control.value) : text(index)}</span>
    </label>
  )
}

function OverlaySwitch({ option, onChange }: { option: OverlayOption; onChange: (id: string, active: boolean) => void }) {
  const reasonId = `qv-lab1d-overlay-reason-${option.id}`
  const unavailable = option.reason !== null
  return (
    <>
      <button
        type="button"
        role="switch"
        className="qv-switch-row"
        data-overlay={option.id}
        aria-checked={option.active && !unavailable}
        aria-disabled={unavailable ? 'true' : undefined}
        aria-describedby={unavailable ? reasonId : undefined}
        onClick={() => {
          if (!unavailable) onChange(option.id, !option.active)
        }}
      >
        <span>{OVERLAY_LABELS[option.id] ?? option.id}</span>
        <span className="qv-switch" aria-hidden="true" />
      </button>
      {unavailable ? (
        <p className="qv-notice" data-tone="info" id={reasonId} data-overlay-reason={option.id}>
          {option.reason}
        </p>
      ) : null}
    </>
  )
}

/**
 * The 1D control panel (contract "C produces"): 实验 (by chapter), 参数 (the
 * parameter rows, the not-precomputed reason and the level list) and 显示
 * (view chips and overlay switches), in the 3D panel's glass and rows. It
 * reads no store: everything arrives in props, every change leaves as a
 * callback.
 */
export function Lab1dControlsView({
  experiments,
  selection,
  parameters,
  views,
  overlays,
  levels,
  staticMode,
  notPrecomputed = null,
  open: controlledOpen,
  headSlot,
  onOpenChange,
  onExperiment,
  onParameter,
  onView,
  onOverlay,
  onLevel,
}: Lab1dControlsViewProps) {
  const [localOpen, setLocalOpen] = useState(true)
  const open = controlledOpen ?? localOpen
  const setOpen = (next: boolean): void => {
    if (controlledOpen === undefined) setLocalOpen(next)
    onOpenChange?.(next)
  }
  const [expanded, setExpanded] = useState<Record<GroupId, boolean>>({ experiment: true, parameters: true, display: true })
  const [active, setActive] = useState<GroupId>('experiment')
  const sections = useRef<Partial<Record<GroupId, HTMLElement | null>>>({})

  useEffect(() => {
    const list = sections.current.experiment?.querySelector<HTMLElement>('.qv-group-body')
    revealListSelection(list, '[aria-pressed="true"]')
  }, [open, expanded.experiment, selection.experimentId, experiments.length])

  if (!open) {
    return (
      <button
        type="button"
        className="qv-controls-fab qv-glass"
        data-chrome=""
        data-action="open-controls"
        aria-label="调节"
        title="展开控制面板"
        onClick={() => setOpen(true)}
      >
        <SlidersHorizontal size={22} aria-hidden="true" />
      </button>
    )
  }

  const chapters = [...new Set(experiments.map((experiment) => experiment.chapter))].sort((a, b) => a - b)
  const reveal = (id: GroupId): void => {
    setActive(id)
    setExpanded((current) => ({ ...current, [id]: true }))
    sections.current[id]?.scrollIntoView?.({ block: 'nearest' })
  }
  const body: Record<GroupId, ReactNode> = {
    experiment: chapters.map((chapter) => (
      <div className="qv-band" key={chapter} data-chapter={chapter}>
        <p className="qv-subhead">{`第 ${chapter} 章`}</p>
        {experiments
          .filter((experiment) => experiment.chapter === chapter)
          .map((experiment) => (
            <OptionRow
              key={experiment.id}
              label={experiment.title}
              note={experiment.summary}
              title={experiment.summary}
              pressed={experiment.id === selection.experimentId}
              tags={[{ text: experiment.kind === 'evolution' ? '演化' : '定态' }]}
              data={{ 'data-experiment': experiment.id }}
              onClick={() => onExperiment(experiment.id)}
            />
          ))}
      </div>
    )),
    parameters: (
      <div className="qv-band">
        {parameters.length === 0 ? <p className="qv-empty">此实验没有可调参数。</p> : null}
        {parameters.map((control) => (
          <ParameterRow key={control.id} control={control} staticMode={staticMode} onChange={onParameter} />
        ))}
        {notPrecomputed === null ? null : (
          <p className="qv-notice" role="status" data-not-precomputed="">
            {notPrecomputed}
          </p>
        )}
        {levels === undefined || levels.length === 0 ? null : (
          <>
            <p className="qv-subhead">能级（↑/↓ 选择）</p>
            <LevelList levels={levels} selected={selection.level} onSelect={onLevel} />
          </>
        )}
      </div>
    ),
    display: (
      <div className="qv-band">
        <div className="qv-choice-row">
          <span className="qv-param-label">视图</span>
          <div className="qv-chips" role="group" aria-label="视图">
            {views.map((view) => (
              <button
                type="button"
                key={view}
                data-view-choice={view}
                className={view === selection.view ? 'active' : ''}
                aria-pressed={view === selection.view}
                onClick={() => onView(view)}
              >
                {VIEW_LABELS[view] ?? view}
              </button>
            ))}
          </div>
        </div>
        {overlays.map((option) => (
          <OverlaySwitch key={option.id} option={option} onChange={onOverlay} />
        ))}
      </div>
    ),
  }

  return (
    <aside className="qv-controls qv-glass qv-lab1d-controls" data-chrome="" data-lab1d-controls="" aria-label="控制面板">
      <div className="qv-controls-head">
        {headSlot}
        <h2>控制</h2>
        <button
          type="button"
          className="qv-icon-button"
          data-action="collapse-controls"
          aria-label="收起控制面板"
          title="收起为“调节”按钮"
          onClick={() => setOpen(false)}
        >
          <X size={18} aria-hidden="true" />
        </button>
      </div>
      <nav className="qv-context-nav" aria-label="控制上下文">
        {GROUPS.map(({ id, label }) => (
          <button type="button" key={id} aria-pressed={active === id} onClick={() => reveal(id)}>
            {label}
          </button>
        ))}
      </nav>
      <div className="qv-controls-body">
        {GROUPS.map(({ id, label, icon }) => (
          <ControlGroup
            key={id}
            id={`lab1d-${id}`}
            title={label}
            icon={icon}
            expanded={expanded[id]}
            onToggle={() => {
              setActive(id)
              setExpanded((current) => ({ ...current, [id]: !current[id] }))
            }}
            sectionRef={(node) => {
              sections.current[id] = node
            }}
          >
            {body[id]}
          </ControlGroup>
        ))}
      </div>
    </aside>
  )
}
