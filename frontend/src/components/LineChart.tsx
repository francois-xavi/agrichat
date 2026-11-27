export interface ChartPoint {
  label: string
  sublabel?: string
  value: number
  min?: number
  max?: number
}

/**
 * Courbe légère en SVG (pas de librairie : pages légères en 3G).
 * Affiche la valeur moyenne, la fourchette min–max en bande et, au besoin, une médiane de référence.
 */
export function LineChart({
  points,
  reference,
  referenceLabel,
  unitSuffix = 'F',
  title,
}: {
  points: ChartPoint[]
  reference?: number
  referenceLabel?: string
  unitSuffix?: string
  title: string
}) {
  const W = 760
  const H = 300
  const pad = { l: 52, r: 24, t: 36, b: 56 }
  const all = points.flatMap((p) => [p.value, p.min ?? p.value, p.max ?? p.value]).concat(reference ?? [])
  const lo = Math.floor((Math.min(...all) - 5) / 10) * 10
  const hi = Math.ceil((Math.max(...all) + 5) / 10) * 10
  const x = (i: number) => pad.l + (points.length === 1 ? 0.5 : i / (points.length - 1)) * (W - pad.l - pad.r)
  const y = (v: number) => pad.t + (1 - (v - lo) / (hi - lo || 1)) * (H - pad.t - pad.b)
  const ticks = Array.from({ length: 5 }, (_, i) => Math.round(lo + ((hi - lo) * i) / 4))
  const line = points.map((p, i) => `${i ? 'L' : 'M'}${x(i)},${y(p.value)}`).join(' ')
  const hasBand = points.every((p) => p.min !== undefined && p.max !== undefined)
  const band = hasBand
    ? points.map((p, i) => `${i ? 'L' : 'M'}${x(i)},${y(p.max!)}`).join(' ') +
      ' ' +
      [...points].reverse().map((p, j) => `L${x(points.length - 1 - j)},${y(p.min!)}`).join(' ') +
      ' Z'
    : ''
  const showEvery = points.length > 8 ? 2 : 1

  return (
    <figure className="w-full">
      <svg viewBox={`0 0 ${W} ${H}`} className="h-auto w-full" role="img" aria-label={title}>
        {ticks.map((t) => (
          <g key={t}>
            <line x1={pad.l} x2={W - pad.r} y1={y(t)} y2={y(t)} stroke="#dbe7dd" strokeDasharray="4 4" />
            <text x={pad.l - 10} y={y(t) + 5} textAnchor="end" fontSize="14" fill="#5b6b61">
              {t} {unitSuffix}
            </text>
          </g>
        ))}
        {hasBand && <path d={band} fill="#1F5A3D" opacity="0.12" />}
        {reference !== undefined && (
          <g>
            <line x1={pad.l} x2={W - pad.r} y1={y(reference)} y2={y(reference)} stroke="#8A5A12" strokeDasharray="6 5" strokeWidth="1.5" />
            <text x={pad.l + 6} y={y(reference) + 18} textAnchor="start" fontSize="13" fontWeight="700" fill="#8A5A12">
              {referenceLabel}
            </text>
          </g>
        )}
        <path d={line} fill="none" stroke="#154530" strokeWidth="3.5" strokeLinejoin="round" strokeLinecap="round" />
        {points.map((p, i) => {
          const last = i === points.length - 1
          return (
            <g key={i}>
              <circle cx={x(i)} cy={y(p.value)} r={last ? 8 : 6} fill={last ? '#E8A33D' : '#fff'} stroke="#154530" strokeWidth="3" />
              {(i % showEvery === 0 || last) && (
                <>
                  <text x={x(i)} y={y(p.value) - 14} textAnchor="middle" fontSize="14" fontWeight="800" fill="#123B29">
                    {p.value}
                  </text>
                  <text x={x(i)} y={H - pad.b + 24} textAnchor="middle" fontSize="13" fontWeight={last ? 800 : 600} fill={last ? '#123B29' : '#5b6b61'}>
                    {p.label}
                  </text>
                  {p.sublabel && (
                    <text x={x(i)} y={H - pad.b + 42} textAnchor="middle" fontSize="12" fill="#5b6b61">
                      {p.sublabel}
                    </text>
                  )}
                </>
              )}
            </g>
          )
        })}
      </svg>
    </figure>
  )
}
