// Date links work without the optional field directory, including on a cold visit.
;(() => {
  const script = document.currentScript
  const shelf = script.closest('.lecture-series-disclosure')
  const launch = shelf.querySelector('.dq-launch')
  const dates = shelf.querySelector('.dq-dates')
  const switcher = document.querySelector('.topbar-links a[hreflang]')
  const alt = switcher?.getAttribute('href').split('#')[0]
  const translate = hash => { if (switcher) switcher.setAttribute('href', alt + hash) }
  let loading = false
  launch.hidden = false

  function visit() {
    const hash = location.hash
    const target = document.getElementById(hash.slice(1))
    const byField = hash.startsWith('#dqe/')
    if (!byField && hash !== '#dqe' && !dates.contains(target)) {
      translate('')
      return
    }
    shelf.open = true
    translate(hash)
    if (hash === '#dqe/topics') {
      launch.open = true
    } else if (byField) {
      if (loading) return
      loading = true
      import(script.dataset.fields).then(() => window.removeEventListener('hashchange', visit))
        .catch(() => {
          loading = false
          launch.open = true
          launch.querySelector('p').hidden = false
        })
    } else if (dates.contains(target)) {
      target.closest('details').open = true
      target.scrollIntoView({block:'start'})
    }
  }
  // Follow manual disclosure changes without adding a history entry on each tap.
  shelf.addEventListener('toggle', event => {
    const group = event.target
    if (!shelf.open) return translate('')
    const directory = shelf.querySelector('.dq-panel')
    if (directory && shelf.querySelector('select[data-key] option:checked:not([value=""])')) {
      return translate(location.hash)
    }
    const active = group.open && group !== shelf ? group : shelf.querySelector('.dq-dates:not([hidden]) details[open], .dq-fields:not([hidden]) details[open]')
    if (active === launch) return translate('#dqe/topics')
    if (active?.id) {
      const target = document.getElementById(location.hash.slice(1))
      return translate(active.contains(target) ? location.hash : '#' + active.id)
    }
    if (active?.dataset.field) return translate('#dqe/field=' + active.dataset.field)
    if (directory && !dates.hidden) return translate('#dqe/view=date')
    translate(directory ? '#dqe/all' : '#dqe')
  }, true)
  window.addEventListener('hashchange', visit)
  visit()
})()
