/* BOSKA VENTILASJON */

// === SCROLL REVEAL ===
const io = new IntersectionObserver((entries) => {
  entries.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
  });
}, { threshold: 0, rootMargin: '0px 0px -8% 0px' }); /* 0: høye seksjoner ble aldri synlige med 0.12 */

document.querySelectorAll('.reveal').forEach(el => io.observe(el));

// Hero reveals immediately
setTimeout(() => {
  document.querySelectorAll('.hero .reveal, .page-hero .reveal').forEach((el, i) => {
    setTimeout(() => el.classList.add('in'), i * 90);
  });
}, 60);

// === STICKY HERO FADE (desktop only) ===
(() => {
  const hero = document.querySelector('.hero');
  const desktop = window.matchMedia('(min-width: 1024px)');
  if (!hero || !desktop.matches) return;
  window.addEventListener('scroll', () => {
    if (!desktop.matches) return;
    const h = hero.offsetHeight;
    const progress = Math.min(Math.max(window.scrollY / (h * 0.65), 0), 1);
    hero.style.opacity = 1 - progress * 0.55;
  }, { passive: true });
})();

// === HERO CANVAS PARTICLES (starter etter at siden er lastet) ===
const heroParticles = () => {
  const hero = document.querySelector('.hero');
  if (!hero || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  const canvas = document.createElement('canvas');
  canvas.className = 'hero-particles';
  hero.insertBefore(canvas, hero.querySelector('.hero-meta-bar'));
  const ctx = canvas.getContext('2d');

  const resize = () => { canvas.width = hero.offsetWidth; canvas.height = hero.offsetHeight; };
  resize();
  window.addEventListener('resize', resize, { passive: true });

  const dots = Array.from({ length: 16 }, () => ({
    x: Math.random(), y: Math.random(),
    r: Math.random() * 1.5 + 0.5,
    vx: (Math.random() - 0.5) * 0.0003,
    vy: (Math.random() - 0.5) * 0.0003,
    a: Math.random() * 0.1 + 0.05
  }));

  let raf, running = true;

  const tick = () => {
    const w = canvas.width, h = canvas.height;
    ctx.clearRect(0, 0, w, h);
    dots.forEach(d => {
      d.x = (d.x + d.vx + 1) % 1;
      d.y = (d.y + d.vy + 1) % 1;
      ctx.beginPath();
      ctx.arc(d.x * w, d.y * h, d.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(255,255,255,${d.a})`;
      ctx.fill();
    });
    if (running) raf = requestAnimationFrame(tick);
  };

  const obs = new IntersectionObserver(([e]) => {
    running = e.isIntersecting;
    if (running) tick(); else cancelAnimationFrame(raf);
  }, { threshold: 0 });
  obs.observe(hero);
  tick();
};
if (document.readyState === 'complete') setTimeout(heroParticles, 0);
else window.addEventListener('load', () => setTimeout(heroParticles, 0), { once: true });

// === STICKY NAV ===
const nav = document.querySelector('.nav-header');
window.addEventListener('scroll', () => {
  nav?.classList.toggle('scrolled', window.scrollY > 20);
}, { passive: true });

// === MOBILE MENU ===
const burger = document.querySelector('.hamburger');
const mobileNav = document.querySelector('.mobile-nav');

burger?.addEventListener('click', () => {
  const open = burger.classList.toggle('open');
  if (open) {
    mobileNav.style.display = 'flex';
    requestAnimationFrame(() => mobileNav.classList.add('open'));
  } else {
    mobileNav.classList.remove('open');
  }
  document.body.style.overflow = open ? 'hidden' : '';
});

mobileNav?.querySelectorAll('a').forEach(link => {
  link.addEventListener('click', () => {
    burger?.classList.remove('open');
    mobileNav.classList.remove('open');
    document.body.style.overflow = '';
  });
});

// === SMOOTH SCROLL ===
document.querySelectorAll('a[href^="#"]').forEach(a => {
  a.addEventListener('click', e => {
    const target = document.querySelector(a.getAttribute('href'));
    if (target) {
      e.preventDefault();
      window.scrollTo({ top: target.getBoundingClientRect().top + window.scrollY - 64, behavior: 'smooth' });
    }
  });
});

// === ACTIVE NAV LINK (anchor-based single page) ===
const sections = ['tjenester','om','priser','kontakt'];
const navLinks = document.querySelectorAll('.nav-links a, .mobile-nav a');
const sectionObserver = new IntersectionObserver((entries) => {
  entries.forEach(e => {
    if (e.isIntersecting) {
      navLinks.forEach(link => {
        const href = link.getAttribute('href');
        const matches = href === '#' + e.target.id;
        link.style.color = matches ? 'var(--c-ink)' : '';
        link.style.fontWeight = matches ? '700' : '';
      });
    }
  });
}, { threshold: 0.3 });
sections.forEach(id => {
  const el = document.getElementById(id);
  if (el) sectionObserver.observe(el);
});

// === CONTACT FORMS (Web3Forms) ===
// Nøkkelen fra web3forms.com. Skjemaet går til e-posten som er registrert på nøkkelen.
const W3F_KEY = '81f9b353-00c0-407b-8bd6-ff39ca14903a';

function handleForm(formId, successSel) {
  const form = document.getElementById(formId);
  if (!form) return;

  form.addEventListener('submit', async e => {
    e.preventDefault();

    const btn = form.querySelector('button[type="submit"]');
    const origText = btn.textContent;
    btn.textContent = 'Sender…';
    btn.disabled = true;

    const data = new FormData(form);
    data.append('access_key', W3F_KEY);

    try {
      const res  = await fetch('https://api.web3forms.com/submit', { method: 'POST', body: data });
      const json = await res.json();
      if (json.success) {
        form.style.display = 'none';
        const ok = form.closest('.hc-form-wrap, .contact-form-box')?.querySelector(successSel)
                 || document.querySelector(successSel);
        if (ok) ok.style.display = 'block';
      } else {
        throw new Error(json.message);
      }
    } catch (err) {
      btn.textContent = origText;
      btn.disabled = false;
      alert('Noe gikk galt. Prøv igjen eller ring oss direkte på +47 941 68 653.');
      console.error('Web3Forms error:', err);
    }
  });
}

handleForm('contact-form', '.form-success');
handleForm('homepage-contact-form', '.hc-success');

// === ANMELDELSER: karusell med pil venstre/høyre, går i loop ===
(() => {
  const root = document.querySelector('.t-carousel');
  if (!root) return;
  const slides = [...root.querySelectorAll('.t-track > .testimonial-inner')];
  const dotsEl = root.querySelector('.t-dots');
  if (slides.length < 2) { root.querySelectorAll('.t-nav, .t-dots').forEach(el => el.remove()); return; }

  const dots = slides.map(() => dotsEl.appendChild(document.createElement('span')));
  let i = 0;

  const show = (n) => {
    i = (n + slides.length) % slides.length;
    slides.forEach((s, k) => {
      const on = k === i;
      s.classList.toggle('is-active', on);
      s.setAttribute('aria-hidden', on ? 'false' : 'true');
    });
    dots.forEach((d, k) => d.classList.toggle('is-active', k === i));
  };

  root.querySelector('.t-prev').addEventListener('click', () => show(i - 1));
  root.querySelector('.t-next').addEventListener('click', () => show(i + 1));

  root.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowLeft') { e.preventDefault(); show(i - 1); }
    if (e.key === 'ArrowRight') { e.preventDefault(); show(i + 1); }
  });

  // Sveip på mobil
  let x0 = null;
  root.addEventListener('touchstart', (e) => { x0 = e.touches[0].clientX; }, { passive: true });
  root.addEventListener('touchend', (e) => {
    if (x0 === null) return;
    const dx = e.changedTouches[0].clientX - x0;
    if (Math.abs(dx) > 40) show(dx < 0 ? i + 1 : i - 1);
    x0 = null;
  }, { passive: true });

  show(0);
})();

// === RING NÅ-KNAPPEN: først når toppen er rullet forbi (lå oppå knappene i toppen på mobil) ===
(() => {
  const k = document.querySelector('.floating-call');
  if (!k) return;
  const sjekk = () => { const forbi = window.scrollY > window.innerHeight * 0.75; k.classList.toggle('vis', forbi); document.body.classList.toggle('forbi-toppen', forbi); };
  window.addEventListener('scroll', sjekk, { passive: true });
  sjekk();
})();
