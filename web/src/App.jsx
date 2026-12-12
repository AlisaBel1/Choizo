import introGroceries from './assets/intro-groceries.png'

import { useCallback, useEffect, useMemo, useState } from 'react'
import { decide, getBasket, getHealth, getProducts, getReview } from './api'
import {
  IconArrow, IconBack, IconBag, IconCard, IconCarton, IconChart, IconCheck, IconChevron, IconGear,
  IconCartPlus, IconHeart, IconPlus, IconSearch, IconX, PiggyBank,
} from './icons'

const SHOPS = ['Barbora', 'Rimi']
const CARD_NAMES = { Barbora: 'AČIŪ card', Rimi: 'Mano Rimi card' }
const eur = (n) => '€' + n.toFixed(2)
const day = (iso) => new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })
const time = (iso) => new Date(iso).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })
const pct = (a, b) => Math.round((1 - a / b) * 100)

/* ---------- state ---------- */
function useStored(key, initial) {
  const [v, setV] = useState(() => { try { const s = localStorage.getItem(key); return s ? JSON.parse(s) : initial } catch { return initial } })
  useEffect(() => { try { localStorage.setItem(key, JSON.stringify(v)) } catch { /* private mode */ } }, [key, v])
  return [v, setV]
}

// Route in the URL hash: #list, #prices, #product/12, #cards, #results, #settings
function useRoute() {
  const read = () => { const [name, id] = window.location.hash.slice(1).split('/'); return { name: name || 'list', id: id && Number(id) } }
  const [r, setR] = useState(read)
  useEffect(() => { const f = () => { setR(read()); window.scrollTo(0, 0) }; window.addEventListener('hashchange', f); return () => window.removeEventListener('hashchange', f) }, [])
  return [r, (name, id) => { window.location.hash = id ? `${name}/${id}` : name }]
}

function useProducts(q = '') {
  const [state, setState] = useState({ status: 'loading' })
  const load = useCallback(() => {
    setState((s) => (s.status === 'ok' ? s : { status: 'loading' }))
    getProducts(q).then((items) => setState({ status: 'ok', items })).catch((error) => setState({ status: 'error', error }))
  }, [q])
  useEffect(() => { const t = setTimeout(load, q ? 200 : 0); return () => clearTimeout(t) }, [load, q])
  return [state, load]
}

/* ---------- parts ---------- */
// Shop logo: put the official file in public/logos/<shop>.png; until then the initial is shown.
function Shop({ name, size = 'md' }) {
  const [ok, setOk] = useState(true)
  return (
    <span className={`shop-badge ${size} shop-${name.toLowerCase()}`} aria-hidden="true">
      {ok ? <img src={`/logos/${name.toLowerCase()}.png`} alt="" onError={() => setOk(false)} /> : name[0]}
    </span>
  )
}

function Thumb({ src, size = 40 }) {
  const [ok, setOk] = useState(Boolean(src))
  // the list can render before the products arrive: show the photo once its URL is known
  useEffect(() => { setOk(Boolean(src)) }, [src])
  return (
    <span className="thumb" style={{ width: size, height: size }} aria-hidden="true">
      {ok ? <img src={src} alt="" loading="lazy" referrerPolicy="no-referrer" onError={() => setOk(false)} /> : <IconCarton size={size * 0.55} />}
    </span>
  )
}

function Problem({ error, onRetry }) {
  return (
    <div className="card problem" role="alert">
      <h2>Prices did not load</h2>
      <p>{error.message}</p>
      {error.hint && <p className="muted small">{error.hint}</p>}
      <button className="btn" onClick={onRetry}>Try again</button>
    </div>
  )
}

const Skeleton = ({ rows = 4 }) => (
  <div className="card rows" aria-busy="true" aria-label="Loading">
    {Array.from({ length: rows }, (_, i) => <div className="row skel" key={i}><span /><span /></div>)}
  </div>
)

const Switch = ({ on }) => <span className={'switch' + (on ? ' on' : '')}><span /></span>

/* ---------- onboarding ---------- */

function Intro({ onStart }) {
  return (
    <section className="intro" lang="lt">
      <img className="intro-picture" src={introGroceries} alt="" />

      <h1>Smarter shopping decisions, greater savings</h1>
      <p>We are comparing the prices of plant-based drinks at Barbora and Rimi.</p>

      <button className="btn big" onClick={onStart}>
        Start
      </button>
    </section>
  )
}

