(() => {
  function setup() {
    const geom = document.getElementById('fig1')
    const memory = document.getElementById('fig2')
    if (!geom || !memory || !geom.matches('.af-panel') || !memory.matches('.af-panel')) return
    const ko = document.documentElement.lang.startsWith('ko')
    const live = geom.querySelector('.live')
    const slider = geom.querySelector('#theta')
    const graphic = live.querySelector('svg')
    const buttons = [...memory.querySelectorAll('.af-tabs button')]
    const notes = [...document.querySelectorAll('.af-note, .af-note details')]
    function draw() {
      const deg = Number(slider.value), a = deg * Math.PI / 180, side = 123
      const w = side * Math.cos(a), h = side * Math.sin(a)
      const x = (250 - side - w) / 2, y = (180 + h) / 2
      const pts = [[x,y],[x+side,y],[x+side+w,y-h],[x+w,y-h]]
      const hit = deg === 60, length = (2 * Math.sin(a/2)).toFixed(3)
      graphic.querySelector('polygon').setAttribute('points',pts.map(p=>p.join(',')).join(' '))
      graphic.querySelectorAll('circle').forEach((el,i) => {
        el.setAttribute('cx',pts[i][0])
        el.setAttribute('cy',pts[i][1])
      })
      const line = graphic.querySelector('line')
      Object.entries({x1:x+side,y1:y,x2:x+w,y2:y-h,'stroke-dasharray':hit?'none':'6 6'}).forEach(([k,v])=>line.setAttribute(k,v))
      graphic.querySelector('.af-angle').setAttribute('d','M'+(x+27)+' '+y+' A27 27 0 0 0 '+(x+27*Math.cos(a))+' '+(y-27*Math.sin(a)))
      const pairs = deg+'° · '+(hit?5:4)+(ko?'쌍':' pairs')
      const diagonal = (ko?'대각선 길이 ':'Diagonal ')+length
      live.querySelector('b').textContent = pairs
      live.querySelector('small').textContent = diagonal
      graphic.setAttribute('aria-label',pairs+', '+diagonal)
      slider.setAttribute('aria-valuetext',pairs+', '+diagonal)
    }
    function select(button) {
      const group = button.dataset.group
      buttons.forEach(el => el.setAttribute('aria-pressed',el === button ? 'true':'false'))
      memory.querySelectorAll('[data-person]').forEach(el => el.classList.toggle('on',group.includes(el.dataset.person)))
      memory.querySelector('.total span').textContent = button.dataset.text
      memory.querySelector('.total b').textContent = group.length+(ko?'명':'')
    }
    slider.addEventListener('input',draw)
    geom.querySelector('#home').addEventListener('click',()=>{slider.value='60';draw()})
    buttons.forEach(el=>el.addEventListener('click',()=>select(el)))
    draw()
    document.querySelectorAll('.af-panel .af-controls').forEach(el=>{el.hidden=false})
    memory.classList.add('af-ready')
    notes.forEach(el=>{el.open=false})
    // Make the print edition independent of the last screen interaction.
    let previous
    window.addEventListener('beforeprint',() => {
      if (previous) return
      previous = [slider.value, buttons.find(el=>el.getAttribute('aria-pressed')==='true'), notes.map(el=>el.open)]
      slider.value = '60'
      draw()
      select(buttons[2])
      notes.forEach(el=>{el.open=true})
    })
    window.addEventListener('afterprint',() => {
      if (!previous) return
      slider.value = previous[0]
      draw()
      select(previous[1])
      notes.forEach((el,i)=>{el.open=previous[2][i]})
      previous = undefined
    })
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded',setup,{once:true})
  else setup()
})()
