(function () {
  "use strict";

  // --- Telegram WebApp bootstrap ---
  const tg = window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
  if (tg) {
    try {
      tg.ready();
      tg.expand();
      tg.setHeaderColor("#050810");
      tg.setBackgroundColor("#050810");
    } catch (e) {
      /* outside Telegram */
    }
  }

  const SCREEN_LIST = ["home", "accounts", "faq", "orders", "topup"];

  // --- State ---
  const state = {
    catalog: [],
    tiers: [],
    faq: [],
    reviews: [],
    purchases: [],
    me: null,
    activeScreen: "home",
    activeTier: "split_basic",
    pendingPurchase: null,
    topupAmount: 3000,
    faqLoaded: false,
    reviewsLoaded: false,
  };

  // Cached fake preview names so the "list of accounts" stays stable per session.
  const SURNAMES = [
    "Соловьева","Беляев","Жукова","Ильин","Калинин","Королёв","Лазарева","Морозов",
    "Никитина","Орлов","Павлова","Романов","Сергеев","Тихонова","Фёдоров","Цветков",
    "Шестаков","Юрьева","Яковлева","Андреев","Воронин","Гусев","Дроздов","Ермаков"
  ];
  const FIRST_NAMES_M = ["Григорий","Тимофей","Валерий","Игорь","Артём","Олег","Михаил","Денис","Кирилл","Роман"];
  const FIRST_NAMES_F = ["Анна","Кристина","Юлия","Дарья","Ольга","Светлана","Марина","Алина","Полина","Ксения"];
  const previewsByTier = {};
  function generatePreviewName(seed) {
    let h = 0;
    for (let i = 0; i < seed.length; i++) h = (h * 31 + seed.charCodeAt(i)) | 0;
    const rand = () => {
      h = (h * 9301 + 49297) | 0;
      return ((h >>> 0) % 1000) / 1000;
    };
    const female = rand() > 0.55;
    const first = (female ? FIRST_NAMES_F : FIRST_NAMES_M)[Math.floor(rand() * (female ? FIRST_NAMES_F.length : FIRST_NAMES_M.length))];
    let last = SURNAMES[Math.floor(rand() * SURNAMES.length)];
    if (!female && last.endsWith("а")) last = last.slice(0, -1);
    return `${first} ${last}`;
  }

  // --- Helpers ---
  const $ = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));
  const fmtMoney = (n) => (Number(n) || 0).toLocaleString("ru-RU") + " ₽";
  const initData = () => (tg && tg.initData) || "";
  const haptic = (kind) => {
    if (!tg || !tg.HapticFeedback) return;
    try {
      if (kind === "ok") tg.HapticFeedback.notificationOccurred("success");
      else if (kind === "err") tg.HapticFeedback.notificationOccurred("error");
      else tg.HapticFeedback.impactOccurred("light");
    } catch (e) {}
  };

  async function api(path, options) {
    const opts = options || {};
    const headers = Object.assign({}, opts.headers || {}, {
      "X-Telegram-Init-Data": initData(),
    });
    if (opts.body && typeof opts.body !== "string") {
      headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(opts.body);
    }
    const res = await fetch(path, Object.assign({}, opts, { headers }));
    if (!res.ok) {
      let detail = "";
      try {
        const j = await res.json();
        detail = j.detail || JSON.stringify(j);
      } catch (e) {
        detail = await res.text();
      }
      const err = new Error(detail || "Ошибка запроса");
      err.status = res.status;
      throw err;
    }
    if (res.status === 204) return null;
    return res.json();
  }

  function showToast(text, kind) {
    const t = $("#toast");
    t.textContent = text;
    t.className = "toast" + (kind ? " toast--" + kind : "");
    t.hidden = false;
    clearTimeout(showToast._t);
    showToast._t = setTimeout(() => { t.hidden = true; }, 3500);
  }

  function setBalance(value) {
    const el = $("#balance-amount");
    el.textContent = fmtMoney(value);
  }

  function setOwnerHandle(handle) {
    const el = $("#owner-handle");
    if (el && handle) el.textContent = handle;
    const sup = $("#faq-support-btn");
    if (sup && handle) sup.setAttribute("href", `https://t.me/${handle}`);
  }

  // --- Modal ---
  function openModal(nodeOrHtml) {
    const body = $("#modal-body");
    body.innerHTML = "";
    if (typeof nodeOrHtml === "string") {
      body.innerHTML = nodeOrHtml;
    } else if (nodeOrHtml instanceof HTMLElement) {
      body.appendChild(nodeOrHtml);
    }
    $("#modal").hidden = false;
  }
  function closeModal() {
    $("#modal").hidden = true;
    $("#modal-body").innerHTML = "";
  }

  // --- Screen routing ---
  function showScreen(name) {
    if (!SCREEN_LIST.includes(name)) name = "home";
    state.activeScreen = name;
    $$(".screen").forEach((el) => {
      el.hidden = el.getAttribute("data-screen") !== name;
    });
    $$(".tabbar__btn").forEach((btn) => {
      btn.classList.toggle("tabbar__btn--active", btn.getAttribute("data-screen") === name);
    });
    if (name === "orders") loadOrders();
    if (name === "faq" && !state.faqLoaded) loadFaq();
    if (name === "accounts") renderAccountsList();
    haptic("light");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  // --- Home screen ---
  function renderHome() {
    const greet = $("#home-greeting");
    if (state.me && state.me.first_name) {
      greet.textContent = `Привет, ${state.me.first_name}`;
    } else {
      greet.textContent = "Привет";
    }
    const eyebrow = $("#home-eyebrow");
    const now = new Date();
    const days = ["Воскресенье","Понедельник","Вторник","Среда","Четверг","Пятница","Суббота"];
    eyebrow.textContent = days[now.getDay()] + " · сегодня";

    // Update product count in hero
    const cnt = $("#hero-products-count");
    if (cnt) cnt.textContent = state.catalog.length || "—";
  }

  // --- Tier helpers ---
  function tierColorVars(color) {
    if (color === "purple")
      return { segColor: "rgba(185,100,255,0.55)", segGlow: "rgba(185,100,255,0.4)", cardGlow: "rgba(185,100,255,0.10)", dot: "#b964ff" };
    if (color === "pink")
      return { segColor: "rgba(255,109,196,0.55)", segGlow: "rgba(255,109,196,0.4)", cardGlow: "rgba(255,109,196,0.10)", dot: "#ff6dc4" };
    if (color === "orange")
      return { segColor: "rgba(241,165,40,0.55)", segGlow: "rgba(241,165,40,0.4)", cardGlow: "rgba(241,165,40,0.10)", dot: "#f1a528" };
    if (color === "green")
      return { segColor: "rgba(56,211,153,0.55)", segGlow: "rgba(56,211,153,0.4)", cardGlow: "rgba(56,211,153,0.10)", dot: "#38d399" };
    return { segColor: "rgba(58,161,255,0.55)", segGlow: "rgba(58,161,255,0.4)", cardGlow: "rgba(58,161,255,0.10)", dot: "#3aa1ff" };
  }

  function categoryTitle(cat) {
    if (cat === "wb") return "Wildberries";
    if (cat === "yandex_split") return "Яндекс Сплит";
    if (cat === "ozon") return "Ozon рассрочка";
    if (cat === "tinkoff") return "Тинькофф Долями";
    return cat;
  }

  function tierIconPath(tierId) {
    // Returns inner SVG markup for the tier icon shown in the segment.
    if (tierId === "split_basic" || tierId === "split_improved") {
      return '<rect x="2" y="5" width="20" height="14" rx="3"/><path d="M2 10h20"/>';
    }
    if (tierId === "wb") {
      return '<path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/><path d="M3 6h18"/><path d="M16 10a4 4 0 0 1-8 0"/>';
    }
    if (tierId === "ozon") {
      return '<circle cx="12" cy="12" r="9"/><path d="M8 12l3 3 5-7"/>';
    }
    if (tierId === "tinkoff_dolyami") {
      return '<rect x="3" y="6" width="18" height="13" rx="3"/><line x1="9" y1="6" x2="9" y2="19"/><line x1="15" y1="6" x2="15" y2="19"/>';
    }
    return '<circle cx="12" cy="12" r="9"/>';
  }

  // --- Home: Category strip ---
  function renderCategoryStrip() {
    const strip = $("#cat-strip");
    if (!strip) return;
    strip.innerHTML = "";
    state.tiers.forEach((t) => {
      const count = state.catalog.filter((p) => p.tier === t.id).length;
      const vars = tierColorVars(t.color);
      const btn = document.createElement("button");
      btn.className = "cat-card";
      btn.type = "button";
      btn.style.setProperty("--cat-glow", vars.cardGlow);
      btn.style.setProperty("--cat-color", vars.dot);
      btn.innerHTML = `
        <span class="cat-card__icon" style="color:${vars.dot};background:${vars.dot.replace("rgb", "rgba").replace(")", ",0.16)").replace("#", "")}">
          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${tierIconPath(t.id)}</svg>
        </span>
        <div class="cat-card__body">
          <div class="cat-card__title">${escapeHTML(t.title)}</div>
          <div class="cat-card__meta">${escapeHTML(t.subtitle)} · ${count} тариф${count === 1 ? "" : "ов"}</div>
        </div>
        <svg class="cat-card__arrow" viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="9 18 15 12 9 6"/></svg>
      `;
      // Workaround for invalid rgba above: use direct rgba for tinted bg
      const iconEl = btn.querySelector(".cat-card__icon");
      const c = vars.dot;
      iconEl.style.background = hexToRgba(c, 0.16);
      iconEl.style.color = c;
      btn.addEventListener("click", () => {
        state.activeTier = t.id;
        renderTierSegment();
        renderAccountsList();
        showScreen("accounts");
      });
      strip.appendChild(btn);
    });
  }

  function hexToRgba(hex, alpha) {
    const v = hex.replace("#", "");
    const r = parseInt(v.substring(0, 2), 16);
    const g = parseInt(v.substring(2, 4), 16);
    const b = parseInt(v.substring(4, 6), 16);
    return `rgba(${r},${g},${b},${alpha})`;
  }

  // --- Home: Reviews carousel ---
  async function loadReviews() {
    if (state.reviewsLoaded) return;
    try {
      state.reviews = await api("/api/reviews");
      state.reviewsLoaded = true;
      renderReviews();
    } catch (e) {
      const list = $("#reviews-list");
      if (list) list.innerHTML = "";
    }
  }

  function renderReviews() {
    const list = $("#reviews-list");
    if (!list) return;
    list.innerHTML = "";
    state.reviews.forEach((r, idx) => {
      const card = document.createElement("div");
      card.className = "review";
      card.style.setProperty("--stagger", idx);
      const stars = "★".repeat(parseInt(r.rating, 10) || 5);
      card.innerHTML = `
        <div class="review__stars">${stars}</div>
        <p class="review__text">${escapeHTML(r.text)}</p>
        <div class="review__author">— ${escapeHTML(r.author)}</div>
      `;
      list.appendChild(card);
    });
  }

  // --- Accounts: Tier segment ---
  function renderTierSegment() {
    const seg = $("#tier-segment");
    seg.innerHTML = "";
    state.tiers.forEach((t) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "segment__btn";
      btn.setAttribute("data-tier", t.id);
      btn.innerHTML = `<span class="segment__icon"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${tierIconPath(t.id)}</svg></span>${escapeHTML(t.title)}<small>${escapeHTML(t.subtitle)}</small>`;
      const vars = tierColorVars(t.color);
      btn.style.setProperty("--seg-color", vars.segColor);
      btn.style.setProperty("--seg-glow", vars.segGlow);
      if (t.id === state.activeTier) btn.classList.add("segment__btn--active");
      btn.addEventListener("click", () => {
        state.activeTier = t.id;
        haptic("light");
        renderTierSegment();
        renderAccountsList();
      });
      seg.appendChild(btn);
    });
  }

  // How many preview "available accounts" we show per tier.
  const STATUS_VARIANTS = [
    { text: "Готов к заказу — прогрев 7+ дней", tone: "good" },
    { text: "Свежий, без активности",            tone: "good" },
    { text: "Прогретый, без блоков",             tone: "good" },
    { text: "Чистая история",                    tone: "good" },
    { text: "С привязанной симкой РФ",           tone: "good" },
    { text: "Проверен, без долгов",              tone: "good" },
  ];

  function pickStatus(seed) {
    let h = 0;
    for (let i = 0; i < seed.length; i++) h = (h * 131 + seed.charCodeAt(i)) | 0;
    return STATUS_VARIANTS[Math.abs(h) % STATUS_VARIANTS.length];
  }

  function renderAccountsList() {
    const list = $("#accounts-list");
    list.innerHTML = "";

    const tier = state.tiers.find((t) => t.id === state.activeTier);
    const products = state.catalog.filter((p) => p.tier === state.activeTier);
    const vars = tier ? tierColorVars(tier.color) : tierColorVars("blue");

    if (products.length === 0) {
      list.innerHTML = `
        <div class="empty">
          <span class="empty__icon">
            <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/>
              <line x1="3.27" y1="6.96" x2="12" y2="12.01"/>
              <line x1="12" y1="22.08" x2="12" y2="12"/>
            </svg>
          </span>
          <h3 class="empty__title">Нет в наличии</h3>
          <p class="empty__text">В этой категории сейчас нет доступных аккаунтов. Загляните позже.</p>
        </div>
      `;
      $("#accounts-counter").textContent = "Показано: 0 из 0";
      return;
    }

    // One card per product — clean, no inflated preview list (mobile-friendly).
    const cards = products.map((p) => {
      const key = p.id;
      if (!previewsByTier[key]) previewsByTier[key] = generatePreviewName(key);
      return { product: p, name: previewsByTier[key], seed: key };
    });

    $("#accounts-counter").textContent = `Показано: ${cards.length} из ${cards.length}`;

    cards.forEach(({ product, name, seed }, idx) => {
      const status = pickStatus(seed);
      const card = document.createElement("article");
      card.className = "account-card";
      card.style.setProperty("--card-glow", vars.cardGlow);
      card.style.setProperty("--stagger", idx);
      const highlightHtml = product.highlight
        ? `<span class="account-card__badge account-card__badge--${product.highlight}">${escapeHTML(product.highlight)}</span>`
        : "";
      card.innerHTML = `
        ${highlightHtml}
        <div class="account-card__name">${escapeHTML(name)}</div>
        <div class="account-card__body">
          <div class="account-card__col">
            <span class="account-card__label">Статус</span>
            <span class="account-card__value account-card__value--good">${escapeHTML(status.text)}</span>
          </div>
          <div class="account-card__col" style="align-items:flex-end;text-align:right">
            <span class="account-card__label">Лимит</span>
            <span class="account-card__limit">
              <span class="account-card__limit-dot" style="background:${vars.dot};box-shadow:0 0 6px ${vars.dot}"></span>
              ${(product.limit).toLocaleString("ru-RU")} ₽
            </span>
          </div>
          <div class="account-card__col">
            <span class="account-card__label">Цена</span>
            <span class="account-card__price">${fmtMoney(product.price)}</span>
          </div>
          <div style="align-self:end">
            <button class="account-card__buy" type="button">Купить</button>
          </div>
        </div>
        <hr class="account-card__divider"/>
        <span class="account-card__shield">
          <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
            <polyline points="9 12 11 14 15 10"/>
          </svg>
          Гарантия замены 24ч
        </span>
      `;
      card.querySelector(".account-card__buy").addEventListener("click", () => confirmPurchase(product, name));
      list.appendChild(card);
    });
  }

  // --- Purchase flow ---
  function confirmPurchase(product, displayName) {
    const balance = state.me ? state.me.balance : 0;
    const enough = balance >= product.price;
    const wrap = document.createElement("div");
    wrap.innerHTML = `
      <div class="dlg-title">${escapeHTML(product.title)} · ${escapeHTML(product.badge)}</div>
      <div class="dlg-sub">${escapeHTML(displayName)} · лимит ${fmtMoney(product.limit)}</div>
      <div class="dlg-price">${fmtMoney(product.price)}</div>
      <div class="dlg-sub">Баланс: <strong style="color:#fff">${fmtMoney(balance)}</strong></div>
      <div class="dlg-actions">
        <button class="dlg-btn" type="button" data-action="cancel">Отмена</button>
        <button class="dlg-btn dlg-btn--primary" type="button" data-action="ok">
          ${enough ? "Купить" : "Не хватает баланса"}
        </button>
      </div>
    `;
    const okBtn = wrap.querySelector('[data-action="ok"]');
    if (!enough) okBtn.disabled = true;

    wrap.querySelector('[data-action="cancel"]').addEventListener("click", closeModal);
    okBtn.addEventListener("click", async () => {
      okBtn.disabled = true;
      okBtn.textContent = "Покупаем…";
      try {
        haptic("light");
        const purchase = await api("/api/purchase", {
          method: "POST",
          body: { product_id: product.id },
        });
        state.me.balance = purchase.balance_after;
        setBalance(purchase.balance_after);
        renderAccount(purchase);
        haptic("ok");
      } catch (err) {
        haptic("err");
        if (err.status === 402) {
          showToast("Недостаточно баланса. Пополните баланс.", "error");
        } else if (err.status === 401) {
          showToast("Откройте магазин через Telegram, чтобы покупать.", "error");
        } else {
          showToast(err.message || "Ошибка покупки", "error");
        }
        okBtn.disabled = false;
        okBtn.textContent = "Купить";
      }
    });
    openModal(wrap);
  }

  function renderAccount(p) {
    const wrap = document.createElement("div");
    wrap.innerHTML = `
      <div class="dlg-title">✓ Аккаунт куплен</div>
      <div class="dlg-sub">${escapeHTML(categoryTitle(p.category))} · лимит ${fmtMoney(p.limit_rub)}</div>
      <div class="account-block">
        <div class="account-block__row">
          <div>
            <div class="account-block__label">ФИО</div>
            <div class="account-block__value">${escapeHTML(p.last_name)} ${escapeHTML(p.first_name)}</div>
          </div>
          <button class="account-block__copy" data-copy="${escapeHTML(p.last_name)} ${escapeHTML(p.first_name)}">Копировать</button>
        </div>
        <div class="account-block__row">
          <div>
            <div class="account-block__label">Логин</div>
            <div class="account-block__value">${escapeHTML(p.login)}</div>
          </div>
          <button class="account-block__copy" data-copy="${escapeHTML(p.login)}">Копировать</button>
        </div>
        <div class="account-block__row">
          <div>
            <div class="account-block__label">Пароль</div>
            <div class="account-block__value">${escapeHTML(p.password)}</div>
          </div>
          <button class="account-block__copy" data-copy="${escapeHTML(p.password)}">Копировать</button>
        </div>
      </div>
      <p class="dlg-sub" style="margin-top:12px">Данные также продублированы в чате с ботом и доступны в разделе «Заказы».</p>
    `;
    wrap.querySelectorAll(".account-block__copy").forEach((btn) => {
      btn.addEventListener("click", () => copyToClipboard(btn.getAttribute("data-copy") || ""));
    });
    openModal(wrap);
    state.purchases = [];
    loadOrders();
  }

  function copyToClipboard(text) {
    if (!text) return;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(
        () => showToast("Скопировано", "ok"),
        () => fallbackCopy(text)
      );
    } else fallbackCopy(text);
  }
  function fallbackCopy(text) {
    const ta = document.createElement("textarea");
    ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
    document.body.appendChild(ta); ta.focus(); ta.select();
    let ok = false;
    try { ok = document.execCommand("copy"); } catch (e) {}
    document.body.removeChild(ta);
    showToast(ok ? "Скопировано" : "Не удалось скопировать", ok ? "ok" : "error");
  }

  // --- FAQ screen ---
  async function loadFaq() {
    const list = $("#faq-list");
    try {
      state.faq = await api("/api/faq");
      state.faqLoaded = true;
      renderFaq();
    } catch (err) {
      list.innerHTML = `<div class="empty"><h3 class="empty__title">Не удалось загрузить</h3><p class="empty__text">${escapeHTML(err.message || "")}</p></div>`;
    }
  }

  function renderFaq(filterCategory) {
    const list = $("#faq-list");
    list.innerHTML = "";
    const items = filterCategory && filterCategory !== "all"
      ? state.faq.filter((f) => f.category === filterCategory)
      : state.faq;

    // Chips: categories + "all"
    const chips = $("#faq-chips");
    if (chips && !chips.dataset.bound) {
      const allCats = ["all", ...Array.from(new Set(state.faq.map((f) => f.category)))];
      chips.innerHTML = "";
      allCats.forEach((cat) => {
        const c = document.createElement("button");
        c.className = "chip" + (cat === (filterCategory || "all") ? " chip--active" : "");
        c.type = "button";
        c.textContent = cat === "all" ? "Все" : cat;
        c.addEventListener("click", () => {
          $$(".chip", chips).forEach((x) => x.classList.remove("chip--active"));
          c.classList.add("chip--active");
          renderFaq(cat === "all" ? null : cat);
        });
        chips.appendChild(c);
      });
      chips.dataset.bound = "1";
    }

    items.forEach((f, idx) => {
      const card = document.createElement("details");
      card.className = "faq-item";
      card.style.setProperty("--stagger", idx);
      card.innerHTML = `
        <summary>
          <span class="faq-item__cat">${escapeHTML(f.category)}</span>
          <span class="faq-item__title">${escapeHTML(f.title)}</span>
          <span class="faq-item__chev">
            <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <polyline points="6 9 12 15 18 9"/>
            </svg>
          </span>
        </summary>
        <div class="faq-item__body">${escapeHTML(f.body).replace(/\n/g, "<br/>")}</div>
      `;
      list.appendChild(card);
    });
  }

  // --- Orders screen ---
  async function loadOrders() {
    const list = $("#orders-list");
    if (state.purchases.length === 0) {
      list.innerHTML = `
        <div class="skel skel--order"></div>
        <div class="skel skel--order"></div>
        <div class="skel skel--order"></div>
      `;
    }
    try {
      state.purchases = await api("/api/purchases");
      renderOrders();
    } catch (err) {
      if (err.status === 401) {
        list.innerHTML = `
          <div class="empty">
            <span class="empty__icon">
              <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <rect x="3" y="11" width="18" height="11" rx="2" ry="2"/>
                <path d="M7 11V7a5 5 0 0 1 10 0v4"/>
              </svg>
            </span>
            <h3 class="empty__title">Откройте через Telegram</h3>
            <p class="empty__text">История заказов видна только в Telegram. Откройте бота и нажмите кнопку «Магазин».</p>
          </div>
        `;
        return;
      }
      list.innerHTML = `<div class="empty"><h3 class="empty__title">Не удалось загрузить</h3><p class="empty__text">${escapeHTML(err.message || "")}</p></div>`;
    }
  }

  function renderOrders() {
    const list = $("#orders-list");
    list.innerHTML = "";
    if (state.purchases.length === 0) {
      list.innerHTML = `
        <div class="empty">
          <span class="empty__icon">
            <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/>
              <path d="M3 6h18"/>
              <path d="M16 10a4 4 0 0 1-8 0"/>
            </svg>
          </span>
          <h3 class="empty__title">Заказов пока нет</h3>
          <p class="empty__text">Купите первый аккаунт — он появится здесь и будет доступен для копирования.</p>
          <button class="cta cta--primary" type="button" data-go="accounts">
            <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/></svg>
            Купить аккаунты
          </button>
        </div>
      `;
      list.querySelector("[data-go]").addEventListener("click", () => showScreen("accounts"));
      return;
    }
    state.purchases.forEach((p, idx) => {
      const card = document.createElement("article");
      card.className = "order";
      card.style.setProperty("--stagger", idx);
      const title = categoryTitle(p.category);
      const dt = formatDate(p.created_at);
      card.innerHTML = `
        <div class="order__head">
          <span class="order__title">${escapeHTML(title)}</span>
          <span class="order__limit">Лимит ${fmtMoney(p.limit_rub)}</span>
        </div>
        <div class="order__details">
          <div class="order__row">
            <span class="order__label">ФИО</span>
            <span class="order__value">${escapeHTML(p.last_name)} ${escapeHTML(p.first_name)}</span>
            <button class="order__copy" data-copy="${escapeHTML(p.last_name)} ${escapeHTML(p.first_name)}" type="button">Копировать</button>
          </div>
          <div class="order__row">
            <span class="order__label">Логин</span>
            <span class="order__value">${escapeHTML(p.login)}</span>
            <button class="order__copy" data-copy="${escapeHTML(p.login)}" type="button">Копировать</button>
          </div>
          <div class="order__row">
            <span class="order__label">Пароль</span>
            <span class="order__value">${escapeHTML(p.password)}</span>
            <button class="order__copy" data-copy="${escapeHTML(p.password)}" type="button">Копировать</button>
          </div>
        </div>
        <div class="order__footer">
          <span class="order__date">${dt}</span>
          <span class="order__price">${fmtMoney(p.price_rub)}</span>
        </div>
      `;
      card.querySelectorAll(".order__copy").forEach((btn) => {
        btn.addEventListener("click", () => copyToClipboard(btn.getAttribute("data-copy") || ""));
      });
      list.appendChild(card);
    });
  }

  function formatDate(iso) {
    try {
      const d = new Date(iso.replace(" ", "T") + "Z");
      if (isNaN(d.getTime())) return iso;
      return d.toLocaleString("ru-RU", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
    } catch (e) { return iso; }
  }

  // --- Topup screen ---
  function bindTopup() {
    const input = $("#topup-amount");
    const label = $("#topup-amount-label");
    const tonAmount = $("#topup-amount-ton");
    const tonRateLabel = $("#topup-ton-rate");
    const methodTon = $("#topup-method-ton");
    const methodManual = $("#topup-method-manual");
    const goBtn = $("#topup-go");

    state.topupMethod = "ton";

    function tonRate() {
      return (state.me && state.me.ton_rub_rate) || 400;
    }
    function selectMethod(name) {
      state.topupMethod = name;
      if (methodTon) methodTon.classList.toggle("method--selected", name === "ton");
      if (methodManual) methodManual.classList.toggle("method--selected", name === "manual");
      updateLabel();
    }

    const updateLabel = () => {
      const v = Math.max(0, parseInt(input.value, 10) || 0);
      state.topupAmount = v;
      if (state.topupMethod === "ton") {
        label.innerHTML = `Оплатить ${fmtMoney(v)}`;
      } else {
        label.innerHTML = `Написать на ${fmtMoney(v)}`;
      }
      if (tonAmount) {
        const t = (v / tonRate()).toFixed(2);
        tonAmount.textContent = `≈ ${t} TON`;
      }
      if (tonRateLabel) tonRateLabel.textContent = `1 TON ≈ ${fmtMoney(tonRate())}`;
      $$(".topup-quick__btn").forEach((b) => {
        b.classList.toggle("topup-quick__btn--active", parseInt(b.getAttribute("data-amount"), 10) === v);
      });
    };

    input.addEventListener("input", updateLabel);
    $$(".topup-quick__btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        input.value = btn.getAttribute("data-amount");
        haptic("light");
        updateLabel();
      });
    });
    if (methodTon) methodTon.addEventListener("click", () => { haptic("light"); selectMethod("ton"); });
    if (methodManual) methodManual.addEventListener("click", () => { haptic("light"); selectMethod("manual"); });

    if (state.me && state.me.ton_enabled === false && methodTon) {
      methodTon.style.display = "none";
      selectMethod("manual");
    } else {
      selectMethod("ton");
    }
    updateLabel();

    goBtn.addEventListener("click", async () => {
      const amount = state.topupAmount || 0;
      if (amount < 100) {
        showToast("Введите сумму от 100 ₽", "error");
        return;
      }
      if (state.topupMethod === "ton") {
        goBtn.disabled = true;
        const oldHtml = goBtn.innerHTML;
        goBtn.innerHTML = '<span>Создаём счёт…</span>';
        try {
          const inv = await api("/api/topup/ton", { method: "POST", body: JSON.stringify({ amount_rub: amount }) });
          if (tg && tg.openTelegramLink) {
            try { tg.openTelegramLink(inv.pay_url); return; } catch (e) {}
          }
          window.open(inv.pay_url, "_blank");
        } catch (err) {
          showToast(err.message || "Не удалось создать счёт", "error");
        } finally {
          goBtn.disabled = false;
          goBtn.innerHTML = oldHtml;
        }
        return;
      }
      const handle = (state.me && state.me.owner_username) || "vikysenkas";
      const url = `https://t.me/${handle}?text=${encodeURIComponent(`Привет! Хочу пополнить баланс на ${amount} ₽`)}`;
      if (tg && tg.openTelegramLink) {
        try { tg.openTelegramLink(url); return; } catch (e) {}
      }
      window.open(url, "_blank");
    });
  }

  // --- Help FAB ---
  function bindHelp() {
    $("#help-fab").addEventListener("click", () => {
      const handle = (state.me && state.me.owner_username) || "vikysenkas";
      const wrap = document.createElement("div");
      wrap.innerHTML = `
        <div class="dlg-title">Нужна помощь?</div>
        <div class="dlg-sub">Поддержка 24/7 — пишите владельцу. Отвечает быстро.</div>
        <div class="dlg-actions">
          <button class="dlg-btn" type="button" data-action="cancel">Закрыть</button>
          <button class="dlg-btn dlg-btn--primary" type="button" data-action="ok">Написать @${escapeHTML(handle)}</button>
        </div>
      `;
      wrap.querySelector('[data-action="cancel"]').addEventListener("click", closeModal);
      wrap.querySelector('[data-action="ok"]').addEventListener("click", () => {
        const url = `https://t.me/${handle}`;
        if (tg && tg.openTelegramLink) { try { tg.openTelegramLink(url); closeModal(); return; } catch (e) {} }
        window.open(url, "_blank");
        closeModal();
      });
      openModal(wrap);
    });
  }

  function bindTabs() {
    $$(".tabbar__btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.getAttribute("data-screen");
        if (target) showScreen(target);
      });
    });
    $$("[data-go]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.getAttribute("data-go");
        if (target) showScreen(target);
      });
    });
    $("#balance-pill").addEventListener("click", () => showScreen("topup"));
    const ref = $("#orders-refresh");
    if (ref) ref.addEventListener("click", () => { state.purchases = []; loadOrders(); });
  }

  function bindModal() {
    document.addEventListener("click", (e) => {
      const t = e.target;
      if (t && t.matches && t.matches("[data-close]")) closeModal();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeModal();
    });
  }

  function escapeHTML(str) {
    return String(str).replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    })[c]);
  }

  function readScreenFromURL() {
    const params = new URLSearchParams(location.search);
    const screen = params.get("screen");
    const tier = params.get("tier");
    if (screen && SCREEN_LIST.includes(screen)) {
      state.activeScreen = screen;
    }
    if (tier) {
      state.activeTier = tier;
      state.activeScreen = "accounts";
    }
  }

  async function loadMe() {
    try {
      state.me = await api("/api/me");
      setBalance(state.me.balance);
      setOwnerHandle(state.me.owner_username);
    } catch (err) {
      state.me = null;
      setBalance(0);
      $("#balance-amount").textContent = "— ₽";
    }
    renderHome();
  }

  async function loadCatalogAndTiers() {
    const [catalog, tiers] = await Promise.all([
      api("/api/catalog").catch(() => []),
      api("/api/tiers").catch(() => []),
    ]);
    state.catalog = catalog || [];
    state.tiers = tiers || [];
    // Ensure activeTier exists in the available list (otherwise pick first).
    if (state.tiers.length && !state.tiers.some((t) => t.id === state.activeTier)) {
      state.activeTier = state.tiers[0].id;
    }
    renderTierSegment();
    renderAccountsList();
    renderCategoryStrip();
  }

  async function bootstrap() {
    bindTabs();
    bindModal();
    bindHelp();
    bindTopup();
    readScreenFromURL();
    await loadCatalogAndTiers();
    await loadMe();
    loadReviews();
    showScreen(state.activeScreen);
  }

  document.addEventListener("DOMContentLoaded", bootstrap);
})();