/* ---------- list ---------- */
function ListBanner({ list, cards, go }) {
  const [b, setB] = useState(null)
  useEffect(() => {
    if (!list.ids.length) return setB(null)
    getBasket(list.ids, cards).then(setB).catch(() => setB(null))
  }, [list.ids, cards])
  if (!b) return (
    <div className="banner">
      <div><p className="banner-label">Barbora or Rimi?</p><p className="banner-text">Add drinks and see where your list costs less.</p></div>
      <PiggyBank size={92} />
    </div>
  )
  const done = Object.entries(b.totals).filter(([, t]) => t.complete).map(([s, t]) => ({ s, t: t.total_with_promotions })).sort((x, y) => x.t - y.t)
  return (
    <button className="banner" onClick={() => go('results')}>
      <div>
        <p className="banner-label">{done.length ? `Cheapest at ${done[0].s}` : 'Not all in one shop'}</p>
        <p className="banner-figure">{done.length ? eur(done[0].t) : eur(b.split.total)}</p>
        <p className="banner-text">{done.length > 1 && done[1].t - done[0].t > 0.004 ? `${eur(done[1].t - done[0].t)} less than ${done[1].s}` : `${list.ids.length} items on your list`}</p>
      </div>
      <PiggyBank size={96} />
    </button>
  )
}

function ListScreen({ list, go, cards }) {
  const [q, setQ] = useState('')
  const [all] = useProducts()
  const [found] = useProducts(q)
  const byId = useMemo(() => Object.fromEntries((all.items || []).map((p) => [p.id, p])), [all.items])
  const suggestions = q && found.status === 'ok' ? found.items.filter((p) => !list.ids.includes(p.id)).slice(0, 5) : []

  return (
    <>
      <h1>My shopping list</h1>
      <ListBanner list={list} cards={cards} go={go} />
      <div className="card add-box">
        <label className="field">
          <IconPlus size={20} />
          <span className="visually-hidden">Add a product</span>
          <input type="search" placeholder="Add a product, e.g. avižų or ALPRO" value={q} onChange={(e) => setQ(e.target.value)} />
        </label>
        {suggestions.length > 0 && (
          <ul className="suggest">
            {suggestions.map((p) => (
              <li key={p.id}><button onClick={() => { list.add(p.id); setQ('') }}>
                <Thumb src={p.image} size={32} />
                <span className="grow">{p.name}</span>
                <span className="muted small">from {eur(Math.min(...p.offers.map((o) => o.best_price)))}</span>
              </button></li>
            ))}
          </ul>
        )}
        {q && found.status === 'ok' && suggestions.length === 0 && <p className="muted small pad">Nothing new matches “{q}”.</p>}
      </div>

      {all.status === 'error' && <Problem error={all.error} onRetry={() => window.location.reload()} />}

      {list.ids.length === 0 ? (
        <div className="empty">
          <p>Your list is empty.</p>
          <p className="muted small">Type a drink above, or browse all prices.</p>
        </div>
      ) : (
        <ul className="card rows">
          {list.ids.map((id) => {
            const done = list.done.includes(id), p = byId[id]
            return (
              <li key={id} className={'row item' + (done ? ' done' : '')}>
                <button className={'check' + (done ? ' on' : '')} role="checkbox" aria-checked={done} onClick={() => list.tick(id)}
                        aria-label={`Bought ${p?.name ?? ''}`}>{done && <IconCheck size={14} />}</button>
                <Thumb src={p?.image} size={32} />
                <button className="item-name" onClick={() => go('product', id)}>{p?.name ?? 'Loading…'}</button>
                <button className="icon-btn" onClick={() => list.remove(id)} aria-label={`Remove ${p?.name ?? 'item'}`}><IconX size={16} /></button>
              </li>
            )
          })}
        </ul>
      )}
      <button className="link-row card" onClick={() => go('prices')}><IconSearch size={18} /><span>Browse all prices</span><IconChevron size={18} /></button>
      {list.ids.length > 0 && (
        <button className="btn big" onClick={() => go('results')}>
          Compare {list.ids.length} {list.ids.length === 1 ? 'item' : 'items'} <IconArrow size={20} />
        </button>
      )}
    </>
  )
}

