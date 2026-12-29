// Keep a single set of lab links, with the server-rendered order as the fallback.
function initDirectory(root) {
  const pick = selector => root.querySelector(selector)
  const all = selector => [...root.querySelectorAll(selector)]
  const en = document.documentElement.lang === 'en'
  const shelf = root.closest('.lecture-series-disclosure')
  const fields = pick('.dq-fields'), dates = pick('.dq-dates')
  const panel = pick('.dq-panel'), status = pick('.dq-status')
  const filters = all('select[data-key]')
  const lessons = all('.dq-dates li').map(node => {
    const key = node.querySelector('[data-area]').dataset.area
    const section = key === 'common' ? pick('.dq-common') : pick('[data-field="' + key + '"] ol')
    const tags = [...node.querySelectorAll('[data-value]')].map(el => el.dataset.value)
    return {node, original:node.parentElement, section, tags}
  })
  for (const a of all('.dq-track a[data-lesson-index]')) {
    const row = lessons[Number(a.dataset.lessonIndex)].node
    const target = row.querySelector('h3 a')
    const number = row.querySelector('h3 span').textContent.trim()
    a.textContent = number + ' · ' + a.textContent
    a.title = target.textContent.trim()
    a.setAttribute('aria-label', a.textContent + ' · ' + a.title)
    const localNotes = row.querySelector('a[href$="/tex/main.pdf"]')
    a.setAttribute('href', (localNotes || target).getAttribute('href'))
  }
  const switcher = document.querySelector('.topbar-links a[hreflang], .lab-nav a[hreflang]')
  const alt = switcher?.getAttribute('href').split('#')[0]
  let view = 'area'

  function draw() {
    const byArea = view === 'area'
    const active = filters.map(f => f.value).filter(Boolean)
    const matches = (item, values) => values.every(v => item.tags.includes(v))
    let count = 0
    for (const item of lessons) {
      const parent = byArea ? item.section : item.original
      if (item.node.parentElement !== parent) parent.append(item.node)
      item.node.hidden = !matches(item, active)
      if (!item.node.hidden) count++
    }
    fields.hidden = !byArea
    dates.hidden = byArea
    for (const group of (byArea ? fields : dates).querySelectorAll('details')) {
      const size = group.querySelectorAll('li:not([hidden])').length
      group.hidden = size === 0
      group.open = active.length > 0 || (!shelf && !byArea && group === dates.firstElementChild)
      if (byArea) group.querySelector('.dq-num').textContent = size
    }
    for (const select of filters) {
      const other = filters.filter(s => s !== select && s.value).map(s => s.value)
      for (const opt of select.options) {
        if (!opt.value) continue
        const n = lessons.filter(it => matches(it, [...other, opt.value])).length
        opt.disabled = !n
        opt.textContent = opt.textContent.replace(/\(\d+\)$/, '(' + n + ')')
      }
    }
    for (const button of all('[data-view]')) button.setAttribute('aria-pressed', button.dataset.view === view)
    for (const tag of all('button[data-value]')) tag.setAttribute('aria-pressed',active.includes(tag.dataset.value))
    const hint = pick('.dq-hint')
    hint.textContent = all('[data-hint]').find(el => active.includes(el.dataset.value))?.dataset.hint || ''
    hint.hidden = !hint.textContent
    status.textContent = active.length
      ? (en ? count + ' of ' + lessons.length + ' lessons' : '전체 ' + lessons.length + '강 중 ' + count + '강')
      : (en ? lessons.length + ' lessons' : '총 ' + lessons.length + '강')
    if (!active.length && byArea && pick('.dq-common li')) {
      status.textContent += en ? ' · Includes one shared technique' : ' · 공통 기초 1강 포함'
    }
    pick('.dq-reset').disabled = !active.length
  }
  function change() {
    draw()
    const params = new URLSearchParams()
    if (view === 'date') params.set('view', view)
    for (const filter of filters) if (filter.value) params.set(filter.dataset.key, filter.value)
    const fragment = params.size ? '#dqe/' + params : (shelf ? '#dqe/all' : '#dqe')
    if (switcher) switcher.setAttribute('href', alt + fragment)
    try { history.replaceState(history.state, '', fragment) } catch { /* local-file restrictions */ }
  }
  function restore() {
    const hash = location.hash
    const link = lessons.find(it => '#' + it.node.id === hash)
    const part = [...dates.children].find(g => '#' + g.id === hash)
    const params = new URLSearchParams(hash.startsWith('#dqe/') ? hash.slice(5) : '')
    if (shelf && (link || part || hash === '#dqe' || hash.startsWith('#dqe/'))) shelf.open = true
    view = part || (shelf && link) || params.get('view') === 'date' ? 'date' : 'area'
    const chosen = []
    for (const f of filters) {
      const v = params.get(f.dataset.key)
      f.value = ''
      if (v && [...f.options].some(o => o.value === v)
          && lessons.some(it => [...chosen, v].every(t => it.tags.includes(t)))) {
        f.value = v
        chosen.push(v)
      }
    }
    draw()
    const field = all('[data-field]').find(el => el.dataset.field === params.get('field'))
    if (field) field.open = true
    const target = link?.node || part
    if (target) {
      const group = target.closest('details')
      if (group) group.open = true
      target.scrollIntoView({block:'start'})
    }
    if (switcher && !hash.startsWith('#dqe/')) switcher.setAttribute('href', alt + (hash === '#dqe' || target ? hash : ''))
    if (hash.startsWith('#dqe/')) {
      if (switcher) switcher.setAttribute('href', alt + hash)
      const focus = field?.querySelector('summary') || pick('[data-view="' + view + '"]')
      focus.focus({preventScroll:true})
      const destination = field || panel
      destination.scrollIntoView({block:'start'})
    }
  }
  for (const span of all('.dq-tags span[data-value]')) {
    const button = document.createElement('button')
    button.type = 'button'
    button.dataset.filter = span.dataset.filter
    button.dataset.value = span.dataset.value
    button.textContent = span.textContent
    button.title = span.title + (en ? ' · Find related lessons' : ' · 관련 강의 모아 보기')
    span.replaceWith(button)
  }
  for (const f of filters) f.addEventListener('change', change)
  root.addEventListener('click', event => {
    const button = event.target.closest('button')
    if (!button) return
    if (button.dataset.view) view = button.dataset.view
    else {
      const value = button.dataset.value || ''
      const reset = button.getAttribute('aria-pressed') === 'true' && filters.filter(f => f.value).length === 1
      for (const f of filters) f.value = !reset && f.dataset.key === button.dataset.filter ? value : ''
    }
    change()
    if (button.closest('li')) {
      filters.find(f => f.dataset.key === button.dataset.filter).focus({preventScroll:true})
      panel.scrollIntoView({block:'start'})
    }
  })
  panel.hidden = false
  restore()
  window.addEventListener('hashchange', restore)
}
