import { useId } from 'react'

type Props = {
  /** Show wordmark beside the mark */
  withWordmark?: boolean
  wordmark?: string
  className?: string
  size?: number
}

/** 3D beveled PT monogram — Carbon g100 / systems-map hub language. */
export function BrandLogo({
  withWordmark = false,
  wordmark = 'Paresh Tripathy',
  className = '',
  size = 28,
}: Props) {
  const uid = useId().replace(/:/g, '')

  return (
    <span className={`brand-logo${className ? ` ${className}` : ''}`}>
      <svg
        className="brand-logo__mark"
        width={size}
        height={size}
        viewBox="0 0 64 64"
        fill="none"
        aria-hidden="true"
        focusable="false"
      >
        <defs>
          <linearGradient id={`${uid}-shell`} x1="10" y1="6" x2="54" y2="58" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#393939" />
            <stop offset="40%" stopColor="#1C1C1C" />
            <stop offset="100%" stopColor="#080808" />
          </linearGradient>
          <linearGradient id={`${uid}-rim`} x1="12" y1="8" x2="52" y2="56" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#D0E2FF" />
            <stop offset="38%" stopColor="#78A9FF" />
            <stop offset="100%" stopColor="#0F62FE" />
          </linearGradient>
          <linearGradient id={`${uid}-face`} x1="18" y1="14" x2="46" y2="52" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#292929" />
            <stop offset="50%" stopColor="#161616" />
            <stop offset="100%" stopColor="#0B0B0B" />
          </linearGradient>
          <linearGradient id={`${uid}-glyph`} x1="20" y1="16" x2="48" y2="48" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#FFFFFF" />
            <stop offset="48%" stopColor="#A6C8FF" />
            <stop offset="100%" stopColor="#4589FF" />
          </linearGradient>
          <linearGradient id={`${uid}-extrude`} x1="22" y1="20" x2="46" y2="50" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#0F62FE" stopOpacity="0.45" />
            <stop offset="100%" stopColor="#002D9C" stopOpacity="0.95" />
          </linearGradient>
          <radialGradient id={`${uid}-spec`} cx="32%" cy="28%" r="58%">
            <stop offset="0%" stopColor="#FFFFFF" stopOpacity="0.26" />
            <stop offset="45%" stopColor="#78A9FF" stopOpacity="0.08" />
            <stop offset="100%" stopColor="#78A9FF" stopOpacity="0" />
          </radialGradient>
          <filter id={`${uid}-soft`} x="-25%" y="-25%" width="150%" height="150%">
            <feDropShadow dx="0" dy="1.5" stdDeviation="1.6" floodColor="#0F62FE" floodOpacity="0.38" />
          </filter>
        </defs>

        <circle cx="32" cy="32" r="30.75" fill={`url(#${uid}-shell)`} filter={`url(#${uid}-soft)`} />
        <circle cx="32" cy="32" r="28.4" stroke={`url(#${uid}-rim)`} strokeWidth="2.6" />
        <circle cx="32" cy="32" r="26.3" stroke="#050505" strokeWidth="1.15" opacity="0.65" />
        <circle cx="32" cy="32" r="24.8" fill={`url(#${uid}-face)`} />
        <circle cx="32" cy="32" r="24.8" fill={`url(#${uid}-spec)`} />
        <circle cx="32" cy="32" r="23.35" stroke="#A6C8FF" strokeWidth="0.55" opacity="0.2" />

        {/* Extruded depth under PT */}
        <g transform="translate(1.25 1.55)" aria-hidden="true">
          <path
            fill={`url(#${uid}-extrude)`}
            fillRule="evenodd"
            d="M19.5 18.2h10.1c5.35 0 8.7 2.85 8.7 7.35 0 4.45-3.35 7.3-8.7 7.3H23.4V45.8h-3.9V18.2Zm3.9 3.55v7.45h5.95c2.85 0 4.55-1.4 4.55-3.75s-1.7-3.7-4.55-3.7H23.4Z"
          />
          <path
            fill={`url(#${uid}-extrude)`}
            d="M35.2 18.2H48v3.55h-5.35V45.8h-3.9V21.75H35.2V18.2Z"
          />
        </g>

        {/* Primary PT */}
        <path
          fill={`url(#${uid}-glyph)`}
          fillRule="evenodd"
          d="M19.5 18.2h10.1c5.35 0 8.7 2.85 8.7 7.35 0 4.45-3.35 7.3-8.7 7.3H23.4V45.8h-3.9V18.2Zm3.9 3.55v7.45h5.95c2.85 0 4.55-1.4 4.55-3.75s-1.7-3.7-4.55-3.7H23.4Z"
        />
        <path
          fill={`url(#${uid}-glyph)`}
          d="M35.2 18.2H48v3.55h-5.35V45.8h-3.9V21.75H35.2V18.2Z"
        />

        {/* Specular rim highlight */}
        <path
          d="M17.8 16.8c6.2-5.5 16.4-6.8 23.8-3.1"
          stroke="#FFFFFF"
          strokeWidth="1.2"
          strokeLinecap="round"
          opacity="0.38"
        />
      </svg>
      {withWordmark ? <span className="brand-logo__wordmark">{wordmark}</span> : null}
    </span>
  )
}