/* ---------- prices ---------- */
// Add to the list straight from a product row, without opening the product.
function QuickAdd({ id, name, list }) {
  const inList = list.ids.includes(id)
  return (
    <button className={'quick-add' + (inList ? ' on' : '')} aria-pressed={inList}
            aria-label={inList ? `Remove ${name} from list` : `Add ${name} to list`}
            onClick={() => (inList ? list.remove(id) : list.add(id))}>
      {inList ? <IconCheck size={20} /> : <IconCartPlus size={22} />}
    </button>
  )
}

const FILTERS = [
  ['all', 'All'],
  ['both', 'In both shops'],
  ['Barbora', 'Only Barbora'],
  ['Rimi', 'Only Rimi'],
]
const SORTS = [
  ['saving', 'Biggest saving'],
  ['cheap', 'Cheapest first'],
  ['name', 'A to Z'],
]
const lowest = (p) => Math.min(...p.offers.map((o) => o.best_price))
const gap = (p) => (p.offers_count > 1 ? Math.max(...p.offers.map((o) => o.best_price)) - lowest(p) : -1)
const fitsFilter = (p, f) =>
  f === 'all' || (f === 'both' ? p.offers_count > 1 : p.offers_count === 1 && p.offers[0].shop === f)

function PricesScreen({ go, health, favs, list }) {
  const [q, setQ] = useState('')
  const [filter, setFilter] = useStored('priceFilter', 'all')
  const [sort, setSort] = useStored('priceSort', 'saving')
  const [state, retry] = useProducts(q)
  const all = state.items || []
  const counts = Object.fromEntries(FILTERS.map(([k]) => [k, all.filter((p) => fitsFilter(p, k)).length]))
  const cmp = {
    saving: (a, b) => gap(b) - gap(a) || lowest(a) - lowest(b),
    cheap: (a, b) => lowest(a) - lowest(b),
    name: (a, b) => a.name.localeCompare(b.name, 'lt'),
  }[sort]
  const items = all.filter((p) => fitsFilter(p, filter)).sort((a, b) => (favs.includes(b.id) - favs.includes(a.id)) || cmp(a, b))

  return (
    <>
      <button className="back" onClick={() => go('list')}><IconBack size={20} /> List</button>
      <h1>All prices</h1>
      {health?.last_update && <p className="muted small lede">{health.products} plant-based drinks, updated {day(health.last_update)}</p>}
      <label className="field search-card">
        <IconSearch size={20} />
        <span className="visually-hidden">Search</span>
        <input type="search" placeholder="Search: avižų, ALPRO, barista" value={q} onChange={(e) => setQ(e.target.value)} />
      </label>

      <div className="filters" role="group" aria-label="Show">
        {FILTERS.map(([k, label]) => (
          <button key={k} className="chip-btn" aria-pressed={filter === k} onClick={() => setFilter(k)}>
            {label}<span className="n">{counts[k] ?? 0}</span>
          </button>
        ))}
      </div>
      <label className="sort">
        <span className="muted small">Sort</span>
        <select value={sort} onChange={(e) => setSort(e.target.value)}>
          {SORTS.map(([k, label]) => <option key={k} value={k}>{label}</option>)}
        </select>
      </label>

      {state.status === 'loading' && <Skeleton />}
      {state.status === 'error' && <Problem error={state.error} onRetry={retry} />}
      {state.status === 'ok' && items.length === 0 && (
        <div className="empty">
          <p>{q ? `Nothing matches “${q}”.` : all.length ? 'Nothing in this group.' : 'No prices collected yet.'}</p>
          {filter !== 'all' && all.length > 0 && <button className="btn ghost" onClick={() => setFilter('all')}>Show all</button>}
          {!q && !all.length && <p className="muted small">Run ./start.sh --refresh in backend.</p>}
        </div>
      )}
      {state.status === 'ok' && items.length > 0 && (
        <ul className="rows">
          {items.map((p) => {
            const best = lowest(p), worst = Math.max(...p.offers.map((o) => o.best_price))
            return (
              <li key={p.id} className="product-li">
                <button className="row product-row" onClick={() => go('product', p.id)}>
                  <Thumb src={p.image} size={48} />
                  <span className="pr-main">
                    <span className="pr-name">{favs.includes(p.id) && <IconHeart filled size={14} />} {p.name}</span>
                    <span className="shop-prices">
                      {[...p.offers].sort((x, y) => x.best_price - y.best_price).map((o) => (
                        <span key={o.shop} className={'sp' + (p.offers_count > 1 && o.best_price === best ? ' low' : '')}>
                          <Shop name={o.shop} size="xs" />{eur(o.best_price)}
                        </span>
                      ))}
                      {p.offers_count < 2 && <span className="muted small">only here</span>}
                      {worst > best && <span className="save">−{eur(worst - best)}</span>}
                    </span>
                  </span>
                </button>
                <QuickAdd id={p.id} name={p.name} list={list} />
              </li>
            )
          })}
        </ul>
      )}
    </>
  )
}

