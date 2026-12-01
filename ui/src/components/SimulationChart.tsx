import {
  useLayoutEffect,
  useRef,
  useState,
  type KeyboardEvent,
  type PointerEvent,
  type ReactNode,
} from 'react'
import { euro, month, whole } from '../format.ts'
import type { SimulationEntry } from '../types.ts'

// Geometry of the plot, in the units of the SVG view box.
const WIDTH = 720
const HEIGHT = 280
const LEFT = 62
const RIGHT = 150
const TOP = 26
const BOTTOM = 28
const LABEL_HEIGHT = 15
/** Distance between crosshair and tooltip, in pixels. */
const TOOLTIP_GAP = 12
/** Lines are named at their ends only if they are few and their names short. */
const MOST_END_LABELS = 4
const LONGEST_END_LABEL = 22

/** How a line style is drawn; the style tells depots apart where colour stands for the product. */
const DASHES = { solid: undefined, dashed: '7 5', dotted: '1 5' }

/** A short piece of a line in its colour and style, for legends and tables. */
export function LineKey({ entry }: { entry: Pick<SimulationEntry, 'colour' | 'style'> }) {
  return (
    <svg className="line-key" viewBox="0 0 22 8" aria-hidden="true">
      <line x1="1" x2="21" y1="4" y2="4" stroke={entry.colour} strokeDasharray={DASHES[entry.style]} />
    </svg>
  )
}

/** A step of 1, 2 or 5 times a power of ten that gives about four gridlines. */
function niceStep(maximum: number): number {
  const rough = maximum / 4
  const magnitude = 10 ** Math.floor(Math.log10(rough))
  const factor = [1, 2, 5, 10].find((candidate) => candidate * magnitude >= rough) ?? 10
  return factor * magnitude
}

/**
 * The readout next to the crosshair. It is as wide as its content, stands on the side of the
 * crosshair that has room for it, and never leaves the plot. `at` is the crosshair's position
 * as a share of the plot's width.
 */
function Tooltip({ at, children }: { at: number; children: ReactNode }) {
  const box = useRef<HTMLDivElement>(null)
  useLayoutEffect(() => {
    const tooltip = box.current
    if (!tooltip?.parentElement) return
    const plot = tooltip.parentElement.clientWidth
    const crosshair = at * plot
    const fitsRight = crosshair + TOOLTIP_GAP + tooltip.offsetWidth <= plot
    const left = fitsRight ? crosshair + TOOLTIP_GAP : crosshair - TOOLTIP_GAP - tooltip.offsetWidth
    tooltip.style.left = `${Math.max(0, Math.min(left, plot - tooltip.offsetWidth))}px`
  })
  return (
    <div ref={box} className="tooltip">
      {children}
    </div>
  )
}

/**
 * Value over time of each product in its depot, as one line each, with what was paid in as a
 * wash behind them. Colour and style of a line are decided by the agent; this only draws them.
 * Hovering or the arrow keys read out one month for all lines.
 */
