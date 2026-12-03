// Small line icons (inline SVG, inherit currentColor).
const P = { fill: 'none', stroke: 'currentColor', strokeWidth: 1.8, strokeLinecap: 'round', strokeLinejoin: 'round' }
const I = ({ children, size = 22 }) => <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">{children}</svg>
export const IconBag = (p) => <I {...p}><path {...P} d="M5 8h14l-1 12H6L5 8z" /><path {...P} d="M9 8V6a3 3 0 0 1 6 0v2" /></I>
export const IconTag = (p) => <I {...p}><path {...P} d="M3 12V4h8l10 10-8 8L3 12z" /><circle {...P} cx="7.5" cy="8.5" r="1.3" /></I>
export const IconChart = (p) => <I {...p}><path {...P} d="M4 20h16M7 16v-5M12 16V8M17 16v-3" /></I>
export const IconSearch = (p) => <I {...p}><circle {...P} cx="11" cy="11" r="6.5" /><path {...P} d="M20 20l-4.2-4.2" /></I>
export const IconPlus = (p) => <I {...p}><path {...P} d="M12 5v14M5 12h14" /></I>
export const IconX = (p) => <I {...p}><path {...P} d="M6 6l12 12M18 6L6 18" /></I>
export const IconBack = (p) => <I {...p}><path {...P} d="M15 5l-7 7 7 7" /></I>
export const IconArrow = (p) => <I {...p}><path {...P} d="M5 12h14M13 6l6 6-6 6" /></I>
export const IconCheck = (p) => <I {...p}><path {...P} d="M5 12.5l4.5 4.5L19 7.5" /></I>
export const IconCard = (p) => <I {...p}><rect {...P} x="3" y="6" width="18" height="12" rx="2" /><path {...P} d="M3 10h18" /></I>
export const IconCartPlus = (p) => <I {...p}><path {...P} d="M3 4h2l2.2 10.5h10.6L20 7H6.4" /><circle {...P} cx="9" cy="19" r="1.4" /><circle {...P} cx="17" cy="19" r="1.4" /><path {...P} d="M13 8.5v4M11 10.5h4" /></I>
export const IconHeart = ({ filled, ...p }) => <I {...p}><path {...P} fill={filled ? 'currentColor' : 'none'} d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z" /></I>
export const IconGear = (p) => <I {...p}><circle {...P} cx="12" cy="12" r="3" /><path {...P} d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M5.6 18.4L7 17M17 7l1.4-1.4" /></I>
export const IconChevron = (p) => <I {...p}><path {...P} d="M9 5l7 7-7 7" /></I>
export const IconCarton = (p) => <I {...p}><path {...P} d="M8 3h8l1 4v14H7V7l1-4z" /><path {...P} d="M7 7h10M10 3l-1 4" /></I>

// Original illustrations (drawn for this app).
export function PiggyBank({ size = 120 }) {
  // Drawn for this app: soft 3D look from radial gradients, a coin dropping in.
  return (
    <svg width={size} height={size} viewBox="0 0 160 160" aria-hidden="true" className="piggy">
      <defs>
        <radialGradient id="pg-body" cx="38%" cy="32%" r="75%">
          <stop offset="0" stopColor="var(--pig-light)" /><stop offset="0.55" stopColor="var(--pig)" /><stop offset="1" stopColor="var(--pig-deep)" />
        </radialGradient>
        <radialGradient id="pg-snout" cx="40%" cy="35%" r="70%">
          <stop offset="0" stopColor="var(--pig-light)" /><stop offset="1" stopColor="var(--pig)" />
        </radialGradient>
        <radialGradient id="pg-coin" cx="35%" cy="30%" r="75%">
          <stop offset="0" stopColor="var(--coin-light)" /><stop offset="0.6" stopColor="var(--coin)" /><stop offset="1" stopColor="var(--coin-deep)" />
        </radialGradient>
      </defs>
      <ellipse cx="80" cy="146" rx="46" ry="7" fill="black" opacity="0.25" />
      <g className="coin">
        <ellipse cx="88" cy="26" rx="15" ry="16" fill="url(#pg-coin)" />
        <ellipse cx="88" cy="26" rx="9.5" ry="10.5" fill="none" stroke="var(--coin-deep)" strokeWidth="2" opacity="0.7" />
        <path d="M85 20 q6 -2 7 3 q1 5 -5 5 q-6 0 -5 5 q1 4 7 3" fill="none" stroke="var(--coin-deep)" strokeWidth="2" strokeLinecap="round" />
      </g>
      <path d="M44 128 q-2 14 8 14 q9 0 9 -12 z M96 130 q-1 12 8 12 q10 0 8 -14 z" fill="var(--pig-deep)" />
      <ellipse cx="78" cy="92" rx="54" ry="44" fill="url(#pg-body)" />
      <path d="M46 58 q-4 -24 14 -26 q6 10 4 22 z" fill="var(--pig)" />
      <path d="M50 55 q-1 -14 8 -16 q3 7 2 14 z" fill="var(--pig-deep)" opacity="0.45" />
      <rect x="72" y="50" width="26" height="6" rx="3" fill="var(--pig-deep)" />
      <ellipse cx="128" cy="94" rx="15" ry="17" fill="url(#pg-snout)" />
      <ellipse cx="125" cy="90" rx="2.6" ry="3.6" fill="var(--pig-deep)" />
      <ellipse cx="132" cy="98" rx="2.6" ry="3.6" fill="var(--pig-deep)" />
      <ellipse cx="108" cy="78" rx="4" ry="5" fill="var(--hero)" />
      <circle cx="109.5" cy="76.5" r="1.4" fill="white" />
      <ellipse cx="58" cy="76" rx="20" ry="10" fill="white" opacity="0.22" transform="rotate(-20 58 76)" />
      <path d="M25 94 q-12 -2 -10 -12 q3 -8 10 -2" fill="none" stroke="var(--pig-deep)" strokeWidth="4" strokeLinecap="round" />
    </svg>
  )
}

export function BagArt({ size = 220 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 220 220" aria-hidden="true">
      <ellipse cx="110" cy="200" rx="62" ry="8" fill="var(--line)" />
      <path d="M80 70 q0 -34 30 -34 q30 0 30 34" fill="none" stroke="var(--green-deep)" strokeWidth="9" strokeLinecap="round" />
      <path d="M52 72 h116 l-8 122 h-100 z" fill="var(--green)" />
      <path d="M52 72 h116 l-2 22 h-112 z" fill="var(--green-deep)" opacity="0.35" />
      <path d="M110 160 s-26 -15 -26 -33 a13 13 0 0 1 26 -6 a13 13 0 0 1 26 6 c0 18 -26 33 -26 33z" fill="var(--card)" />
      <circle cx="40" cy="58" r="15" fill="var(--tomato)" /><path d="M36 44 q4 4 8 0" stroke="var(--green-deep)" strokeWidth="3" fill="none" />
      <rect x="166" y="26" width="20" height="38" rx="6" fill="var(--card)" stroke="var(--line)" strokeWidth="2" transform="rotate(14 176 45)" />
      <rect x="168" y="18" width="14" height="9" rx="3" fill="var(--green)" transform="rotate(14 176 45)" />
      <ellipse cx="184" cy="120" rx="16" ry="24" fill="var(--bread)" transform="rotate(30 184 120)" />
      <circle cx="30" cy="140" r="16" fill="var(--avocado)" /><circle cx="30" cy="142" r="7" fill="var(--bread)" />
      <circle cx="150" cy="22" r="6" fill="var(--green)" />
    </svg>
  )
}