/* ---------- product ---------- */
function ProductScreen({ id, list, go, favs, toggleFav }) {
  const [state, retry] = useProducts()
  const p = state.items?.find((x) => x.id === id)
  if (state.status === 'loading') return <Skeleton rows={3} />
  if (state.status === 'error') return <Problem error={state.error} onRetry={retry} />
  if (!p) return <div className="empty"><p>This product is no longer in the catalogue.</p><button className="btn ghost" onClick={() => go('prices')}>Back to prices</button></div>
  const inList = list.ids.includes(p.id), fav = favs.includes(p.id)
  const offers = [...p.offers].sort((a, b) => a.best_price - b.best_price)
  const updated = p.offers.map((o) => o.last_updated).sort().pop()
  return (
    <>
      <div className="top-bar">
        <button className="back" onClick={() => history.back()}><IconBack size={20} /> Back</button>
        <button className={'icon-btn heart' + (fav ? ' on' : '')} onClick={() => toggleFav(p.id)} aria-pressed={fav} aria-label="Favourite"><IconHeart filled={fav} /></button>
      </div>
      <div className="product-head">
        <Thumb src={p.image} size={112} />
        <div>
          {p.brand && <p className="brand">{p.brand}</p>}
          <h1>{p.name}</h1>
          {p.package && <p className="muted">{p.package}</p>}
        </div>
      </div>
      <h2 className="section-title">Prices in shops</h2>
      <ul className="card rows">
        {offers.map((o, i) => (
          <li key={o.shop} className="row offer">
            <Shop name={o.shop} />
            <span className="of-main">
              <span className="of-shop">{o.shop}</span>
              {o.promo_price != null && (
                <span className="chip red">−{pct(o.promo_price, o.price)}%{o.loyalty_card_required ? ` with ${CARD_NAMES[o.shop] ?? 'card'}` : ''}</span>
              )}
            </span>
            <span className="of-side">
              <span className={'price' + (i === 0 && offers.length > 1 ? ' green' : '')}>{eur(o.best_price)}</span>
              <span className="muted small">{o.unit_price != null ? `${eur(o.unit_price)} / ${o.unit}` : ''}</span>
            </span>
          </li>
        ))}
      </ul>
      <p className="muted small lede">Price updated {day(updated)}, {time(updated)}.{p.offers_count < 2 && ' Not found at the other shop yet.'}</p>
      <button className={'btn big' + (inList ? ' ghost' : '')} onClick={() => (inList ? list.remove(p.id) : list.add(p.id))}>
        {inList ? 'Remove from list' : 'Add to list'}
      </button>
    </>
  )
}

/* ---------- loyalty cards ---------- */
function CardsScreen({ cards, setCards, list }) {
  const [res, setRes] = useState(null)
  useEffect(() => {
    if (!list.ids.length) return setRes(null)
    Promise.all([getBasket(list.ids, SHOPS), getBasket(list.ids, [])])
      .then(([w, wo]) => setRes({ w, wo })).catch(() => setRes(null))
  }, [list.ids])
  const toggle = (s) => setCards((c) => (c.includes(s) ? c.filter((x) => x !== s) : [...c, s]))
  const extra = res && SHOPS.reduce((m, s) => {
    const a = res.w.totals[s], b = res.wo.totals[s]
    return { ...m, [s]: a && b ? b.total_with_promotions - a.total_with_promotions : 0 }
  }, {})
  const active = extra ? cards.reduce((sum, s) => sum + (extra[s] || 0), 0) : 0

  return (
    <>
      <h1>Loyalty cards</h1>
      <p className="muted lede">Choose the cards you have. Card prices are used only for those shops.</p>
      <ul className="cards">
        {SHOPS.map((s) => {
          const on = cards.includes(s)
          return (
            <li key={s}>
              <button className="card loyalty" role="switch" aria-checked={on} onClick={() => toggle(s)}>
                <Shop name={s} size="lg" />
                <span className="grow">
                  <span className="of-shop">{CARD_NAMES[s]}</span>
                  <span className="muted small">{extra ? (extra[s] > 0.004 ? `Saves ${eur(extra[s])} on your list` : 'No card prices on your list') : s}</span>
                </span>
                <Switch on={on} />
              </button>
            </li>
          )
        })}
      </ul>
      {extra && (
        <div className="note-box">
          <IconHeart filled size={18} />
          <span>{active > 0.004 ? <>With your active cards you save <b>{eur(active)}</b> more on this list.</> : 'Your active cards change nothing on this list right now.'}</span>
        </div>
      )}
      {!list.ids.length && <p className="muted small">Add drinks to your list to see what each card saves.</p>}
    </>
  )
}

