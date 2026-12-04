// Game HUD in the DOM: wanted stars, money, mission objective, health,
// weapon, big banners (WASTED, MISSION RÉUSSIE…), toasts and the crosshair.
// After OVERDRIVE CITY's hud.js (MIT, Copyright (c) 2026 appleweiping).

const money = (v) => `${Math.floor(v).toLocaleString('fr-FR')} DH`;

export class HUD {
  constructor(root = document.getElementById('hud')) {
    root.insertAdjacentHTML('beforeend', `
      <div id="wanted"><div id="stars"></div><div id="cash"></div><div id="pending"></div><div id="clock"></div><button id="police-toggle" type="button"></button></div>
      <div id="objective"><div class="title"></div><div class="text"></div><div class="bar"><div></div></div></div>
      <div id="vitals"><div id="weapon"></div><div class="vbar" id="hpbar"><div></div></div><div class="vbar" id="carbar"><div></div></div></div>
      <div id="banner"></div>
      <div id="toasts"></div>
      <div id="crosshair"></div>
      <div id="blinkers"><span class="left">◀</span><span class="right">▶</span></div>`);
    const $ = (s) => root.querySelector(s);
    this.el = {
      stars: $('#stars'), cash: $('#cash'), pending: $('#pending'),
      objective: $('#objective'), objTitle: $('#objective .title'), objText: $('#objective .text'), objBar: $('#objective .bar>div'),
      hp: $('#hpbar>div'), carBar: $('#carbar'), carHp: $('#carbar>div'), weapon: $('#weapon'),
      banner: $('#banner'), toasts: $('#toasts'), cross: $('#crosshair'), clock: $('#clock'),
      police: $('#police-toggle'),
      blinkers: $('#blinkers'), blinkLeft: $('#blinkers .left'), blinkRight: $('#blinkers .right'),
    };
    this.cache = {};
  }

  // Only touch the DOM when a value changes
  set(key, value, apply) {
    if (this.cache[key] === value) return;
    this.cache[key] = value;
    apply(value);
  }

  // Police button: shows the state; onClick toggles it
  setPolice(on, onClick) {
    if (onClick && !this.policeBound) {
      this.policeBound = true;
      this.el.police.addEventListener('click', onClick);
    }
    this.set('police', on, () => {
      this.el.police.textContent = on ? 'Police : activée (P)' : 'Police : désactivée (P)';
      this.el.police.classList.toggle('off', !on);
      this.el.stars.style.opacity = on ? '' : '0.25';
    });
  }

  // Indicator arrows by the speed, lit with the car's lamps (null: on foot)
  setBlinkers(b) {
    this.set('blinkShown', Boolean(b), (v) => this.el.blinkers.classList.toggle('shown', v));
    const lit = b?.lit ? (b.hazard ? 'both' : b.side > 0 ? 'left' : 'right') : 'none';
    this.set('blinkLit', lit, (v) => {
      this.el.blinkLeft.classList.toggle('lit', v === 'left' || v === 'both');
      this.el.blinkRight.classList.toggle('lit', v === 'right' || v === 'both');
    });
  }

  setStars(n, flashing) {
    this.set('stars', `${n}${flashing}`, () => {
      this.el.stars.innerHTML = Array.from({ length: 5 }, (_, i) => `<span class="${i < n ? 'on' : 'off'}">★</span>`).join('');
      this.el.stars.classList.toggle('flash', !!flashing);
    });
  }

  // hours: 0-24
  setClock(hours) {
    const h = Math.floor(hours) % 24;
    const m = Math.floor((hours % 1) * 60);
    this.set('clock', h * 60 + m, () => {
      this.el.clock.textContent = `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`;
    });
  }

  setCash(cash, pending) {
    this.set('cash', Math.floor(cash), () => { this.el.cash.textContent = money(cash); });
    this.set('pending', Math.floor(pending), () => {
      this.el.pending.textContent = pending > 0 ? `+${money(pending)} quand tu auras semé la police` : '';
    });
  }

  // car: null on foot, else 0..1 condition of the car
  setVitals(hp, car) {
    this.set('hp', Math.round(hp), () => { this.el.hp.style.width = `${Math.max(0, hp)}%`; });
    this.set('car', car === null ? -1 : Math.round(car * 100), (v) => {
      this.el.carBar.style.display = v < 0 ? 'none' : 'block';
      if (v >= 0) this.el.carHp.style.width = `${v}%`;
    });
  }

  // name: weapon name on foot, null when driving
  setWeapon(name, visible, ammo='', reloading=false, aiming=false, bloom=0) {
    this.set('weapon', `${name}|${ammo}|${reloading}`, () => {
      this.el.weapon.innerHTML = name ? `<b>${name}</b>${ammo?' · '+ammo:''}${reloading?' · Rechargement…':' · 1 2 3 / molette'}${ammo&&!reloading?' · R : recharger':''}` : '<b>Voiture</b>';
    });
    this.set('cross', !!visible, (on) => { this.el.cross.style.display = on ? 'block' : 'none'; });
    this.set('aimed',aiming,()=>this.el.cross.classList.toggle('aimed',aiming));
    this.set('bloom',Math.round(bloom*6),v=>this.el.cross.style.setProperty('--spread',`${v}px`));
  }

  hitMarker() {
    this.el.cross.classList.add('hit');clearTimeout(this.hitT);
    this.hitT=setTimeout(()=>this.el.cross.classList.remove('hit'),110);
  }

  objective(title, text, frac = null) {
    const o = this.el;
    if (!title) {
      this.set('obj', '', () => { o.objective.style.display = 'none'; });
      return;
    }
    this.set('obj', `${title}|${text}`, () => {
      o.objective.style.display = 'block';
      o.objTitle.textContent = title;
      o.objText.textContent = text;
    });
    const f = frac === null ? -1 : Math.round(Math.max(0, Math.min(1, frac)) * 200) / 200;
    this.set('objBar', f, () => {
      o.objBar.parentElement.style.display = f < 0 ? 'none' : 'block';
      if (f >= 0) {
        o.objBar.style.width = `${f * 100}%`;
        o.objBar.style.background = f < 0.25 ? 'var(--danger)' : 'var(--accent)';
      }
    });
  }

  banner(kind, text, sub = '') {
    const b = this.el.banner;
    b.className = kind;
    b.innerHTML = text + (sub ? `<small>${sub}</small>` : '');
    b.style.display = 'block';
    clearTimeout(this.bannerT);
    this.bannerT = setTimeout(() => { b.style.display = 'none'; }, 3200);
  }

  toast(msg) {
    const t = document.createElement('div');
    t.className = 'toast';
    t.textContent = msg;
    this.el.toasts.appendChild(t);
    setTimeout(() => t.remove(), 4200);
    while (this.el.toasts.children.length > 4) this.el.toasts.firstChild.remove();
  }

  hurtFlash() {
    document.body.classList.add('hurt');
    clearTimeout(this.hurtT);
    this.hurtT = setTimeout(() => document.body.classList.remove('hurt'), 140);
  }
}

export { money };
