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

  // --- State ---
  const state = {
    catalog: [],
    tiers: [],
    manuals: [],
    purchases: [],
    me: null,
    activeScreen: "home",
    activeTier: "split_basic",
    pendingPurchase: null,
    topupAmount: 3000,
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
    // Stable PRNG based on the seed (string) so the list doesn't reshuffle every render.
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
    $("#balance-amount").textContent = fmtMoney(value);
  }

  function setOwnerHandle(handle) {
    const el = $("#owner-handle");
    if (el && handle) el.textContent = handle;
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
    state.activeScreen = name;
    $$(".screen").forEach((el) => {
      el.hidden = el.getAttribute("data-screen") !== name;
    });
    $$(".tabbar__btn").forEach((btn) => {
      btn.classList.toggle("tabbar__btn--active", btn.getAttribute("data-screen") === name);
    });
    // Lazy-load data per screen
    if (name === "manuals" && state.manuals.length === 0) loadManuals();
    if (name === "orders") loadOrders();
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
  }

  // --- Accounts screen ---
  function tierColorVars(color) {
    if (color === "purple")
      return { segColor: "rgba(185,100,255,0.55)", segGlow: "rgba(185,100,255,0.4)", cardGlow: "rgba(185,100,255,0.10)", dot: "#b964ff" };
    if (color === "pink")
      return { segColor: "rgba(255,109,196,0.55)", segGlow: "rgba(255,109,196,0.4)", cardGlow: "rgba(255,109,196,0.10)", dot: "#ff6dc4" };
    return { segColor: "rgba(58,161,255,0.55)", segGlow: "rgba(58,161,255,0.4)", cardGlow: "rgba(58,161,255,0.10)", dot: "#3aa1ff" };
  }

  function renderTierSegment() {
    const seg = $("#tier-segment");
    seg.innerHTML = "";
    state.tiers.forEach((t) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "segment__btn";
      btn.setAttribute("data-tier", t.id);
      btn.innerHTML = `${t.title}<small>${t.subtitle}</small>`;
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
  // Tuned so each tier shows ~20–30 cards — enough to feel alive,
  // few enough to scroll comfortably on mobile.
  const TIER_PREVIEW_COUNT = {
    split_basic: 20,     // 5 products × 4 previews each
    split_improved: 24,  // 6 products × 4 previews each
    wb: 20,              // 5 products × 4 previews each
  };

  const STATUS_VARIANTS = [
    { text: "Готов к заказу — пассивный прогрев",   tone: "good" },
    { text: "Свежий, без активности",                tone: "good" },
    { text: "Прогретый 7+ дней",                     tone: "good" },
    { text: "Чистая история, нет блоков",            tone: "good" },
    { text: "С привязанной симкой РФ",               tone: "good" },
    { text: "Без долгов, проверен",                  tone: "good" },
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
            <svg viewBox="0 0 24 24" width="32" height="32" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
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

    // Build a stable list of preview cards with multiple slots per product so the
    // user sees 10–17 "available accounts" per category (matches @worksplit_bot style).
    const total = TIER_PREVIEW_COUNT[state.activeTier] || 12;
    const perProduct = Math.max(1, Math.ceil(total / products.length));
    const cards = [];
    products.forEach((p) => {
      for (let i = 1; i <= perProduct && cards.length < total; i++) {
        const key = `${p.id}-${i}`;
        if (!previewsByTier[key]) previewsByTier[key] = generatePreviewName(key);
        cards.push({ product: p, name: previewsByTier[key], seed: key });
      }
    });

    $("#accounts-counter").textContent = `Показано: ${cards.length} из ${cards.length}`;

    cards.forEach(({ product, name, seed }) => {
      const status = pickStatus(seed);
      const card = document.createElement("article");
      card.className = "account-card";
      card.style.setProperty("--card-glow", vars.cardGlow);
      card.innerHTML = `
        <div class="account-card__name">${name}</div>
        <div class="account-card__body">
          <div class="account-card__col">
            <span class="account-card__label">Статус:</span>
            <span class="account-card__value account-card__value--good">${status.text}</span>
          </div>
          <div class="account-card__col" style="align-items:flex-end;text-align:right">
            <span class="account-card__label">${product.title === "Wildberries" ? "Лимит" : "Сплит"}:</span>
            <span class="account-card__limit">
              <span class="account-card__limit-dot" style="background:${vars.dot};box-shadow:0 0 6px ${vars.dot}"></span>
              ${product.limit.toLocaleString("ru-RU")} RUB
            </span>
          </div>
          <div class="account-card__col">
            <span class="account-card__label">Цена:</span>
            <span class="account-card__price">${fmtMoney(product.price)}</span>
          </div>
          <div style="align-self:end">
            <button class="account-card__buy" type="button">Купить</button>
          </div>
        </div>
        <hr class="account-card__divider"/>
        <span class="account-card__shield">
          <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
            <polyline points="9 12 11 14 15 10"/>
          </svg>
          Гарантия возврата / замены при фроде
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
      <div class="dlg-title">${product.title} · ${product.badge}</div>
      <div class="dlg-sub">${displayName} · лимит ${fmtMoney(product.limit)}</div>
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
          showToast("Недостаточно баланса. Пополните у владельца.", "error");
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
      <div class="dlg-sub">${p.category === "wb" ? "Wildberries" : "Яндекс Сплит"} · лимит ${fmtMoney(p.limit_rub)}</div>
      <div class="account-block">
        <div class="account-block__row">
          <div>
            <div class="account-block__label">ФИО</div>
            <div class="account-block__value">${p.last_name} ${p.first_name}</div>
          </div>
          <button class="account-block__copy" data-copy="${p.last_name} ${p.first_name}">Копировать</button>
        </div>
        <div class="account-block__row">
          <div>
            <div class="account-block__label">Логин</div>
            <div class="account-block__value">${p.login}</div>
          </div>
          <button class="account-block__copy" data-copy="${p.login}">Копировать</button>
        </div>
        <div class="account-block__row">
          <div>
            <div class="account-block__label">Пароль</div>
            <div class="account-block__value">${p.password}</div>
          </div>
          <button class="account-block__copy" data-copy="${p.password}">Копировать</button>
        </div>
      </div>
      <p class="dlg-sub" style="margin-top:14px">Данные также продублированы в чате с ботом и доступны в разделе «Заказы».</p>
    `;
    wrap.querySelectorAll(".account-block__copy").forEach((btn) => {
      btn.addEventListener("click", () => copyToClipboard(btn.getAttribute("data-copy") || ""));
    });
    openModal(wrap);
    // Refresh orders list in the background so the new purchase appears.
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

  // --- Manuals screen ---
  async function loadManuals() {
    const list = $("#manuals-list");
    list.innerHTML = `<div class="empty"><span class="empty__icon">…</span><p class="empty__text">Загружаем…</p></div>`;
    try {
      state.manuals = await api("/api/manuals");
      renderManuals();
    } catch (err) {
      list.innerHTML = `<div class="empty"><h3 class="empty__title">Не удалось загрузить</h3><p class="empty__text">${err.message || ""}</p></div>`;
    }
  }
  function renderManuals() {
    const list = $("#manuals-list");
    list.innerHTML = "";
    if (state.manuals.length === 0) {
      list.innerHTML = `
        <div class="empty">
          <span class="empty__icon">
            <svg viewBox="0 0 24 24" width="32" height="32" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/>
              <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>
            </svg>
          </span>
          <h3 class="empty__title">Мануалы пока пусты</h3>
          <p class="empty__text">Загляните позже — раздел обновляется.</p>
        </div>
      `;
      return;
    }
    state.manuals.forEach((m) => {
      const a = document.createElement("a");
      a.className = "manual";
      a.href = m.url;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      a.innerHTML = `
        <span class="manual__icon">
          <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/>
            <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>
          </svg>
        </span>
        <span class="manual__body">
          <span class="manual__title">${escapeHTML(m.title)}</span>
          <span class="manual__meta">${escapeHTML(m.url)}</span>
        </span>
        <span class="manual__arrow">
          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <polyline points="9 18 15 12 9 6"/>
          </svg>
        </span>
      `;
      a.addEventListener("click", (e) => {
        if (tg && tg.openLink) {
          e.preventDefault();
          try { tg.openLink(m.url); } catch (err) { window.open(m.url, "_blank"); }
        }
      });
      list.appendChild(a);
    });
  }

  // --- Orders screen ---
  async function loadOrders() {
    const list = $("#orders-list");
    if (state.purchases.length === 0) {
      list.innerHTML = `<div class="empty"><span class="empty__icon">…</span><p class="empty__text">Загружаем…</p></div>`;
    }
    try {
      state.purchases = await api("/api/purchases");
      renderOrders();
    } catch (err) {
      if (err.status === 401) {
        if (tg) {
          list.innerHTML = `
            <div class="empty">
              <span class="empty__icon">
                <svg viewBox="0 0 24 24" width="32" height="32" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <path d="M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0z"/>
                  <path d="M12 8v4l3 2"/>
                </svg>
              </span>
              <h3 class="empty__title">Сессия не валидна</h3>
              <p class="empty__text">Обновите страницу или откройте магазин заново через кнопку «Магазин» в чате с ботом.</p>
              <button class="cta cta--primary" id="orders-retry" type="button">Обновить</button>
            </div>
          `;
          const retry = document.getElementById("orders-retry");
          if (retry) retry.addEventListener("click", () => { state.purchases = []; loadOrders(); });
        } else {
          list.innerHTML = `
            <div class="empty">
              <span class="empty__icon">
                <svg viewBox="0 0 24 24" width="32" height="32" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <rect x="3" y="11" width="18" height="11" rx="2" ry="2"/>
                  <path d="M7 11V7a5 5 0 0 1 10 0v4"/>
                </svg>
              </span>
              <h3 class="empty__title">Откройте через Telegram</h3>
              <p class="empty__text">История заказов видна в приложении Telegram. Откройте бота @splitovabot и нажмите кнопку «Магазин».</p>
            </div>
          `;
        }
        return;
      }
      list.innerHTML = `<div class="empty"><h3 class="empty__title">Не удалось загрузить</h3><p class="empty__text">${err.message || ""}</p></div>`;
    }
  }
  function renderOrders() {
    const list = $("#orders-list");
    list.innerHTML = "";
    if (state.purchases.length === 0) {
      list.innerHTML = `
        <div class="empty">
          <span class="empty__icon">
            <svg viewBox="0 0 24 24" width="32" height="32" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/>
              <path d="M3 6h18"/>
              <path d="M16 10a4 4 0 0 1-8 0"/>
            </svg>
          </span>
          <h3 class="empty__title">Заказов пока нет</h3>
          <p class="empty__text">Купите первый аккаунт — он появится здесь и будет доступен для копирования.</p>
          <button class="cta cta--primary" type="button" data-go="accounts">
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/></svg>
            Купить аккаунты
          </button>
        </div>
      `;
      list.querySelector("[data-go]").addEventListener("click", () => showScreen("accounts"));
      return;
    }
    state.purchases.forEach((p) => {
      const card = document.createElement("article");
      card.className = "order";
      const title = p.category === "wb" ? "Wildberries" : "Яндекс Сплит";
      const dt = formatDate(p.created_at);
      card.innerHTML = `
        <div class="order__head">
          <span class="order__title">${title}</span>
          <span class="order__limit">Лимит ${fmtMoney(p.limit_rub)}</span>
        </div>
        <div class="order__details">
          <div class="order__row">
            <span class="order__label">ФИО</span>
            <span class="order__value">${p.last_name} ${p.first_name}</span>
            <button class="order__copy" data-copy="${p.last_name} ${p.first_name}" type="button">Копировать</button>
          </div>
          <div class="order__row">
            <span class="order__label">Логин</span>
            <span class="order__value">${p.login}</span>
            <button class="order__copy" data-copy="${p.login}" type="button">Копировать</button>
          </div>
          <div class="order__row">
            <span class="order__label">Пароль</span>
            <span class="order__value">${p.password}</span>
            <button class="order__copy" data-copy="${p.password}" type="button">Копировать</button>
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

    // Hide TON option if backend disabled it.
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
          <button class="dlg-btn dlg-btn--primary" type="button" data-action="ok">Написать @${handle}</button>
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
    // Quick action plates on home
    $$("[data-go]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.getAttribute("data-go");
        if (target) showScreen(target);
      });
    });
    // Balance pill → topup
    $("#balance-pill").addEventListener("click", () => showScreen("topup"));
    // Orders refresh
    $("#orders-refresh").addEventListener("click", () => { state.purchases = []; loadOrders(); });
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
    if (screen && ["home","accounts","manuals","orders","topup"].includes(screen)) {
      state.activeScreen = screen;
    }
    if (tier && ["split_basic","split_improved","wb"].includes(tier)) {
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
    renderTierSegment();
    renderAccountsList();
  }

  async function bootstrap() {
    bindTabs();
    bindModal();
    bindHelp();
    bindTopup();
    readScreenFromURL();
    await loadCatalogAndTiers();
    await loadMe();
    showScreen(state.activeScreen);
  }

  document.addEventListener("DOMContentLoaded", bootstrap);
})();