/* ---------- results ---------- */
function ResultsScreen({ list, go, cards }) {
  const [state, setState] = useState({ status: 'loading' })
  const [products] = useProducts()
  const [tab, setTab] = useState(null)
  const load = useCallback(() => {
    if (!list.ids.length) return
    setState({ status: 'loading' })
    getBasket(list.ids, cards).then((b) => setState({ status: 'ok', b })).catch((error) => setState({ status: 'error', error }))
  }, [list.ids, cards])
  useEffect(() => { load() }, [load])

  if (!list.ids.length) return (
    <div className="empty"><h1>Results</h1><p>Add drinks to your list to see where it is cheaper.</p>
      <button className="btn" onClick={() => go('list')}>Go to my list</button></div>
  )
  if (state.status === 'loading') return <Skeleton rows={3} />
  if (state.status === 'error') return <Problem error={state.error} onRetry={load} />

  const b = state.b, n = list.ids.length
  const shops = Object.entries(b.totals).map(([shop, t]) => ({ shop, total: t.total_with_promotions, ...t })).sort((x, y) => x.total - y.total)
  const complete = shops.filter((s) => s.complete)
  const best = complete[0], worst = complete[complete.length - 1]
  // the two shops cost the same (to the cent) -> no single shop is cheaper
  const tie = complete.length >= 2 && worst.total - best.total < 0.005
  const saving = best && worst && !tie ? worst.total - best.total : 0
  const split = b.split
  const splitBetter = split.complete && split.shops.length > 1 && best && split.total < best.total - 0.004
  const byId = Object.fromEntries((products.items || []).map((p) => [p.id, p]))
  const view = tab || best?.shop || shops[0]?.shop
  const viewShop = b.totals[view]

  return (
    <>
      <section className="hero">
        <div className="hero-text">
          {complete.length >= 2 && !tie && <><p className="hero-label">You save today</p><p className="hero-figure">{eur(saving)}</p><span className="hero-chip">compared with {worst.shop}</span></>}
          {tie && splitBetter && <><p className="hero-label">Split your list and save</p><p className="hero-figure">{eur(best.total - split.total)}</p><span className="hero-chip">buying in {split.shops.join(' + ')}</span></>}
          {tie && !splitBetter && <><p className="hero-label">Same price in both shops</p><p className="hero-figure">{eur(best.total)}</p><span className="hero-chip">for all {n} items</span></>}
          {complete.length === 1 && <><p className="hero-label">Only {best.shop} has everything</p><p className="hero-figure">{eur(best.total)}</p><span className="hero-chip">for all {n} items</span></>}
          {complete.length === 0 && <><p className="hero-label">No shop has every item</p><p className="hero-note">See what each shop is missing below.</p></>}
        </div>
        <PiggyBank size={118} />
      </section>

      <div className="sheet">
        <button className="link-row card" onClick={() => go('cards')}>
          <IconCard size={18} /><span>{cards.length ? `Card prices: ${cards.map((c) => CARD_NAMES[c]).join(', ')}` : 'Card prices off'}</span><IconChevron size={18} />
        </button>

        {best && (
          <>
            <h2 className="section-title green-t">{tie ? 'One shop' : 'Best choice'}</h2>
            <div className="card best-card">
              <div className="bc-top"><Shop name={best.shop} size="lg" /><span className="bc-shop">{best.shop}</span><span className="chip green">{tie ? 'Same price' : 'Cheapest'}</span></div>
              <p className="bc-total">{eur(best.total)}</p>
              <p className="muted small">Total for {n} {n === 1 ? 'item' : 'items'}</p>
            </div>
          </>
        )}
        {splitBetter && (
          <div className="card second">
            <p className="muted small">{tie ? 'Cheaper option' : 'Second option'}</p>
            <div className="second-row"><span className="of-shop">{split.shops.join(' + ')}</span><span className="price">{eur(split.total)}</span></div>
            <p className="small green-t">Saves {eur(best.total - split.total)}{tie ? '' : ' more'}, but needs {split.shops.length} shops</p>
          </div>
        )}

        <h2 className="section-title">Price overview</h2>
        <div className="grid2">
          {shops.map((s) => (
            <div key={s.shop} className={'card mini' + (best && !tie && s.shop === best.shop ? ' win' : '')}>
              <div className="mini-top"><Shop name={s.shop} size="sm" /><span>{s.shop}</span></div>
              <p className={'mini-total' + (s.complete ? '' : ' partial')}>{eur(s.total)}</p>
              {!s.complete && <p className="small warn">{n - s.missing_items.length} of {n} items</p>}
            </div>
          ))}
        </div>

        <h2 className="section-title">Price comparison</h2>
        <div className="shop-tabs" role="tablist">
          {shops.map((s) => (
            <button key={s.shop} role="tab" aria-selected={view === s.shop} onClick={() => setTab(s.shop)}>
              <Shop name={s.shop} size="sm" /><span>{eur(s.total)}</span>
            </button>
          ))}
        </div>
        <ul className="card rows">
          {list.ids.map((id) => {
            const p = byId[id]; if (!p) return null
            const it = viewShop?.items.find((x) => x.product_id === id)
            const others = Object.entries(b.totals).filter(([s]) => s !== view)
              .map(([, t]) => t.items.find((x) => x.product_id === id)?.price).filter((x) => x != null)
            const maxOther = others.length ? Math.max(...others) : null
            return (
              <li key={id} className="row line">
                <Thumb src={p.image} size={36} />
                <span className="pr-main"><span className="pr-name">{p.name}</span>
                  {it && <span className="muted small">{it.card_price ? `card price, regular ${eur(it.regular_price)}` : p.package}</span>}
                  {!it && <span className="small warn">Not sold at {view}</span>}</span>
                <span className="pr-side">
                  {it && <span className="price">{eur(it.price)}</span>}
                  {it && maxOther && maxOther > it.price + 0.004 && <span className="chip green">−{pct(it.price, maxOther)}%</span>}
                </span>
              </li>
            )
          })}
        </ul>
      </div>
    </>
  )
}

