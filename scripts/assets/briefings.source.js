(() => {
  'use strict';

  const source = document.getElementById('briefing-data');
  if (!source) return;
  let data;
  try { data = JSON.parse(source.textContent); } catch (_) { return; }
  const pairedCalendar = data.format === 'briefing-calendar-v2';
  const deferred = data.format === 'briefing-calendar-v1' || pairedCalendar;
  const calendarAsset = pairedCalendar ? 'assets/briefing-calendar-v2.json' : 'assets/briefing-calendar-v1.json';
  if (data.format && !deferred || !deferred && Object.hasOwn(data, 'pdf_pairs')) return;
  if (data.document_columns) {
    const columns = data.document_columns;
    const keys = Object.keys(columns);
    if (!Array.isArray(columns.id) || keys.some(key => !Array.isArray(columns[key]) || columns[key].length !== columns.id.length)) return;
    data.documents = columns.id.map((_, index) => Object.fromEntries(keys
      .filter(key => columns[key][index] !== null)
      .map(key => [key, columns[key][index]])));
  }
  const byId = id => document.getElementById(id);
  const ui = {
    month: byId('briefing-month'), prev: byId('briefing-prev'), next: byId('briefing-next'),
    search: byId('briefing-search'), all: byId('briefing-all-months'), reset: byId('briefing-reset'),
    title: byId('briefing-calendar-title'), calendar: byId('briefing-calendar'),
    panel: byId('briefing-day-panel'), heading: byId('briefing-day-heading'),
    content: byId('briefing-day-content'), list: byId('briefing-list'),
    count: byId('briefing-count'), label: byId('briefing-filter-label'),
    clear: byId('briefing-clear-day'), empty: byId('briefing-empty')
  };
  if (Object.values(ui).some(element => !element)) return;
  const en = document.documentElement.lang === 'en';
  const legend = document.querySelector('.briefing-calendar-legend');
  const defaultLegend = legend ? legend.textContent : '';
  const locale = en ? 'en-GB' : 'ko-KR';
  const clean = value => String(value || '').normalize('NFKC').toLocaleLowerCase(locale).replace(/\s+/g, ' ').trim();
  const validDate = value => {
    if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
    const parsed = new Date(`${value}T12:00:00Z`);
    return Number.isFinite(parsed.getTime()) && parsed.toISOString().slice(0, 10) === value;
  };
  const validMonth = value => typeof value === 'string' && /^\d{4}-\d{2}$/.test(value) && validDate(`${value}-01`);
  const dateObject = value => new Date(`${value}T12:00:00Z`);
  const dateLabel = value => dateObject(value).toLocaleDateString(locale, {
    year: 'numeric', month: 'long', day: 'numeric', weekday: 'short', timeZone: 'UTC'
  });
  const monthLabel = value => dateObject(`${value}-01`).toLocaleDateString(locale, {
    year: 'numeric', month: 'long', timeZone: 'UTC'
  });
  const monthStep = (value, step) => {
    const parsed = dateObject(`${value}-01`);
    parsed.setUTCMonth(parsed.getUTCMonth() + step);
    return parsed.toISOString().slice(0, 7);
  };
  const element = (tag, className, text) => {
    const item = document.createElement(tag);
    if (className) item.className = className;
    if (text !== undefined) item.textContent = text;
    return item;
  };
  const documents = [];
  const documentsByDate = new Map(), searchText = new Map();
  const install = payload => {
    documents.splice(0, documents.length, ...(Array.isArray(payload.documents) ? payload.documents : [])
      .filter(item => item && validDate(item.date) && typeof item.id === 'string' && typeof item.href === 'string')
      .sort((a, b) => b.date.localeCompare(a.date) || b.id.localeCompare(a.id)));
    documentsByDate.clear(); searchText.clear();
    documents.forEach(item => {
      if (!documentsByDate.has(item.date)) documentsByDate.set(item.date, []);
      documentsByDate.get(item.date).push(item);
      searchText.set(item.id, clean([item.title, item.title_en, item.summary, item.summary_en,
        item.date, item.series, ...(Array.isArray(item.tags) ? item.tags : [])].join(' ')));
    });
  };
  if (!deferred) install(data);
  const months = deferred ? data.months : [...new Set(documents.map(item => item.date.slice(0, 7)))].sort().reverse();
  if (!Array.isArray(months) || !months.length || months.length > 1200 || months.some(month => !validMonth(month))) return;
  const firstMonth = months[months.length - 1], latestMonth = months[0];
  const calendarMonths = [];
  for (let month = firstMonth; month <= latestMonth; month = monthStep(month, 1)) {
    if (calendarMonths.length >= 1200) return;
    calendarMonths.push(month);
  }
  const inRange = value => validMonth(value) && value >= firstMonth && value <= latestMonth;
  const rows = new Map([...ui.list.querySelectorAll('.briefing-row')].map(row => [row.dataset.id, row]));
  const pagination = document.querySelector('[data-list-pagination]'), more = byId('briefing-more');
  const firstOffset = pagination ? (Number(pagination.dataset.page) - 1) * 12 : 0;
  const state = { month: latestMonth, date: null, query: '', all: false, limit: 12, offset: firstOffset };
  let ready = !deferred, flight = null, pendingFocus = null, pendingUpdateLocation = true, pendingScroll = false, pendingMore = null;
  const sharedSearch = Boolean(document.querySelector('[data-site-search]'));
  const readLocation = () => {
    const parameters = new URLSearchParams(location.search);
    const month = parameters.get('month');
    const date = parameters.get('date');
    state.month = inRange(month) ? month : latestMonth;
    state.locationMonth = state.month;
    state.date = validDate(date) && inRange(date.slice(0, 7)) && (!ready || documentsByDate.has(date)) ? date : null;
    if (state.date) state.month = state.date.slice(0, 7);
    state.query = sharedSearch ? '' : (parameters.get('q') || '').slice(0, 300).trim();
    state.locationAll = parameters.get(sharedSearch ? 'period' : 'scope') === 'all' || Boolean(pagination && !parameters.has('month') && !parameters.has('date'));
    state.all = !state.date && state.locationAll;
    state.offset = state.all && !state.query ? firstOffset : 0;
  };
  const selectionURL = (explicit = false) => {
    const url = new URL(location.href);
    (sharedSearch ? ['month', 'date', 'period'] : ['month', 'date', 'q', 'scope']).forEach(key => url.searchParams.delete(key));
    if (explicit || state.month !== latestMonth || state.date) url.searchParams.set('month', state.month);
    if (state.date) url.searchParams.set('date', state.date);
    if (state.query && !sharedSearch) url.searchParams.set('q', state.query);
    if (state.all) url.searchParams.set(sharedSearch ? 'period' : 'scope', 'all');
    return url;
  };
  const writeLocation = () => {
    const url = selectionURL();
    const next = `${url.pathname}${url.search}${url.hash}`;
    if (next !== `${location.pathname}${location.search}${location.hash}`) history.replaceState(null, '', next);
  };
  const fields = ['id', 'date', 'series', 'title', 'title_en', 'summary', 'summary_en', 'tags', 'language', 'href', 'editorial_href', 'editorial_en_href'];
  const urls = ['href', 'editorial_href', 'editorial_en_href'];
  const ownKeys = (value, expected) => value && typeof value === 'object' && !Array.isArray(value)
    && Object.keys(value).length === expected.length && expected.every(key => Object.hasOwn(value, key));
  const safePath = value => typeof value === 'string' && value.length <= 2000
    && !/[\\%?#\x00-\x20]/.test(value) && !value.startsWith('/') && !value.includes(':')
    && value.split('/').every(part => part && part !== '.' && part !== '..');
  const validate = payload => {
    if (!ownKeys(payload, pairedCalendar ? ['document_columns', 'months', 'latest_month', 'pdf_pairs'] : ['document_columns', 'months', 'latest_month']) || !ownKeys(payload.document_columns, fields)) throw Error('shape');
    const columns = payload.document_columns, total = columns.id?.length;
    if (!Number.isInteger(total) || total > 10000 || fields.some(key => !Array.isArray(columns[key]) || columns[key].length !== total)) throw Error('columns');
    if (JSON.stringify(payload.months) !== JSON.stringify(months) || payload.latest_month !== latestMonth) throw Error('months');
    const ids = new Set();
    for (let i = 0; i < total; i++) {
      for (const key of fields) {
        const value = columns[key][i];
        if (key === 'tags') {
          if (!Array.isArray(value) || value.length > 100 || value.some(tag => typeof tag !== 'string' || tag.length > 2000)) throw Error('tags');
        } else if (value !== null && (typeof value !== 'string' || value.length > 100000)) throw Error('value');
        if (urls.includes(key) && value !== null && !safePath(value)) throw Error('path');
      }
      if (typeof columns.id[i] !== 'string' || !columns.id[i] || ids.has(columns.id[i]) || !validDate(columns.date[i])
          || !inRange(columns.date[i].slice(0, 7)) || !['weekly-review', 'daily-research', 'daily-quantum', 'daily-quantum-exercise'].includes(columns.series[i])
          || !['ko', 'en'].includes(columns.language[i]) || !columns.href[i]
          || ['title', 'summary'].some(key => typeof columns[key][i] !== 'string')) throw Error('record');
      ids.add(columns.id[i]);
    }
    const actualMonths = [...new Set(columns.date.map(day => day.slice(0, 7)))].sort();
    if (!actualMonths.length || actualMonths[0] !== firstMonth || actualMonths[actualMonths.length - 1] !== latestMonth) throw Error('range');
    const pairs = new Map();
    if (pairedCalendar) {
      if (!Array.isArray(payload.pdf_pairs) || !payload.pdf_pairs.length || payload.pdf_pairs.length > total) throw Error('pairs');
      const positions = new Map(columns.id.map((id, index) => [id, index]));
      for (const pair of payload.pdf_pairs) {
        if (!ownKeys(pair, ['id', 'ko', 'en']) || typeof pair.id !== 'string' || pair.id.length > 120
            || !/^\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*$/.test(pair.id)
            || !positions.has(pair.id) || pairs.has(pair.id)) throw Error('pair-id');
        const index = positions.get(pair.id), native = columns.language[index], other = native === 'ko' ? 'en' : 'ko';
        if (!['daily-research', 'daily-quantum'].includes(columns.series[index]) || !pair.id.startsWith(columns.date[index] + '-')
            || !['ko', 'en'].every(lang => safePath(pair[lang])) || pair[native] !== columns.href[index] || pair.ko === pair.en
            || pair[native] !== `archive/files/${pair.id}.pdf` || pair[other] !== `archive/files/${pair.id}-${other}.pdf`) throw Error('pair-path');
        pairs.set(pair.id, pair);
      }
    }
    return { documents: columns.id.map((id, i) => {
      const item = Object.fromEntries(fields.filter(key => columns[key][i] !== null)
        .map(key => [key, urls.includes(key) ? data.prefix + columns[key][i] : columns[key][i]]));
      if (pairs.has(id)) item.pdf_variants = ['ko', 'en'].map(language => ({ language, href: data.prefix + pairs.get(id)[language] }));
      return item;
    }) };
  };
  const status = deferred ? element('p', 'briefing-data-status') : null;
  if (status) { status.setAttribute('role', 'status'); status.setAttribute('aria-live', 'polite'); ui.month.closest('.briefing-tools').after(status); }
  const showStatus = failed => {
    if (!status) return;
    status.replaceChildren(document.createTextNode(failed
      ? (en ? 'Calendar data could not be verified. The published list and links remain available. ' : '달력 자료를 확인하지 못했습니다. 기존 목록과 링크는 계속 사용할 수 있습니다. ')
      : (en ? 'Loading calendar data…' : '달력 자료를 읽고 있습니다…')));
    if (!failed) return;
    const retry = element('button', 'briefing-clear-search', en ? 'Retry calendar' : '달력 다시 읽기'); retry.type = 'button';
    retry.addEventListener('click', () => activate(true));
    const reopen = element('a', 'briefing-clear-search', en ? 'Reopen page with this selection' : '현재 선택으로 페이지 다시 열기');
    reopen.href = selectionURL(true).href;
    reopen.style.display = 'inline-flex'; reopen.style.alignItems = 'center';
    status.append(retry, document.createTextNode(' '), reopen);
  };
  const load = async retry => {
    if (!ownKeys(data, ['format', 'src', 'sha256', 'bytes', 'prefix', 'months', 'latest_month'])
        || !/^[a-f0-9]{64}$/.test(data.sha256) || !Number.isSafeInteger(data.bytes) || data.bytes < 1 || data.bytes > 8000000
        || !/^(?:\.\.\/){1,5}$/.test(data.prefix) || data.src !== `${data.prefix}${calendarAsset}?sha=${data.sha256}`
        || data.latest_month !== latestMonth || calendarMonths.slice().reverse().some((month, i) => month !== months[i]) || calendarMonths.length !== months.length) throw Error('descriptor');
    const url = new URL(data.src, location.href), pageRoot = new URL(data.prefix, location.href);
    const route = location.pathname.match(/\/briefings\/(?:en\/)?(?:page\/[1-9][0-9]*\/)?(?:index\.html)?$/);
    if (!route || url.origin !== location.origin || pageRoot.pathname !== location.pathname.slice(0, route.index + 1)
        || url.pathname !== pageRoot.pathname + calendarAsset || url.hash) throw Error('url');
    const controller = new AbortController(), timer = setTimeout(() => controller.abort(), 15000);
    try {
      const response = await fetch(url.href, { credentials: 'same-origin', mode: 'same-origin', redirect: 'error',
        cache: retry ? 'reload' : 'default', signal: controller.signal });
      if (!response.ok || response.redirected || (response.url && response.url !== url.href)) throw Error('http');
      const declared = response.headers.get('Content-Length');
      if (!response.headers.get('Content-Encoding') && declared !== null && (!/^[0-9]+$/.test(declared) || Number(declared) !== data.bytes)) throw Error('length');
      if (!response.body?.getReader) throw Error('stream');
      const reader = response.body.getReader(), chunks = []; let size = 0;
      try {
        for (;;) {
          const chunk = await reader.read(); if (chunk.done) break;
          size += chunk.value.byteLength;
          if (size > data.bytes || size > 8000000) throw Error('length');
          chunks.push(chunk.value);
        }
      } catch (error) { await reader.cancel().catch(() => {}); throw error; }
      finally { reader.releaseLock(); }
      if (size !== data.bytes) throw Error('length');
      const raw = new Uint8Array(size); let offset = 0;
      for (const chunk of chunks) { raw.set(chunk, offset); offset += chunk.byteLength; }
      const hash = [...new Uint8Array(await crypto.subtle.digest('SHA-256', raw))].map(byte => byte.toString(16).padStart(2, '0')).join('');
      if (hash !== data.sha256) throw Error('digest');
      return validate(JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(raw)));
    } finally { clearTimeout(timer); }
  };
  const activate = (retry = false) => {
    if (ready) return Promise.resolve(true);
    if (flight) return flight;
    showStatus(false);
    flight = load(retry).then(payload => {
      install(payload); ready = true;
      if (state.date && !documentsByDate.has(state.date)) {
        state.date = null; state.month = state.locationMonth || latestMonth; state.all = Boolean(state.locationAll);
        state.offset = state.all && !state.query ? firstOffset : 0;
      }
      status.replaceChildren();
      const focus = pendingFocus, scroll = pendingScroll, updateLocation = pendingUpdateLocation, moreFocus = pendingMore;
      pendingFocus = null;
      // Keep a user's focus elsewhere while an earlier request was pending.
      render(focus && ui.calendar.contains(document.activeElement) ? focus : null, updateLocation, false);
      if (scroll && ui.calendar.contains(document.activeElement)) scrollToPanel();
      if (moreFocus && document.activeElement === moreFocus.origin) ui.list.children[moreFocus.index]?.querySelector('a')?.focus();
      return true;
    }).catch(() => { showStatus(true); return false; }).finally(() => { flight = null; });
    return flight;
  };
  const topicTitle = item => (en ? item.title_en || item.title : item.title || item.title_en) || item.date;
  const editorialHref = item => en ? item.editorial_en_href : item.editorial_href;
  const pdfVariants = item => (item.pdf_variants || [{ language: item.language, href: item.href }]).slice()
    .sort((a, b) => Number(a.language !== (en ? 'en' : 'ko')) - Number(b.language !== (en ? 'en' : 'ko')));
  const appendPDF = (container, item, detail = false) => {
    const variants = pdfVariants(item);
    variants.forEach(variant => {
      const label = (en ? { ko: 'Korean PDF', en: 'English PDF' } : { ko: '한국어 PDF', en: '영어 PDF' })[variant.language],
        read = element('a', detail ? 'briefing-read' : '', en ? `Read ${label} ↗` : variants.length > 1 ? `${label} 읽기 ↗` : 'PDF 읽기 ↗'),
        download = element('a', '', en ? `Download ${label} ↓` : variants.length > 1 ? `${label} 다운로드 ↓` : detail ? 'PDF 다운로드 ↓' : '다운로드 ↓');
      read.href = download.href = variant.href;
      read.target = '_blank';
      read.rel = 'noopener';
      download.setAttribute('download', '');
      container.append(read, document.createTextNode(' '), download, document.createTextNode(' '));
    });
  };
  const topicLink = (item, className, pdf = false) => {
    const link = element('a', className, topicTitle(item));
    const editorial = !pdf && editorialHref(item);
    link.href = editorial || pdfVariants(item)[0].href;
    if (!editorial) {
      link.target = '_blank';
      link.rel = 'noopener';
    }
    link.lang = en && item.title_en ? 'en' : item.language || 'ko';
    link.title = `${topicTitle(item)}${editorial ? '' : ' · PDF'}`;
    return link;
  };
  const readingRow = item => {
    if (rows.has(item.id)) return rows.get(item.id);
    const row = element('article', 'briefing-row'); row.dataset.id = item.id; row.dataset.date = item.date;
    const date = element('div', 'briefing-date'), time = element('time', '', item.date); time.dateTime = item.date;
    const seriesLabel = {'weekly-review': en ? 'Weekly review' : '주간 브리핑', 'daily-research': 'Daily Research Brief', 'daily-quantum': 'Daily Quantum Brief', 'daily-quantum-exercise': 'Daily Quantum Exercise'}[item.series];
    date.append(time, element('span', '', seriesLabel));
    const body = element('div', 'briefing-row-body'), heading = element('h3'); heading.lang = en && item.title_en ? 'en' : item.language || 'ko'; heading.append(topicLink(item));
    const summary = element('p', '', en ? item.summary_en || item.summary : item.summary); summary.lang = en && item.summary_en ? 'en' : item.language || 'ko';
    const tags = element('div', 'briefing-tags'); (item.tags || []).forEach(tag => tags.append(element('span', '', tag))); body.append(heading, summary, tags);
    const actions = element('div', 'briefing-row-actions');
    actions.append(element('span', '', pdfVariants(item).map(variant =>
      (en ? {ko: 'Korean PDF', en: 'English PDF'} : {ko: '한국어 PDF', en: '영어 PDF'})[variant.language]
    ).join(' · ')));
    if (editorialHref(item)) {
      const editorial = topicLink(item);
      editorial.textContent = en ? 'Read briefing →' : '브리핑 읽기 →';
      actions.append(editorial);
    }
    appendPDF(actions, item);
    row.append(date, body, actions); rows.set(item.id, row); return row;
  };
  const matches = item => {
    const tokens = clean(state.query).split(' ').filter(Boolean);
    return tokens.every(token => searchText.get(item.id).includes(token));
  };
  const renderDetails = matchingDocuments => {
    const monthDocuments = matchingDocuments.filter(item => item.date.startsWith(state.month));
    const previewDate = state.date || (monthDocuments[0] && monthDocuments[0].date);
    ui.panel.dataset.selected = state.date ? 'true' : 'false';
    ui.heading.textContent = previewDate ? dateLabel(previewDate) : monthLabel(state.month);
    ui.content.replaceChildren();
    const hint = element('p', 'briefing-detail-hint', state.date
      ? (en ? 'Topics published on the selected day' : '선택한 날짜에 발행된 브리핑')
      : (en ? 'Latest topics in this month · Select a date to explore.' : '이 달의 최근 브리핑 · 날짜를 선택하면 그날의 주제를 볼 수 있습니다.'));
    ui.content.append(hint);
    const appendCalendarLink = () => {
      if (!state.date) return;
      const link = element('a', 'briefing-calendar-back', en ? 'Choose another date ↑' : '다른 날짜 선택 ↑');
      link.href = '#briefing-calendar-title';
      ui.content.append(link);
    };
    const dayDocuments = previewDate ? matchingDocuments.filter(item => item.date === previewDate) : [];
    if (!dayDocuments.length) {
      const message = state.date
        ? (en ? 'No briefings match the current search on the selected date.' : '선택한 날짜에는 검색 조건에 맞는 브리핑이 없습니다.')
        : state.query
          ? (en ? 'No briefings match the current search in this month.' : '이 달에는 검색 조건에 맞는 브리핑이 없습니다.')
          : (en ? 'No briefings are registered for this month.' : '이 달에는 등록된 브리핑이 없습니다.');
      ui.content.append(element('p', 'briefing-detail-empty', message));
      if (state.query) {
        const clearSearch = element('button', 'briefing-clear-search', en ? 'Clear search' : '검색어 지우기');
        clearSearch.type = 'button';
        clearSearch.addEventListener('click', () => {
          state.query = '';
          render();
          ui.search.focus({ preventScroll: true });
        });
        ui.content.append(clearSearch);
      }
      appendCalendarLink();
      return;
    }
    dayDocuments.forEach(item => {
      const article = element('article', 'briefing-detail-item');
      const heading = element('h4');
      heading.append(topicLink(item));
      article.append(heading);
      const summary = en ? item.summary_en || item.summary : item.summary;
      if (summary) {
        const paragraph = element('p', 'briefing-detail-summary', summary);
        paragraph.lang = en && item.summary_en ? 'en' : item.language || 'ko';
        article.append(paragraph);
      }
      if (Array.isArray(item.tags) && item.tags.length) {
        const tags = element('div', 'briefing-tags');
        item.tags.slice(0, 5).forEach(tag => tags.append(element('span', '', tag)));
        article.append(tags);
      }
      if (editorialHref(item)) {
        const action = topicLink(item, 'briefing-read');
        action.textContent = en ? 'Read briefing ↗' : '브리핑 읽기 ↗';
        action.removeAttribute('lang');
        article.append(action, document.createTextNode(' '));
      }
      appendPDF(article, item, true);
      ui.content.append(article);
    });
    appendCalendarLink();
  };
  const renderCalendar = matchingDocuments => {
    ui.calendar.replaceChildren();
    ui.title.textContent = monthLabel(state.month);
    if (legend) legend.textContent = state.query
      ? (en ? '● Matches your search · ○ Published on another topic' : '● 검색과 일치 · ○ 다른 주제로 발행')
      : defaultLegend;
    const firstDay = dateObject(`${state.month}-01`);
    const offset = (firstDay.getUTCDay() + 6) % 7;
    const lastDay = dateObject(`${monthStep(state.month, 1)}-01`);
    lastDay.setUTCDate(0);
    const dayCount = lastDay.getUTCDate();
    const monthMatching = matchingDocuments.filter(item => item.date.startsWith(state.month));
    const preview = state.date || (monthMatching[0] && monthMatching[0].date);
    const enabledDates = documents.filter(item => item.date.startsWith(state.month)).map(item => item.date);
    const tabDate = preview || enabledDates[0];
    for (let position = 0; position < Math.ceil((offset + dayCount) / 7) * 7; position++) {
      if (position % 7 === 0) ui.calendar.append(element('tr'));
      const day = position - offset + 1;
      const cell = element('td', day < 1 || day > dayCount ? 'calendar-pad' : 'calendar-day');
      ui.calendar.lastElementChild.append(cell);
      if (day < 1 || day > dayCount) { cell.setAttribute('aria-hidden', 'true'); continue; }
      const date = `${state.month}-${String(day).padStart(2, '0')}`;
      const originals = documentsByDate.get(date) || [];
      const items = originals.filter(matches);
      if (items.length) cell.classList.add('has-briefing');
      else if (originals.length) cell.classList.add('has-unmatched');
      if (state.date === date) cell.classList.add('is-selected');
      if (preview === date && !state.date) cell.classList.add('is-preview');
      const button = element('button', 'day-select');
      button.type = 'button';
      button.dataset.date = date;
      button.disabled = originals.length === 0;
      button.tabIndex = date === tabDate ? 0 : -1;
      button.setAttribute('aria-pressed', String(state.date === date));
      const label = items.length
        ? `${dateLabel(date)} · ${items.map(topicTitle).join('; ')}`
        : `${dateLabel(date)} · ${originals.length
          ? (en ? 'Briefing published · No match for the current search' : '발행된 브리핑 있음 · 현재 검색 일치 없음')
          : (en ? 'No published briefing' : '등록된 브리핑 없음')}`;
      button.setAttribute('aria-label', label);
      button.append(element('span', 'day-number', day));
      if (items.length) {
        const count = element('span', 'day-count', items.length > 1 ? String(items.length) : '●');
        count.setAttribute('aria-hidden', 'true');
        button.append(count);
      } else if (originals.length) {
        const count = element('span', 'day-count is-unmatched', '○');
        count.setAttribute('aria-hidden', 'true');
        button.append(count);
      }
      cell.append(button);
      if (items.length) {
        const topics = element('div', 'day-topics');
        items.slice(0, 2).forEach(item => topics.append(topicLink(item)));
        if (items.length > 2) topics.append(element('span', 'day-more', en ? `+${items.length - 2} topics` : `외 ${items.length - 2}건`));
        cell.append(topics);
      }
    }
  };
  const render = (focusDate = null, updateLocation = true, resetList = true) => {
    if (resetList) { state.limit = 12; state.offset = 0; }
    pendingScroll = false; pendingMore = null;
    if (!ready) {
      pendingFocus = focusDate; pendingUpdateLocation = updateLocation;
      ui.month.value = state.month; ui.all.checked = state.all;
      ui.clear.hidden = !state.date;
      ui.calendar.querySelectorAll('button.day-select').forEach(button => {
        button.setAttribute('aria-pressed', String(button.dataset.date === state.date));
      });
      ui.prev.disabled = state.month <= firstMonth; ui.next.disabled = state.month >= latestMonth;
      if (updateLocation) writeLocation();
      if (flight) { if (status.querySelector('a')) status.querySelector('a').href = selectionURL(true).href; }
      activate(); return;
    }
    ui.month.value = state.month;
    if (!composing && ui.search.value !== state.query) ui.search.value = state.query;
    ui.all.checked = state.all;
    ui.prev.disabled = state.month <= firstMonth;
    ui.next.disabled = state.month >= latestMonth;
    ui.clear.hidden = !state.date;
    const matchingDocuments = documents.filter(matches);
    const visible = matchingDocuments.filter(item => (state.all || item.date.startsWith(state.month)) && (!state.date || item.date === state.date));
    const shown = visible.slice(state.offset, state.offset + state.limit);
    ui.list.replaceChildren(...shown.map(readingRow));
    if (pagination) pagination.hidden = !state.all || Boolean(state.date || state.query);
    if (more) more.hidden = state.offset + state.limit >= visible.length;
    ui.empty.hidden = visible.length !== 0;
    ui.count.textContent = en ? `${visible.length} briefing${visible.length === 1 ? '' : 's'} · ${shown.length} shown` : `브리핑 ${visible.length}건 · ${shown.length}건 표시`;
    const scope = state.date ? dateLabel(state.date) : state.all
      ? (en ? 'All published dates' : '전체 발행 기간') : monthLabel(state.month);
    ui.label.textContent = `${scope}${state.query ? ` · ${en ? 'Search' : '검색'}: “${state.query}”` : ''}`;
    renderCalendar(matchingDocuments);
    renderDetails(matchingDocuments);
    if (updateLocation) writeLocation();
    if (focusDate) {
      const focused = ui.calendar.querySelector(`button[data-date="${focusDate}"]`);
      if (focused) {
        ui.calendar.querySelectorAll('.day-select').forEach(button => { button.tabIndex = button === focused ? 0 : -1; });
        focused.focus({ preventScroll: true });
      }
    }
  };
  ui.month.replaceChildren(...calendarMonths.slice().reverse().map(month => {
    const option = element('option', '', monthLabel(month));
    option.value = month;
    return option;
  }));
  ui.month.addEventListener('change', () => {
    state.month = ui.month.value;
    state.date = null;
    render();
  });
  [[ui.prev, -1], [ui.next, 1]].forEach(([button, step]) => button.addEventListener('click', () => {
    const month = monthStep(state.month, step);
    if (!inRange(month)) return;
    state.month = month;
    state.date = null;
    render();
  }));
  const updateSearch = () => {
    const selection = ui.search.selectionStart;
    state.query = ui.search.value.slice(0, 300);
    render();
    if (selection !== null) ui.search.setSelectionRange(selection, selection);
  };
  let composing = false;
  ui.search.addEventListener('compositionstart', () => { composing = true; });
  ui.search.addEventListener('compositionend', () => { composing = false; updateSearch(); });
  ui.search.addEventListener('input', event => {
    if (!composing && !event.isComposing) updateSearch();
  });
  ui.all.addEventListener('change', () => {
    state.all = ui.all.checked;
    state.date = null;
    render();
  });
  ui.clear.addEventListener('click', () => {
    state.date = null;
    render();
    ui.month.focus({ preventScroll: true });
  });
  ui.reset.addEventListener('click', () => {
    if (!ready && state.month === latestMonth && !state.date && !state.query && !state.all) return;
    Object.assign(state, { month: latestMonth, date: null, query: '', all: false });
    render();
    ui.search.focus({ preventScroll: true });
  });
  const scrollToPanel = () => ui.panel.scrollIntoView({
    behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth', block: 'nearest'
  });
  ui.calendar.addEventListener('click', event => {
    const button = event.target.closest('button.day-select');
    if (!button || button.disabled) return;
    state.date = button.dataset.date;
    state.month = state.date.slice(0, 7);
    state.all = false;
    render(state.date);
    if (event.detail > 0 && window.matchMedia('(max-width: 720px)').matches) {
      if (ready) scrollToPanel(); else pendingScroll = true;
    }
  });
  ui.calendar.addEventListener('keydown', event => {
    const button = event.target.closest('button.day-select');
    if (!button || !['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Home', 'End'].includes(event.key)) return;
    event.preventDefault();
    const date = dateObject(button.dataset.date);
    let step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 }[event.key];
    if (event.key === 'Home' || event.key === 'End') {
      const offset = (date.getUTCDay() + 6) % 7;
      date.setUTCDate(date.getUTCDate() + (event.key === 'Home' ? -offset : 6 - offset));
      step = event.key === 'Home' ? 1 : -1;
    } else date.setUTCDate(date.getUTCDate() + step);
    for (let attempts = 0; attempts < 31; attempts++, date.setUTCDate(date.getUTCDate() + step)) {
      const value = date.toISOString().slice(0, 10);
      if (!value.startsWith(button.dataset.date.slice(0, 7))) return;
      const candidate = ui.calendar.querySelector(`button[data-date="${value}"]`);
      if (candidate && !candidate.disabled) {
        ui.calendar.querySelectorAll('.day-select').forEach(item => { item.tabIndex = item === candidate ? 0 : -1; });
        candidate.focus();
        if (!ready) { pendingFocus = value; pendingScroll = false; }
        return;
      }
    }
  });
  window.addEventListener('popstate', () => { readLocation(); render(null, false); });
  if (more) more.addEventListener('click', () => {
    const previous = state.limit, focusIndex = pendingMore?.index ?? previous;
    state.limit += 12; render(null, true, false);
    if (ready) ui.list.children[previous]?.querySelector('a')?.focus();
    else pendingMore = { index: focusIndex, origin: more };
  });
  readLocation();
  if (!deferred) render(null, true, false);
  else {
    ui.all.checked = state.all;
    if (more && pagination) more.hidden = firstOffset + 12 >= Number(pagination.dataset.total);
    const buttons = [...ui.calendar.querySelectorAll('button.day-select:not(:disabled)')];
    buttons.forEach((button, index) => { button.tabIndex = index === 0 ? 0 : -1; });
    const parameters = new URLSearchParams(location.search);
    if (['month', 'date', sharedSearch ? 'period' : 'scope'].some(key => parameters.has(key))
        || (!sharedSearch && parameters.has('q'))) activate();
  }
})();