export function SimulationChart({ entries }: { entries: SimulationEntry[] }) {
  const [hovered, setHovered] = useState<number | null>(null)
  const drawn = entries.map((entry) => ({ ...entry, series: entry.simulation.series }))
  if (drawn.length === 0) return null

  const points = drawn[0].series.length
  const paidIn = drawn[0].series.map((point) => Number(point.contributions))
  const highest = Math.max(...drawn.flatMap((entry) => entry.series.map((p) => Number(p.value))))
  const step = niceStep(highest)
  const top = Math.ceil(highest / step) * step

  const x = (index: number) => LEFT + (index / (points - 1)) * (WIDTH - LEFT - RIGHT)
  const y = (value: number) => HEIGHT - BOTTOM - (value / top) * (HEIGHT - TOP - BOTTOM)
  const path = (values: number[]) =>
    values.map((value, index) => `${index ? 'L' : 'M'}${x(index)},${y(value)}`).join('')

  const ticks = Array.from({ length: top / step + 1 }, (_, index) => index * step)
  // The value at the end of December is where the next year begins; label every second year.
  const years = drawn[0].series.flatMap((point, index) => {
    const nextYear = Number(point.month.slice(0, 4)) + 1
    return point.month.slice(5, 7) === '12' && nextYear % 2 === 0 ? [{ index, year: nextYear }] : []
  })

  // Name the lines at their ends only if the names fit and do not collide; the legend always does.
  const ends = [
    ...drawn.map((entry) => ({ name: entry.label, at: y(Number(entry.series.at(-1)!.value)) })),
    { name: 'Einzahlungen', at: y(paidIn.at(-1)!) },
  ].sort((a, b) => a.at - b.at)
  const separable =
    drawn.length <= MOST_END_LABELS &&
    ends.every((end) => end.name.length <= LONGEST_END_LABEL) &&
    ends.every((end, i) => i === 0 || end.at - ends[i - 1].at >= LABEL_HEIGHT)

  const nearest = (event: PointerEvent<SVGRectElement>) => {
    const box = event.currentTarget.getBoundingClientRect()
    const share = (event.clientX - box.left) / box.width
    setHovered(Math.round(Math.min(1, Math.max(0, share)) * (points - 1)))
  }
  const byKeyboard = (event: KeyboardEvent) => {
    const move = { ArrowLeft: -1, ArrowRight: 1 }[event.key]
    if (move === undefined) return
    event.preventDefault()
    setHovered((index) => Math.min(points - 1, Math.max(0, (index ?? points - 1) + move)))
  }

  return (
    <figure className="chart">
      <ul className="legend">
        {drawn.map((entry) => (
          <li key={entry.label}>
            <LineKey entry={entry} />
            {entry.label}
          </li>
        ))}
        <li>
          <span className="wash-key" />
          Einzahlungen
        </li>
      </ul>

      <div className="plot">
        <svg
          viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
          role="img"
          aria-label="Wertentwicklung je Produkt und Depot; mit den Pfeiltasten Monat für Monat ablesbar"
          tabIndex={0}
          onKeyDown={byKeyboard}
          onFocus={() => setHovered((index) => index ?? points - 1)}
          onBlur={() => setHovered(null)}
        >
          {ticks.map((tick) => (
            <g key={tick}>
              <line className="grid" x1={LEFT} x2={WIDTH - RIGHT} y1={y(tick)} y2={y(tick)} />
              <text className="tick" x={LEFT - 8} y={y(tick)} textAnchor="end" dy="0.32em">
                {whole(tick)}
              </text>
            </g>
          ))}
          {years.map(({ index, year }) => (
            <text key={year} className="tick" x={x(index)} y={HEIGHT - 8} textAnchor="middle">
              {year}
            </text>
          ))}
          <text className="tick" x={LEFT - 8} y={TOP - 14} textAnchor="end">
            Euro
          </text>

          <path
            className="wash"
            d={`${path(paidIn)}L${x(points - 1)},${y(0)}L${x(0)},${y(0)}Z`}
          />
          {drawn.map((entry) => (
            <path
              key={entry.label}
              className="series"
              stroke={entry.colour}
              strokeDasharray={DASHES[entry.style]}
              d={path(entry.series.map((point) => Number(point.value)))}
            />
          ))}
          {drawn.map((entry) => (
            <circle
              key={entry.label}
              className="marker"
              fill={entry.colour}
              cx={x(points - 1)}
              cy={y(Number(entry.series.at(-1)!.value))}
              r={4}
            />
          ))}
          {separable &&
            ends.map((end) => (
              <text key={end.name} className="end-label" x={WIDTH - RIGHT + 10} y={end.at} dy="0.32em">
                {end.name}
              </text>
            ))}

          {hovered !== null && (
            <g>
              <line className="crosshair" x1={x(hovered)} x2={x(hovered)} y1={TOP} y2={HEIGHT - BOTTOM} />
              {drawn.map((entry) => (
                <circle
                  key={entry.label}
                  className="marker"
                  fill={entry.colour}
                  cx={x(hovered)}
                  cy={y(Number(entry.series[hovered].value))}
                  r={4}
                />
              ))}
            </g>
          )}
          <rect
            className="hit-area"
            x={LEFT}
            y={TOP}
            width={WIDTH - LEFT - RIGHT}
            height={HEIGHT - TOP - BOTTOM}
            onPointerMove={nearest}
            onPointerLeave={() => setHovered(null)}
          />
        </svg>

        {hovered !== null && (
          <Tooltip at={x(hovered) / WIDTH}>
            <div className="tooltip-title">{month(drawn[0].series[hovered].month)}</div>
            {drawn.map((entry) => (
              <div key={entry.label} className="tooltip-row">
                <LineKey entry={entry} />
                <strong>{euro(entry.series[hovered].value)}</strong>
                <span>{entry.label}</span>
              </div>
            ))}
            <div className="tooltip-row">
              <span className="wash-key" />
              <strong>{euro(paidIn[hovered])}</strong>
              <span>Einzahlungen</span>
            </div>
          </Tooltip>
        )}
      </div>
    </figure>
  )
}