/* ---------- review uncertain matches ---------- */
function ReviewScreen({ go }) {
  const [state, setState] = useState({ status: 'loading' })
  const load = useCallback(() => {
    getReview().then((items) => setState({ status: 'ok', items })).catch((error) => setState({ status: 'error', error }))
  }, [])
  useEffect(() => { load() }, [load])
  const answer = (id, d) => decide(id, d).then(load).catch((error) => setState({ status: 'error', error }))

  return (
    <>
      <button className="back" onClick={() => go('settings')}><IconBack size={20} /> Settings</button>
      <h1>Check matches</h1>
      <p className="muted lede">The system was not sure these are the same product. Your answer is saved and kept when prices are collected again.</p>
      {state.status === 'loading' && <Skeleton rows={2} />}
      {state.status === 'error' && <Problem error={state.error} onRetry={load} />}
      {state.status === 'ok' && state.items.length === 0 && <div className="empty"><p>Nothing to check.</p><p className="muted small">Every pair was decided automatically.</p></div>}
      {state.status === 'ok' && state.items.map((r) => (
        <div key={r.id} className="card pair">
          <div className="pair-sides">
            {[r.a, r.b].map((s, i) => (
              <div key={i} className="pair-side">
                <Thumb src={s.image} size={88} />
                <span className="pair-shop"><Shop name={s.shop} size="xs" />{s.shop}</span>
                <span className="small">{s.name}</span>
              </div>
            ))}
          </div>
          <p className="muted small">{r.reason}</p>
          <div className="pair-actions">
            <button className="btn ghost" onClick={() => answer(r.id, 'reject')}>Different</button>
            <button className="btn" onClick={() => answer(r.id, 'link')}>Same product</button>
          </div>
        </div>
      ))}
    </>
  )
}

