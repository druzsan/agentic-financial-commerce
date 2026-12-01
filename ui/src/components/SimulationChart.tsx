import { useState, type KeyboardEvent, type PointerEvent } from 'react'
import { euro, month, whole } from '../format.ts'
import type { SimulationEntry } from '../types.ts'

// Geometry of the plot, in the units of the SVG view box.
const WIDTH = 720
const HEIGHT = 280
const LEFT = 62
const RIGHT = 132
const TOP = 26
const BOTTOM = 28
const LABEL_HEIGHT = 15

/** A step of 1, 2 or 5 times a power of ten that gives about four gridlines. */
function niceStep(maximum: number): number {
  const rough = maximum / 4
  const magnitude = 10 ** Math.floor(Math.log10(rough))
  const factor = [1, 2, 5, 10].find((candidate) => candidate * magnitude >= rough) ?? 10
  return factor * magnitude
}

/**
 * Value over time at each provider, as lines in the providers' colours, with what was paid in
 * as a wash behind them. Hovering or the arrow keys read out one month for all providers.
 */
export function SimulationChart({ entries }: { entries: SimulationEntry[] }) {
  const [hovered, setHovered] = useState<number | null>(null)
  const drawn = entries.flatMap((entry) =>
    entry.simulation ? [{ ...entry, series: entry.simulation.series }] : [],
  )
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

  // Name the lines at their ends only if the names do not collide; the legend always does.
  const ends = [
    ...drawn.map((entry) => ({ name: entry.provider, at: y(Number(entry.series.at(-1)!.value)) })),
    { name: 'Einzahlungen', at: y(paidIn.at(-1)!) },
  ].sort((a, b) => a.at - b.at)
  const separable = ends.every((end, i) => i === 0 || end.at - ends[i - 1].at >= LABEL_HEIGHT)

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
          <li key={entry.provider}>
            <span className="line-key" style={{ background: entry.colour }} />
            {entry.provider}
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
          aria-label="Wertentwicklung je Anbieter; mit den Pfeiltasten Monat für Monat ablesbar"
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
              key={entry.provider}
              className="series"
              stroke={entry.colour}
              d={path(entry.series.map((point) => Number(point.value)))}
            />
          ))}
          {drawn.map((entry) => (
            <circle
              key={entry.provider}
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
                  key={entry.provider}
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
          <div
            className={`tooltip ${hovered > points / 2 ? 'left-of-pointer' : ''}`}
            style={{ left: `${(x(hovered) / WIDTH) * 100}%` }}
          >
            <div className="tooltip-title">{month(drawn[0].series[hovered].month)}</div>
            {drawn.map((entry) => (
              <div key={entry.provider} className="tooltip-row">
                <span className="line-key" style={{ background: entry.colour }} />
                <strong>{euro(entry.series[hovered].value)}</strong>
                <span>{entry.provider}</span>
              </div>
            ))}
            <div className="tooltip-row">
              <span className="wash-key" />
              <strong>{euro(paidIn[hovered])}</strong>
              <span>Einzahlungen</span>
            </div>
          </div>
        )}
      </div>
    </figure>
  )
}
