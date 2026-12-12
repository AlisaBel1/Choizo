// Small line icons (inline SVG, inherit currentColor).
// Decorative UI illustrations (shopping bag and piggy bank) generated with ChatGPT (OpenAI, 2026)
import groceryBag from './assets/grocery-bag.png'
import piggyBank from './assets/piggy-bank.png'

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

export function PiggyBank({ size = 120 }) {
  return (
    <img
      className="piggy"
      src={piggyBank}
      width={size}
      height={size}
      alt=""
    />
  )
}

export function BagArt({ size = 220 }) {
  return (
    <img
      src={groceryBag}
      width={size}
      height={size}
      alt=""
    />
  )
}