/* ---------- settings ---------- */
function SettingsScreen({ health, list, showIntro, go }) {
  const [pending, setPending] = useState(null)
  useEffect(() => { getReview().then((r) => setPending(r.length)).catch(() => {}) }, [])
  return (
    <>
      <h1>Settings</h1>
      <ul className="card rows">
        <li className="row set"><span className="grow">Language</span><span className="muted">English</span></li>
        <li className="row set"><span className="grow">Currency</span><span className="muted">EUR €</span></li>
        <li><button className="row set" onClick={() => go('cards')}><span className="grow">Loyalty cards</span><IconChevron size={18} /></button></li>
      </ul>
      <h2 className="section-title">Data</h2>
      <ul className="card rows">
        <li className="row set"><span className="grow">Shops</span><span className="muted">Barbora, Rimi</span></li>
        <li className="row set"><span className="grow">Products</span><span className="muted">{health ? health.products : '—'}</span></li>
        <li><button className="row set" onClick={() => go('review')}><span className="grow">Check matches</span>
          {pending > 0 && <span className="chip green">{pending}</span>}<IconChevron size={18} /></button></li>
        <li className="row set"><span className="grow">Last update</span><span className="muted">{health?.last_update ? `${day(health.last_update)}, ${time(health.last_update)}` : '—'}</span></li>
      </ul>
      <h2 className="section-title">App</h2>
      <ul className="card rows">
        <li><button className="row set" onClick={showIntro}><span className="grow">Show the intro again</span><IconChevron size={18} /></button></li>
        <li><button className="row set danger" onClick={list.clear} disabled={!list.ids.length}><span className="grow">Clear shopping list</span></button></li>
      </ul>
      <p className="muted small lede about">Term paper prototype, Vytautas Magnus University, 2026. Prices are collected once a day from the shops’ public websites.</p>
    </>
  )
}

/* ---------- shell ---------- */
export default function App() {
  const [route, go] = useRoute()
  const [ids, setIds] = useStored('list', [])
  const [done, setDone] = useStored('done', [])
  const [cards, setCards] = useStored('cardShops', SHOPS)
  const [favs, setFavs] = useStored('favs', [])
  const [seen, setSeen] = useStored('introSeen', false)
  const [health, setHealth] = useState(null)
  useEffect(() => { getHealth().then(setHealth).catch(() => {}) }, [])

  const list = {
    ids, done,
    add: (id) => setIds((l) => (l.includes(id) ? l : [...l, id])),
    remove: (id) => { setIds((l) => l.filter((x) => x !== id)); setDone((d) => d.filter((x) => x !== id)) },
    tick: (id) => setDone((d) => (d.includes(id) ? d.filter((x) => x !== id) : [...d, id])),
    clear: () => { setIds([]); setDone([]) },
  }
  const toggleFav = (id) => setFavs((f) => (f.includes(id) ? f.filter((x) => x !== id) : [...f, id]))

  if (!seen) return <div className="app"><Intro onStart={() => { setSeen(true); go('list') }} /></div>

  const tabs = [['list', 'List', IconBag], ['cards', 'Cards', IconCard], ['results', 'Results', IconChart], ['settings', 'Settings', IconGear]]
  const active = ['prices', 'product'].includes(route.name) ? 'list' : route.name === 'review' ? 'settings' : route.name

  return (
    <div className={'app' + (route.name === 'results' && ids.length ? ' dark-top' : '')}>
      <main>
        {route.name === 'list' && <ListScreen list={list} go={go} cards={cards} />}
        {route.name === 'prices' && <PricesScreen go={go} health={health} favs={favs} list={list} />}
        {route.name === 'product' && <ProductScreen id={route.id} list={list} go={go} favs={favs} toggleFav={toggleFav} />}
        {route.name === 'cards' && <CardsScreen cards={cards} setCards={setCards} list={list} />}
        {route.name === 'results' && <ResultsScreen list={list} go={go} cards={cards} />}
        {route.name === 'review' && <ReviewScreen go={go} />}
        {route.name === 'settings' && <SettingsScreen health={health} list={list} go={go} showIntro={() => setSeen(false)} />}
      </main>
      <nav className="tabs" aria-label="Sections">
        {tabs.map(([k, label, Icon]) => (
          <button key={k} aria-current={active === k ? 'page' : undefined} onClick={() => go(k)}>
            <Icon size={22} /><span>{label}</span>
            {k === 'list' && ids.length > 0 && <span className="count">{ids.length}</span>}
          </button>
        ))}
      </nav>
    </div>
  )
}
