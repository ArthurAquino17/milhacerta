let currentKind = "flight";

const form = document.querySelector("#search-form");
const resultsSection = document.querySelector("#results");
const offerList = document.querySelector("#offer-list");
const toast = document.querySelector("#toast");
let currentMetaPayload = null;
let airportMap = null;
let airportLayer = null;
let currentAirports = [];
let airportMarkers = [];
let awardCatalog = [];
let cardCatalog = [];
let valueProgramCatalog = [];
let hotelProgramCatalog = [];
let hotelPropertyCatalog = [];
let selectedHotelProgram = null;
let selectedHotelProperty = null;
let lastCardCpmResult = null;
let walletItems = [];
const PROFILE_STORAGE_KEY = "milhacerta_profile";
const PROFILE_SESSION_KEY = "milhacerta_profile_session";
const FINA_USERS_KEY = "fina.web.users.v2";
const FINA_SESSION_KEY = "fina.web.session.v2";
let activeProfile = sessionStorage.getItem(PROFILE_SESSION_KEY) || localStorage.getItem(PROFILE_STORAGE_KEY) || "Principal";
let knownProfiles = [];
let syncingFinaUser = false;
const appTabs = ["painel", "comparar-agora", "buscar", "metabuscadores", "glossario", "geracao-valor", "decisao", "compras", "cartoes", "catalogos", "mapa", "hoteis", "financas", "transferir", "scraper", "operacao"];

const bookingPrograms = {
  smiles: { name: "Smiles", url: "https://www.smiles.com.br/", params: "origin={origin}&destination={destination}&departureDate={date}&adults={travelers}" },
  latam_pass: { name: "LATAM Pass", url: "https://www.latamairlines.com/br/pt", params: "origin={origin}&destination={destination}&outbound={date}&adults={travelers}&redemption=true" },
  azul_fidelidade: { name: "Azul Fidelidade", url: "https://www.voeazul.com.br/br/pt/home", params: "origin={origin}&destination={destination}&departure={date}&adults={travelers}&points=true" },
  british_airways_club: { name: "British Airways Club", url: "https://www.britishairways.com/travel/redeem/execclub/_gf/en_gb", params: "eId=111083&origin={origin}&destination={destination}&departureDate={date}&adults={travelers}" },
  executive_club: { name: "British Airways Executive Club", url: "https://www.britishairways.com/travel/redeem/execclub/_gf/en_gb", params: "eId=111083&origin={origin}&destination={destination}&departureDate={date}&adults={travelers}" },
  iberia_plus: { name: "Iberia Plus", url: "https://www.iberia.com/br/iberiaplus/use-avios/", params: "origin={origin}&destination={destination}&departureDate={date}&adults={travelers}" },
  iberia_club: { name: "Iberia Club", url: "https://www.iberia.com/br/iberiaplus/use-avios/", params: "origin={origin}&destination={destination}&departureDate={date}&adults={travelers}" },
  qatar_privilege_club: { name: "Qatar Privilege Club", url: "https://www.qatarairways.com/pt-br/Privilege-Club.html", params: "from={origin}&to={destination}&departure={date}&adults={travelers}" },
  finnair_plus: { name: "Finnair Plus", url: "https://www.finnair.com/br-en/finnair-plus/use-avios", params: "origin={origin}&destination={destination}&departure={date}&adults={travelers}" },
};

const airportAliases = {
  "SAO PAULO": "GRU",
  "RIO DE JANEIRO": "GIG",
  "RECIFE": "REC",
  "SALVADOR": "SSA",
  "FORTALEZA": "FOR",
  "BRASILIA": "BSB",
  "BELO HORIZONTE": "CNF",
  "CURITIBA": "CWB",
  "PORTO ALEGRE": "POA",
  "FLORIANOPOLIS": "FLN",
  "NATAL": "NAT",
  "MACEIO": "MCZ",
  "VITORIA": "VIX",
  "GOIANIA": "GYN",
  "CUIABA": "CGB",
  "FOZ DO IGUACU": "IGU",
  "LISBOA": "LIS",
  "MADRID": "MAD",
  "PARIS": "CDG",
  "AMSTERDAM": "AMS",
  "ROMA": "FCO",
  "MILAO": "MXP",
  "LONDRES": "LHR",
  "MIAMI": "MIA",
  "NOVA YORK": "JFK",
  "NEW YORK": "JFK",
  "ORLANDO": "MCO",
  "BUENOS AIRES": "EZE",
  "SANTIAGO": "SCL",
  "LIMA": "LIM",
  "BOGOTA": "BOG",
  "DOHA": "DOH",
  "DUBAI": "DXB",
};

document.querySelector("#travel-date").min = new Date().toISOString().split("T")[0];
document.querySelector("#return-date").min = new Date().toISOString().split("T")[0];
document.querySelector("#meta-departure").min = new Date().toISOString().split("T")[0];
document.querySelector("#meta-return").min = new Date().toISOString().split("T")[0];
document.querySelector("#promotion-start").value = new Date().toISOString().split("T")[0];
document.querySelector("#promotion-end").value = new Date(Date.now() + 3 * 86400000).toISOString().split("T")[0];

function activateAppTab(targetId, options = {}) {
  const normalizedId = targetId === "results" ? "buscar" : targetId;
  if (!appTabs.includes(normalizedId)) return false;
  document.body.classList.add("tabs-ready");
  document.querySelectorAll(".app-tab-panel").forEach((section) => {
    const isActive = section.id === normalizedId || (section.id === "results" && normalizedId === "buscar" && !section.classList.contains("hidden"));
    section.classList.toggle("active", isActive);
  });
  document.querySelectorAll('a[href^="#"]').forEach((link) => {
    const linkTarget = link.getAttribute("href").slice(1);
    link.classList.toggle("active", linkTarget === normalizedId || (linkTarget === "results" && normalizedId === "buscar"));
  });
  if (options.push) history.pushState(null, "", `#${normalizedId}`);
  if (options.scroll !== false) window.scrollTo({ top: 0, behavior: options.instant ? "auto" : "smooth" });
  return true;
}

function initializeAppTabs() {
  [...appTabs, "results"].forEach((id) => document.getElementById(id)?.classList.add("app-tab-panel"));
  document.querySelectorAll('a[href^="#"]').forEach((link) => {
    link.addEventListener("click", (event) => {
      const targetId = link.getAttribute("href").slice(1);
      if (!appTabs.includes(targetId)) return;
      event.preventDefault();
      activateAppTab(targetId, { push: true });
    });
  });
  const initial = window.location.hash.slice(1);
  activateAppTab(appTabs.includes(initial) ? initial : "painel", { instant: true, scroll: false });
  window.addEventListener("popstate", () => {
    const target = window.location.hash.slice(1);
    activateAppTab(appTabs.includes(target) ? target : "painel", { instant: true, scroll: false });
  });
}

initializeAppTabs();

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((item) => item.classList.remove("active"));
    tab.classList.add("active");
    currentKind = tab.dataset.kind;
    document.querySelectorAll(".flight-only").forEach((item) => item.classList.toggle("hidden", currentKind === "hotel"));
    document.querySelector("#destination").placeholder = currentKind === "hotel" ? "Cidade ou hotel" : "Recife, REC";
    syncScraperFormFromMainSearch(false);
  });
});

document.querySelector(".swap").addEventListener("click", () => {
  const origin = document.querySelector("#origin");
  const destination = document.querySelector("#destination");
  [origin.value, destination.value] = [destination.value, origin.value];
});

document.querySelector("#quick-compare-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await runQuickCompare();
});

document.querySelector("#quick-use-meta").addEventListener("click", () => {
  activateAppTab("metabuscadores", { push: true });
  toast.textContent = "Monte a pesquisa e use Verificar automaticamente. O melhor preco volta para a comparacao.";
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 4500);
});

document.querySelector("#wallet-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
  payload.profile = activeProfile;
  const response = await fetch("/api/wallet", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    toast.textContent = data.error || "Nao foi possivel salvar saldo.";
    toast.classList.add("show");
    setTimeout(() => toast.classList.remove("show"), 3500);
    return;
  }
  event.currentTarget.reset();
  await loadWallet();
  await loadDailyAlerts();
});

document.querySelector("#profile-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
  const created = await createProfile(payload);
  if (!created) return;
  event.currentTarget.reset();
});

document.querySelector("#profile-login-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
  const logged = await loginProfile(payload);
  if (logged) event.currentTarget.reset();
});

document.querySelector("#quick-add-profile").addEventListener("click", async () => {
  const name = window.prompt("Nome do novo usuario:");
  if (!name) return;
  await createProfile({ name, username: name });
});

document.querySelector("#active-profile").addEventListener("change", async (event) => {
  if (event.target.value === "__new__") {
    const name = window.prompt("Nome do novo perfil ou usuario:");
    if (name) {
      await createProfile(name);
      return;
    }
    event.target.value = activeProfile;
    return;
  }
  activeProfile = event.target.value || "Principal";
  rememberActiveProfile(activeProfile);
  document.querySelector("#wallet-profile").value = activeProfile;
  await loadWallet();
});

document.querySelector("#auth-create-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
  const created = await createSharedUser(payload);
  if (!created) {
    if (hasUnlockedProfile()) updateAuthGate();
    return;
  }
  event.currentTarget.reset();
  setAuthGateVisible(false);
});

document.querySelector("#auth-login-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
  const logged = await loginSharedUser(payload);
  if (!logged) {
    if (hasUnlockedProfile()) updateAuthGate();
    return;
  }
  event.currentTarget.reset();
  setAuthGateVisible(false);
});

document.querySelector("#refresh-wallet").addEventListener("click", loadWallet);
document.querySelector("#refresh-history").addEventListener("click", loadDailyHistory);
document.querySelector("#refresh-alerts").addEventListener("click", loadDailyAlerts);
document.querySelector("#history-filter-form")?.addEventListener("submit", (event) => {
  event.preventDefault();
  loadDailyHistory();
});
document.querySelector("#alert-settings-form")?.addEventListener("submit", saveAlertSettings);
document.querySelector("#export-backup")?.addEventListener("click", downloadBackup);
document.querySelector("#download-backup-secondary")?.addEventListener("click", downloadBackup);
document.querySelector("#import-backup")?.addEventListener("click", () => document.querySelector("#backup-file")?.click());
document.querySelector("#backup-file")?.addEventListener("change", importBackupFile);
document.querySelector("#refresh-system-about")?.addEventListener("click", loadSystemAbout);
document.querySelector("#refresh-release-checklist")?.addEventListener("click", loadReleaseChecklist);
document.querySelector("#refresh-seats-presets")?.addEventListener("click", loadSeatsPresets);
document.querySelector("#open-data-dir")?.addEventListener("click", openDataDir);
document.querySelector("#shutdown-app")?.addEventListener("click", shutdownApp);
document.querySelector("#refresh-system-logs")?.addEventListener("click", loadSystemLogs);
document.querySelector("#rename-profile")?.addEventListener("click", renameActiveProfile);
document.querySelector("#delete-profile")?.addEventListener("click", deleteActiveProfile);
document.querySelector("#check-updates")?.addEventListener("click", checkUpdates);
document.querySelector("#reinstall-bot-browser")?.addEventListener("click", reinstallBotBrowser);

async function runQuickCompare() {
  const form = document.querySelector("#quick-compare-form");
  const result = document.querySelector("#quick-result");
  const formData = new FormData(form);
  const quotes = [...document.querySelectorAll(".quick-quote-row")].map((row) => ({
    program: row.querySelector(".quick-program").value,
    miles_required: row.querySelector(".quick-miles").value,
    pricing_model: row.querySelector(".quick-model").value,
    fees: row.querySelector(".quick-fees").value,
  })).filter((item) => item.program && Number(item.miles_required) > 0);
  const payload = { ...Object.fromEntries(formData.entries()), quotes, save_history: true };
  result.className = "quick-result loading-result";
  result.innerHTML = "Comparando dinheiro, estimativa e milhas reais...";
  const response = await fetch("/api/daily/compare", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!response.ok) {
    result.className = "quick-result error-result";
    result.innerHTML = `<h3>Nao foi possivel comparar</h3><p>${escapeHtml(data.error)}</p>`;
    return;
  }
  renderQuickCompare(data, result);
  await loadDailyHistory();
}

function renderQuickCompare(data, element) {
  const money = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
  element.className = `quick-result ${data.best_option ? "ready" : "empty"}`;
  element.innerHTML = `
    <p class="result-label">COMPARACAO RAPIDA</p>
    <h3>${data.best_option ? `${escapeHtml(data.best_option.program)} lidera` : "Use a estimativa automatica"}</h3>
    <div class="quick-summary">
      <div><span>Dinheiro</span><strong>${money.format(data.cash_price)}</strong></div>
      <div><span>Estimativa</span><strong>${data.estimated_miles.toLocaleString("pt-BR")} milhas</strong></div>
    </div>
    <div class="quick-options">${data.options.map((item) => `<article><span>${escapeHtml(item.label)}</span><strong>${escapeHtml(item.program)}</strong><p>${item.miles_required.toLocaleString("pt-BR")} milhas · ${item.value_cpm.toFixed(2)} cpm · taxas ${money.format(item.fees)}</p></article>`).join("") || "<p>Nenhuma cotacao real informada.</p>"}</div>
    ${renderPlaybook(data.playbook)}
    <div class="warnings"><p>${escapeHtml(data.recommendation)}</p></div>
  `;
  renderAwardTablePanel(data.table_estimates || []);
}

function renderPlaybook(playbook) {
  if (!playbook) return "";
  const opportunities = (playbook.opportunities || []).slice(0, 3);
  const warnings = (playbook.warnings || []).slice(0, 3);
  const actions = (playbook.next_actions || []).slice(0, 3);
  const funnel = (playbook.funnel || []).slice(0, 5);
  const funnelHtml = funnel.length
    ? `<div class="playbook-funnel">${funnel.map((item) => `<span class="${item.status === "ready" ? "ready" : "verify"}">${escapeHtml(item.label)}</span>`).join("")}</div>`
    : "";
  return `
    <div class="playbook-panel">
      <p class="result-label">PLAYBOOK</p>
      ${funnelHtml}
      ${opportunities.length ? `<div class="playbook-list">${opportunities.map((item) => `<p><strong>${escapeHtml(item.title)}</strong>${item.viable === false ? " - revisar conta" : ""}<span>${escapeHtml(item.detail)}</span></p>`).join("")}</div>` : ""}
      ${warnings.length ? `<div class="playbook-warnings">${warnings.map((item) => `<p>${escapeHtml(item)}</p>`).join("")}</div>` : ""}
      ${actions.length ? `<ol class="playbook-actions">${actions.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ol>` : ""}
    </div>
  `;
}

function renderAwardTablePanel(items) {
  const panel = document.querySelector("#award-table-panel");
  if (!panel) return;
  if (!items.length) {
    panel.innerHTML = "";
    return;
  }
  panel.innerHTML = `
    <div class="panel-title"><p class="eyebrow">TABELAS FIXAS E DINAMICAS</p><span>Referencias locais para checar se a cotacao faz sentido</span></div>
    <div class="award-table-scroll"><table class="award-table">
      <thead><tr><th>Programa</th><th>Dinamica estimada</th><th>Faixa dinamica</th><th>Tabela fixa/ref.</th><th>Faixa fixa</th></tr></thead>
      <tbody>${items.map((item) => `
        <tr>
          <td><strong>${escapeHtml(item.name)}</strong><span>${escapeHtml(item.own_airline)}</span></td>
          <td>${Number(item.dynamic.miles_required).toLocaleString("pt-BR")}</td>
          <td>${Number(item.dynamic.low).toLocaleString("pt-BR")} - ${Number(item.dynamic.high).toLocaleString("pt-BR")}</td>
          <td>${Number(item.fixed.miles_required).toLocaleString("pt-BR")}</td>
          <td>${Number(item.fixed.low).toLocaleString("pt-BR")} - ${Number(item.fixed.high).toLocaleString("pt-BR")}</td>
        </tr>
      `).join("")}</tbody>
    </table></div>
  `;
}

function rememberActiveProfile(profileName) {
  activeProfile = profileName || "Principal";
  localStorage.setItem(PROFILE_STORAGE_KEY, activeProfile);
  sessionStorage.setItem(PROFILE_SESSION_KEY, activeProfile);
}

function isRealLocalUser(profile) {
  if (!profile || !profile.name) return false;
  const name = String(profile.name).trim();
  const username = String(profile.username || "").trim();
  const email = String(profile.email || "").trim();
  return name !== "Principal" || Boolean(email) || Boolean(profile.has_password) || (username && username !== "Principal");
}

function hasUnlockedProfile() {
  const finaUser = readFinaCurrentUser();
  if (!finaUser) return false;
  const profile = knownProfiles.find((item) => {
    const sameEmail = finaUser.email && String(item.email || "").toLowerCase() === finaUser.email;
    const sameName = String(item.name || "").toLowerCase() === finaUser.name.toLowerCase();
    return sameEmail || sameName;
  });
  if (profile && isRealLocalUser(profile)) {
    rememberActiveProfile(profile.name);
    return true;
  }
  return false;
}

function setAuthMessage(message, isError = false) {
  const status = document.querySelector("#auth-status");
  if (!status) return;
  status.textContent = message || "";
  status.classList.toggle("error", Boolean(isError));
}

function setAuthGateVisible(visible) {
  const screen = document.querySelector("#auth-screen");
  if (!screen) return;
  screen.hidden = !visible;
  document.body.classList.toggle("auth-required", visible);
  if (!visible) {
    setAuthMessage("");
    window.MilhaFinanceRefresh?.();
  }
  if (visible) {
    const hasFinaUsers = finaUsers().length > 0;
    setAuthMessage(hasFinaUsers ? "Entre com seu usuario local para abrir o MilhaCerta." : "Crie o usuario local que sera usado no MilhaCerta.");
    document.querySelector("#auth-create-form")?.querySelector("input")?.focus();
  }
}

function updateAuthGate() {
  setAuthGateVisible(!hasUnlockedProfile());
}

function readFinaCurrentUser() {
  const users = finaUsers();
  if (!Array.isArray(users) || !users.length) return null;
  const sessionUserId = sessionStorage.getItem(FINA_SESSION_KEY);
  if (!sessionUserId) return null;
  const user = users.find((item) => item.id === sessionUserId);
  if (!user?.name && !user?.email) return null;
  return {
    name: String(user.name || user.email || "Fina").trim().slice(0, 40),
    username: String(user.name || user.email || "fina").trim().slice(0, 40),
    email: String(user.email || "").trim().toLowerCase(),
  };
}

function finaUsers() {
  const users = safeJson(localStorage.getItem(FINA_USERS_KEY), []);
  return Array.isArray(users) ? users : [];
}

function saveFinaUsers(users) {
  localStorage.setItem(FINA_USERS_KEY, JSON.stringify(users));
}

async function createSharedUser(payload) {
  const name = String(payload.name || "").trim().slice(0, 40);
  const email = String(payload.email || "").trim().toLowerCase();
  const password = String(payload.password || "");
  if (hasUnlockedProfile()) {
    setAuthGateVisible(false);
    return true;
  }
  if (!name || !email || !password) {
    setAuthMessage("Informe nome, email e senha.", true);
    return false;
  }
  if (password.length < 6) {
    setAuthMessage("A senha deve ter pelo menos 6 caracteres.", true);
    return false;
  }
  const users = finaUsers();
  const existingUser = users.find((user) => String(user.email || "").toLowerCase() === email);
  if (existingUser) {
    const loginForm = document.querySelector("#auth-login-form");
    if (loginForm?.elements.identifier) loginForm.elements.identifier.value = email;
    if (sessionStorage.getItem(FINA_SESSION_KEY) === existingUser.id) {
      await ensureMilhaProfileForFinaUser({
        name: String(existingUser.name || existingUser.email || name).trim().slice(0, 40),
        email: String(existingUser.email || email).trim().toLowerCase(),
      });
      setAuthGateVisible(false);
      return true;
    }
    setAuthMessage("Esse email ja existe. Informe a senha em Ja tenho usuario e clique em Entrar.", true);
    loginForm?.elements.password?.focus();
    return false;
  }
  const user = {
    id: uuid(),
    name,
    email,
    passwordHash: await hashFinaPassword(password),
    createdAt: new Date().toISOString(),
  };
  users.push(user);
  saveFinaUsers(users);
  sessionStorage.setItem(FINA_SESSION_KEY, user.id);
  return ensureMilhaProfileForFinaUser({ name, email });
}

async function loginSharedUser(payload) {
  const identifier = String(payload.identifier || payload.email || "").trim().toLowerCase();
  const password = String(payload.password || "");
  if (!identifier || !password) {
    setAuthMessage("Informe usuario/email e senha.", true);
    return false;
  }
  const user = finaUsers().find((item) => {
    return String(item.email || "").toLowerCase() === identifier || String(item.name || "").toLowerCase() === identifier;
  });
  if (!user) {
    setAuthMessage("Usuario local nao encontrado. Crie o usuario primeiro.", true);
    return false;
  }
  const passwordHash = await hashFinaPassword(password);
  if (user.passwordHash && user.passwordHash !== passwordHash) {
    setAuthMessage("Senha incorreta.", true);
    return false;
  }
  sessionStorage.setItem(FINA_SESSION_KEY, user.id);
  return ensureMilhaProfileForFinaUser({
    name: String(user.name || user.email || "Fina").trim().slice(0, 40),
    email: String(user.email || "").trim().toLowerCase(),
  });
}

async function ensureMilhaProfileForFinaUser(finaUser) {
  const profile = await createProfile({
    name: finaUser.name,
    username: finaUser.name,
    email: finaUser.email,
  });
  if (!profile) return false;
  await loadProfiles();
  updateAuthGate();
  return true;
}

function uuid() {
  if (window.crypto && typeof window.crypto.randomUUID === "function") return window.crypto.randomUUID();
  return `id-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

async function hashFinaPassword(password) {
  const data = new TextEncoder().encode(password);
  if (window.crypto?.subtle) {
    const digest = await window.crypto.subtle.digest("SHA-256", data);
    return Array.from(new Uint8Array(digest)).map((byte) => byte.toString(16).padStart(2, "0")).join("");
  }
  let hash = 0;
  for (const char of password) hash = (hash << 5) - hash + char.charCodeAt(0);
  return String(hash);
}

async function syncFinaUserProfile() {
  if (syncingFinaUser) return false;
  const finaUser = readFinaCurrentUser();
  if (!finaUser) return false;
  const matchedProfile = knownProfiles.find((profile) => {
    const sameEmail = finaUser.email && String(profile.email || "").toLowerCase() === finaUser.email;
    const sameName = String(profile.name || "").toLowerCase() === finaUser.name.toLowerCase();
    const sameUsername = String(profile.username || "").toLowerCase() === finaUser.username.toLowerCase();
    return sameEmail || sameName || sameUsername;
  });
  if (matchedProfile && isRealLocalUser(matchedProfile)) {
    rememberActiveProfile(matchedProfile.name);
    return true;
  }
  syncingFinaUser = true;
  try {
    const response = await fetch("/api/profiles", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(finaUser),
    });
    const profile = await response.json().catch(() => ({}));
    if (!response.ok || !profile.name) return false;
    knownProfiles = [...knownProfiles.filter((item) => item.name !== profile.name), profile];
    rememberActiveProfile(profile.name);
    return true;
  } finally {
    syncingFinaUser = false;
  }
}

async function loadProfiles() {
  const response = await fetch("/api/profiles");
  const data = await response.json();
  const profiles = data.profiles || [{ name: "Principal" }];
  knownProfiles = profiles;
  await syncFinaUserProfile();
  const currentProfile = knownProfiles.find((profile) => profile.name === activeProfile);
  if (!currentProfile || !isRealLocalUser(currentProfile)) {
    const savedName = localStorage.getItem(PROFILE_STORAGE_KEY);
    const savedProfile = knownProfiles.find((profile) => profile.name === savedName && isRealLocalUser(profile));
    const firstRealProfile = knownProfiles.find(isRealLocalUser);
    if (savedProfile || firstRealProfile) {
      rememberActiveProfile((savedProfile || firstRealProfile).name);
    } else if (!currentProfile) {
      activeProfile = knownProfiles[0]?.name || "Principal";
    }
  }
  const select = document.querySelector("#active-profile");
  select.innerHTML = `${knownProfiles.map((profile) => `<option value="${escapeHtml(profile.name)}">${escapeHtml(profile.name)}</option>`).join("")}<option value="__new__">+ Criar novo perfil</option>`;
  select.value = activeProfile;
  document.querySelector("#wallet-profile").value = activeProfile;
  updateAuthGate();
}

async function createProfile(input) {
  const payload = typeof input === "string" ? { name: input } : { ...(input || {}) };
  const cleanName = String(payload.name || "").trim();
  if (!cleanName) return false;
  payload.name = cleanName;
  const response = await fetch("/api/profiles", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message = data.error || "Nao foi possivel criar o perfil.";
    setAuthMessage(message, true);
    toast.textContent = message;
    toast.classList.add("show");
    setTimeout(() => toast.classList.remove("show"), 3500);
    return false;
  }
  activeProfile = data.name || cleanName;
  rememberActiveProfile(activeProfile);
  await loadProfiles();
  await loadWallet();
  toast.textContent = `Perfil ${activeProfile} selecionado.`;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
  return true;
}

async function loginProfile(payload) {
  const response = await fetch("/api/profiles/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message = data.error || "Nao foi possivel entrar.";
    setAuthMessage(message, true);
    toast.textContent = message;
    toast.classList.add("show");
    setTimeout(() => toast.classList.remove("show"), 3500);
    return false;
  }
  activeProfile = data.name;
  rememberActiveProfile(activeProfile);
  await loadProfiles();
  await loadWallet();
  toast.textContent = `Usuario ${activeProfile} selecionado.`;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
  return true;
}

async function renameActiveProfile() {
  if (activeProfile === "Principal") {
    toast.textContent = "O perfil Principal nao pode ser renomeado.";
    toast.classList.add("show");
    setTimeout(() => toast.classList.remove("show"), 3000);
    return;
  }
  const name = window.prompt("Novo nome do perfil:", activeProfile);
  if (!name || name === activeProfile) return;
  const response = await fetch(`/api/profiles/${encodeURIComponent(activeProfile)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    toast.textContent = data.error || "Nao foi possivel renomear o perfil.";
  } else {
    activeProfile = data.name;
    rememberActiveProfile(activeProfile);
    await loadProfiles();
    await loadWallet();
    toast.textContent = "Perfil renomeado.";
  }
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
}

async function deleteActiveProfile() {
  if (activeProfile === "Principal") {
    toast.textContent = "O perfil Principal nao pode ser excluido.";
    toast.classList.add("show");
    setTimeout(() => toast.classList.remove("show"), 3000);
    return;
  }
  const deleteWallet = window.confirm(`Excluir o perfil ${activeProfile} e todos os saldos dele?`);
  if (!deleteWallet) return;
  const response = await fetch(`/api/profiles/${encodeURIComponent(activeProfile)}?delete_wallet=true`, { method: "DELETE" });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    toast.textContent = data.error || "Nao foi possivel excluir o perfil.";
  } else {
    activeProfile = "Principal";
    rememberActiveProfile(activeProfile);
    await loadProfiles();
    await loadWallet();
    toast.textContent = "Perfil excluido.";
  }
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
}

async function loadWallet() {
  const response = await fetch(`/api/wallet?${new URLSearchParams({ profile: activeProfile })}`);
  const data = await response.json();
  walletItems = data.items || [];
  renderWalletSummary(data);
  document.querySelector("#wallet-list").innerHTML = walletItems.map((item) => {
    const details = [
      walletTypeLabel(item.account_type),
      `${Number(item.miles).toLocaleString("pt-BR")} pontos/milhas`,
      item.expires_on ? `vence ${escapeHtml(item.expires_on)}` : null,
      Number(item.cost_cpm) > 0 ? `custo ${Number(item.cost_cpm).toFixed(2)} cpm` : null,
    ].filter(Boolean).join(" · ");
    return `<div class="wallet-entry">
      <div>
        <strong>${escapeHtml(item.program)}</strong>
        <span>${details}</span>
      </div>
      <button type="button" onclick="deleteWalletItem('${item.id}')">Excluir</button>
    </div>`;
  }).join("") || "<p>Nenhum saldo real salvo neste perfil.</p>";
  renderProgramBalanceBoard();
  updateProgramCatalogPanel();
  renderAppDashboard();
}

function renderWalletSummary(data) {
  const summary = document.querySelector("#wallet-summary");
  if (!summary) return;
  const totals = data.totals_by_type || {};
  const chips = Object.entries(totals).map(([type, total]) => `<span>${walletTypeLabel(type)}: ${Number(total).toLocaleString("pt-BR")}</span>`).join("");
  summary.innerHTML = `<strong>Perfil atual: ${escapeHtml(activeProfile)}</strong><p>Total salvo: ${Number(data.total_miles || 0).toLocaleString("pt-BR")} pontos/milhas</p><div>${chips || "<span>Sem saldos</span>"}</div>`;
}

function renderAppDashboard() {
  const kpis = document.querySelector("#app-dashboard-kpis");
  const insights = document.querySelector("#app-dashboard-insights");
  if (!kpis && !insights) return;
  const financeData = window.MilhaCertaFinanceCards || {};
  const totalMiles = walletItems.reduce((sum, item) => sum + Number(item.miles || 0), 0);
  const expiring = walletItems.filter((item) => item.expires_on).length;
  const financeCards = Array.isArray(financeData.cards) ? financeData.cards : [];
  const monthlyCardSpend = Number(financeData.totalSpend || 0);
  if (kpis) {
    kpis.innerHTML = [
      ["Saldo salvo", totalMiles.toLocaleString("pt-BR"), `${walletItems.length} saldo(s)`],
      ["Vencimentos", String(expiring), "com data cadastrada"],
      ["Cartoes financeiros", String(financeCards.length), monthlyCardSpend ? new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" }).format(monthlyCardSpend) : "sem fatura"],
      ["Catalogo cartoes", String(cardCatalog.length), "base local"],
      ["Programas", String(awardCatalog.length), "tabelas e parceiros"],
      ["Geracao valor", String(valueProgramCatalog.length), "itens carregados"],
    ].map(([label, value, hint]) => `<article><span>${escapeHtml(label)}</span><strong>${escapeHtml(value)}</strong><small>${escapeHtml(hint)}</small></article>`).join("");
  }
  if (insights) {
    const next = [];
    if (!walletItems.length) next.push(["Saldo real", "Cadastre saldo no fluxo financeiro/importacao para o motor usar saldo e custo medio."]);
    if (!financeCards.length) next.push(["Cartoes", "Cadastre cartoes em Financas para usar fatura real no CPM."]);
    if (monthlyCardSpend > 0) next.push(["CPM", "Use a fatura real no calculo de cartao antes de transferir pontos."]);
    if (awardCatalog.length) next.push(["Decisao", "Escolha programa e tabela para preencher saldo, milhas e referencia."]);
    next.push(["Operacao", "Use backup antes de grandes importacoes ou limpeza de dados."]);
    insights.innerHTML = next.slice(0, 6).map(([label, text]) => `<div><strong>${escapeHtml(label)}</strong><span>${escapeHtml(text)}</span></div>`).join("");
  }
}

function walletTypeLabel(type) {
  const labels = { program: "Programa aereo", bank: "Banco/cartao", flexible: "Pontos flexiveis", hotel: "Hotel", card: "Cartao" };
  return labels[type] || "Saldo";
}

async function deleteWalletItem(id) {
  const response = await fetch(`/api/wallet/${id}`, { method: "DELETE" });
  if (response.ok) {
    await loadWallet();
    await loadDailyAlerts();
  }
}

async function downloadBackup() {
  const response = await fetch("/api/system/backup");
  const data = await response.json();
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `milhacerta-backup-${new Date().toISOString().slice(0, 10)}.json`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
  const status = document.querySelector("#backup-status");
  if (status) status.textContent = `Backup exportado com ${data.wallet?.length || 0} saldo(s), ${data.daily_comparisons?.length || 0} comparacao(oes) e ${data.promotions?.length || 0} promocao(oes).`;
}

async function importBackupFile(event) {
  const file = event.target.files?.[0];
  if (!file) return;
  try {
    const payload = JSON.parse(await file.text());
    const response = await fetch("/api/system/backup/import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Backup invalido.");
    const status = document.querySelector("#backup-status");
    if (status) status.textContent = `Backup importado: ${data.imported.wallet} saldo(s), ${data.imported.daily_comparisons} comparacao(oes), ${data.imported.promotions || 0} promocao(oes).`;
    await loadProfiles();
    await loadWallet();
    await loadDailyHistory();
    await loadDailyAlerts();
  } catch (error) {
    toast.textContent = error.message || "Nao foi possivel importar o backup.";
    toast.classList.add("show");
    setTimeout(() => toast.classList.remove("show"), 4000);
  } finally {
    event.target.value = "";
  }
}

async function loadSystemAbout() {
  const target = document.querySelector("#system-about");
  if (!target) return;
  const response = await fetch("/api/system/about");
  const data = await response.json();
  target.innerHTML = `
    <div><strong>Versao</strong><span>${escapeHtml(data.version)} · ${escapeHtml(data.build_target)}</span></div>
    <div><strong>Python</strong><span>${escapeHtml(data.python.version)}</span></div>
    <div><strong>Dados</strong><span>${escapeHtml(data.storage.data_dir)}</span></div>
    <div><strong>Cartoes</strong><span>${Number(data.cards_database?.count || 0).toLocaleString("pt-BR")} na base · ${escapeHtml(data.cards_database?.path || "")}</span></div>
    <div><strong>Bases</strong><span>${Number(data.data_sources.airports_total || 0).toLocaleString("pt-BR")} aeroportos · ${Number(data.data_sources.airlines_total || 0).toLocaleString("pt-BR")} companhias</span></div>
    <div><strong>Pacotes</strong><span>Flask ${escapeHtml(data.packages.flask || "-")} · PyInstaller ${escapeHtml(data.packages.pyinstaller || "-")} · Playwright ${escapeHtml(data.packages.playwright || "-")}</span></div>
    <div class="${data.bot?.ready ? "bot-ready" : "bot-missing"}"><strong>${data.bot?.ready ? "Bot instalado" : "Bot indisponivel"}</strong><span>${escapeHtml(botStatusText(data.bot))}</span></div>
  `;
}

function botStatusText(bot) {
  if (!bot) return "Status nao informado.";
  if (!bot.enabled) return "Playwright nao esta instalado.";
  if (!bot.browser_installed) return "Chromium do Playwright nao encontrado.";
  return `Playwright pronto com Chromium (${(bot.browser?.chromium || []).join(", ") || "detectado"}).`;
}

async function loadReleaseChecklist() {
  const target = document.querySelector("#release-checklist");
  if (!target) return;
  const response = await fetch("/api/system/release-checklist");
  const data = await response.json();
  const installers = (data.installers || []).map((item) => `<div><strong>${escapeHtml(item.name)}</strong><span>${Number(item.bytes).toLocaleString("pt-BR")} bytes · SHA256 ${escapeHtml(item.sha256 || "-")}</span></div>`).join("");
  target.innerHTML = `${installers}${(data.items || []).map((item) => `<div><strong>${escapeHtml(item.label)}</strong><span>${escapeHtml(item.command)}</span></div>`).join("")}`;
}

async function openDataDir() {
  const response = await fetch("/api/system/open-data-dir", { method: "POST" });
  toast.textContent = response.ok ? "Pasta de dados aberta." : "Nao foi possivel abrir a pasta de dados.";
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
}

async function shutdownApp() {
  const response = await fetch("/api/system/shutdown", { method: "POST" });
  toast.textContent = response.ok ? "MilhaCerta sera encerrado." : "Nao foi possivel encerrar o processo.";
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
}

async function loadSystemLogs() {
  const target = document.querySelector("#system-logs");
  if (!target) return;
  const response = await fetch("/api/system/logs");
  const data = await response.json();
  target.innerHTML = `<strong>${escapeHtml(data.path || "logs")}</strong>${(data.entries || []).slice(-12).map((item) => `<p>${escapeHtml(item)}</p>`).join("") || "<p>Nenhuma linha de log registrada.</p>"}`;
}

async function checkUpdates() {
  const target = document.querySelector("#update-status");
  if (!target) return;
  target.textContent = "Consultando atualizacao...";
  const response = await fetch("/api/system/update-check");
  const data = await response.json();
  if (!response.ok) {
    target.textContent = data.error || "Nao foi possivel verificar atualizacao.";
  } else if (!data.configured) {
    target.textContent = data.message;
  } else if (data.update_available) {
    target.innerHTML = `Nova versao ${escapeHtml(data.latest_version)} disponivel. ${data.download_url ? `<a href="${data.download_url}" target="_blank" rel="noopener noreferrer">Baixar</a>` : ""}`;
  } else {
    target.textContent = `Versao atual ${data.current_version}. Nenhuma atualizacao encontrada.`;
  }
}

async function reinstallBotBrowser() {
  const target = document.querySelector("#update-status");
  if (target) target.textContent = "Reinstalando navegador Chromium do bot...";
  const response = await fetch("/api/integrations/bot/reinstall-browser", { method: "POST" });
  const data = await response.json();
  if (!response.ok) {
    if (target) target.textContent = data.error || "Nao foi possivel reinstalar o navegador do bot.";
    return;
  }
  if (target) target.textContent = "Navegador do bot reinstalado.";
  await loadSystemAbout();
}

async function loadSeatsPresets() {
  const target = document.querySelector("#seats-preset-grid");
  if (!target) return;
  const date = document.querySelector("#meta-departure")?.value || document.querySelector("#booking-date")?.value || "";
  const travelers = document.querySelector('#meta-form [name="travelers"]')?.value || document.querySelector("#booking-travelers")?.value || "1";
  const response = await fetch(`/api/seats-aero/presets?${new URLSearchParams({ departure_date: date, travelers })}`);
  const data = await response.json();
  target.innerHTML = (data.items || []).map((item) => `
    <article>
      <span>${escapeHtml(item.origin)} -> ${escapeHtml(item.destination)} · ${escapeHtml(item.cabin)}</span>
      <strong>${escapeHtml(item.name)}</strong>
      <p>${escapeHtml(item.note)}</p>
      <small>${item.airlines.map(escapeHtml).join(", ")}</small>
      <a href="${item.url}" target="_blank" rel="noopener noreferrer">Abrir preset</a>
    </article>
  `).join("") || "<p>Nenhum preset carregado.</p>";
}

async function loadAwardCatalog() {
  const response = await fetch("/api/award-tables");
  const data = await response.json();
  awardCatalog = data.programs || [];
  populateDecisionPrograms();
  renderCompanyTables();
  renderProgramBalanceBoard();
  updateProgramCatalogPanel();
  renderValuePrograms();
  renderAppDashboard();
}

function populateDecisionPrograms() {
  const select = document.querySelector("#decision-program");
  if (!select) return;
  select.innerHTML = `<option value="">Estimativa geral</option>${awardCatalog
    .sort((a, b) => a.name.localeCompare(b.name, "pt-BR"))
    .map((program) => `<option value="${escapeHtml(program.program)}">${escapeHtml(program.name)} - ${escapeHtml(program.own_airline || "programa")}</option>`)
    .join("")}`;
}

function selectedAwardProgram() {
  const programId = document.querySelector("#decision-program")?.value;
  return awardCatalog.find((program) => program.program === programId) || null;
}

function walletForProgram(program) {
  if (!program) return null;
  const keys = [program.program, program.name, program.own_airline].map(normalizeText);
  return walletItems.find((item) => {
    const value = normalizeText(item.program);
    return keys.some((key) => key && (value === key || value.includes(key) || key.includes(value)));
  }) || null;
}

function normalizeText(value) {
  return String(value || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
}

async function loadValuePrograms() {
  const grid = document.querySelector("#value-program-grid");
  if (!grid) return;
  grid.innerHTML = "<p>Carregando caminhos de geracao de valor...</p>";
  const response = await fetch("/api/knowledge");
  const data = await response.json();
  valueProgramCatalog = data.value_generation?.program_value_paths || [];
  renderValuePrograms();
  renderAppDashboard();
}

document.querySelector("#value-program-form")?.addEventListener("submit", (event) => {
  event.preventDefault();
  renderValuePrograms();
});
document.querySelector("#value-program-query")?.addEventListener("input", renderValuePrograms);
document.querySelector("#value-program-filter")?.addEventListener("change", renderValuePrograms);

function renderValuePrograms() {
  const grid = document.querySelector("#value-program-grid");
  if (!grid) return;
  const query = normalizeText(document.querySelector("#value-program-query")?.value || "");
  const filter = document.querySelector("#value-program-filter")?.value || "";
  const items = valueProgramCatalog.filter((item) => {
    const paths = item.paths || [];
    const haystack = normalizeText(`${item.program} ${paths.join(" ")}`);
    if (query && !haystack.includes(query)) return false;
    if (!filter) return true;
    const terms = {
      flight: ["voar", "latam", "gol", "azul", "star alliance", "oneworld", "skyteam", "parceir"],
      transfer: ["transfer", "livelo", "esfera", "membership", "banco", "cartao", "ihg", "marriott", "all"],
      hotel: ["hotel", "hoteis", "booking", "rocketmiles", "kaligo", "marriott", "hyatt", "ihg", "all"],
      extra: ["shopping", "locadora", "alugar", "carro", "viator", "duty free", "uber", "combustivel", "cruzeiro", "clube"],
    }[filter] || [];
    return terms.some((term) => haystack.includes(term));
  });
  grid.innerHTML = items.map(renderValueProgramCard).join("") || "<p>Nenhum caminho encontrado para esse filtro.</p>";
}

function renderValueProgramCard(item) {
  const table = awardCatalog.find((program) => normalizeText(program.name) === normalizeText(item.program) || normalizeText(program.name).includes(normalizeText(item.program)) || normalizeText(item.program).includes(normalizeText(program.name)));
  const actions = table ? `<button type="button" onclick="useCatalogProgram('${escapeHtml(table.program)}')">Usar no motor</button><button type="button" onclick="prepareValueProgramSearch('${escapeHtml(table.program)}')">Buscar passagem</button>` : "";
  return `<article class="value-program-card">
    <div><span>${table ? escapeHtml(table.own_airline || "programa") : "programa"}</span><h3>${escapeHtml(item.program)}</h3></div>
    <ul>${(item.paths || []).map((path) => `<li>${escapeHtml(path)}</li>`).join("")}</ul>
    <div class="value-program-actions">${actions}</div>
  </article>`;
}

function prepareValueProgramSearch(programId) {
  const program = awardCatalog.find((item) => item.program === programId);
  if (!program) return;
  const decisionSelect = document.querySelector("#decision-program");
  if (decisionSelect) decisionSelect.value = program.program;
  const metaKind = document.querySelector("#meta-kind");
  if (metaKind) {
    metaKind.value = "award";
    metaKind.dispatchEvent(new Event("change", { bubbles: true }));
  }
  syncBookingDefaults();
  updateProgramCatalogPanel();
  activateAppTab("metabuscadores", { push: true });
  toast.textContent = `Pesquisa award preparada para ${program.name}.`;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
}

async function loadDailyHistory() {
  const form = document.querySelector("#history-filter-form");
  const params = new URLSearchParams({ limit: "12" });
  if (form) {
    const values = new FormData(form);
    ["route", "program", "date_from", "date_to"].forEach((key) => {
      const value = values.get(key);
      if (value) params.set(key, value);
    });
  }
  const response = await fetch(`/api/daily/history?${params}`);
  const data = await response.json();
  document.querySelector("#daily-history-list").innerHTML = data.items.map((item) => {
    const meta = [
      Number(item.cash_price).toLocaleString("pt-BR", { style: "currency", currency: "BRL" }),
      item.best_option ? escapeHtml(item.best_option.program) : "sem cotacao real",
      item.travel_date ? escapeHtml(item.travel_date) : null,
    ].filter(Boolean).join(" · ");
    return `<div class="history-entry">
      <div>
        <strong>${escapeHtml(item.route || "Comparacao")}</strong>
        <span>${meta}</span>
      </div>
      <div class="mini-actions">
        <button type="button" onclick="editDailyHistory('${escapeHtml(item.id)}')">Editar</button>
        <button type="button" onclick="deleteDailyHistory('${escapeHtml(item.id)}')">Excluir</button>
      </div>
    </div>`;
  }).join("") || "<p>Nenhuma comparacao salva.</p>";
}

async function loadDailyAlerts() {
  const response = await fetch("/api/alerts");
  const data = await response.json();
  renderAlertSettings(data.settings || {});
  document.querySelector("#daily-alert-list").innerHTML = data.alerts.map((item) => `<div class="alert-entry alert-${escapeHtml(item.severity || "alerta")}"><strong>${escapeHtml(item.severity || "alerta")}</strong><span>${escapeHtml(item.message)}</span></div>`).join("") || "<p>Nenhum alerta urgente.</p>";
}

function renderAlertSettings(settings) {
  const form = document.querySelector("#alert-settings-form");
  if (!form || form.dataset.loaded) return;
  form.elements.wallet_days.value = settings.wallet_days || 60;
  form.elements.promotion_days.value = settings.promotion_days || 3;
  form.elements.enabled.checked = settings.enabled !== false;
  form.dataset.loaded = "1";
}

async function saveAlertSettings(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const payload = Object.fromEntries(new FormData(form).entries());
  payload.enabled = form.elements.enabled.checked;
  const response = await fetch("/api/alert-settings", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!response.ok) {
    toast.textContent = data.error || "Nao foi possivel salvar alertas.";
  } else {
    toast.textContent = "Alertas atualizados.";
    form.dataset.loaded = "";
    await loadDailyAlerts();
  }
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
}

async function editDailyHistory(id) {
  const route = window.prompt("Rota/descricao da comparacao:");
  if (route === null) return;
  const response = await fetch(`/api/daily/history/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ route }),
  });
  if (response.ok) await loadDailyHistory();
}

async function deleteDailyHistory(id) {
  const response = await fetch(`/api/daily/history/${id}`, { method: "DELETE" });
  if (response.ok) await loadDailyHistory();
}
async function loadOffers() {
  offerList.innerHTML = '<div class="loading">Buscando melhores oportunidades...</div>';
  resultsSection.classList.remove("hidden");
  activateAppTab("buscar", { push: true, scroll: false });
  if (currentKind === "flight") {
    await loadLiveFlights();
    await searchRouteAirlines(document.querySelector("#origin").value, document.querySelector("#destination").value);
    resultsSection.scrollIntoView({ behavior: "smooth" });
    return;
  }
  const params = new URLSearchParams({
    kind: currentKind,
    origin: currentKind === "hotel" ? "" : document.querySelector("#origin").value,
    destination: document.querySelector("#destination").value,
    sort: document.querySelector("#sort").value,
  });
  const response = await fetch(`/api/offers?${params}`);
  const data = await response.json();
  offerList.innerHTML = data.offers.length ? data.offers.map(renderOffer).join("") : `<p>${escapeHtml(data.message || "Nenhuma oferta encontrada.")}</p>`;
  if (currentKind !== "hotel") {
    await searchRouteAirlines(document.querySelector("#origin").value, document.querySelector("#destination").value);
  }
  resultsSection.scrollIntoView({ behavior: "smooth" });
}

async function loadLiveFlights() {
  const payload = {
    origin: document.querySelector("#origin").value.trim(),
    destination: document.querySelector("#destination").value.trim(),
    outbound_date: document.querySelector("#travel-date").value,
    return_date: document.querySelector("#return-date").value,
    adults: document.querySelector("#travelers").value,
    travel_class: document.querySelector("#travel-class").value,
    currency: "BRL",
    non_stop: document.querySelector("#flight-stops").value === "nonstop",
  };
  try {
    const response = await fetch("/api/flights/search", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    const data = await response.json();
    if (!response.ok) {
      offerList.innerHTML = renderFlightFallback(data, data.error || "Google Flights nao conseguiu comparar agora.");
      return;
    }
    if (!data.flights?.length && data.search_urls) {
      offerList.innerHTML = renderFlightFallback(data, data.message || "Google Flights nao retornou tarifas comparaveis.");
      return;
    }
    const insights = data.price_insights || {};
    offerList.innerHTML = `${insights.price_level ? `<div class="price-insight">Nivel de preco: <strong>${escapeHtml(insights.price_level)}</strong>${data.cached ? " · resultado em cache" : ""}</div>` : ""}${data.flights.map(renderLiveFlight).join("") || "<p>Nenhum voo retornado pela SerpApi.</p>"}`;
  } catch (error) {
    offerList.innerHTML = '<div class="live-search-error"><strong>Falha ao consultar voos.</strong><a href="#metabuscadores">Usar pesquisa manual</a></div>';
  }
}

function renderLiveFlight(flight) {
  const money = new Intl.NumberFormat("pt-BR", { style: "currency", currency: flight.currency || "BRL" });
  const hours = Math.floor(Number(flight.duration_minutes || 0) / 60);
  const minutes = Number(flight.duration_minutes || 0) % 60;
  const comparison = flight.comparison || {};
  const estimateText = comparison.estimated_miles ? `${Number(comparison.estimated_miles).toLocaleString("pt-BR")} milhas estimadas` : "Sem estimativa";
  const cpmText = comparison.estimated_value_cpm ? `${Number(comparison.estimated_value_cpm).toFixed(2)} cpm` : "CPM pendente";
  const airlines = flight.airlines?.length ? flight.airlines.map(escapeHtml).join(" + ") : "Companhia nao informada";
  const numbers = flight.flight_numbers?.length ? flight.flight_numbers.map(escapeHtml).join(" · ") : "Numero do voo indisponivel";
  return `<article class="offer live-offer"><div><small>${flight.group === "best" ? "Melhor voo" : "Outra opcao"}</small><h3>${airlines}</h3><p>${numbers}</p></div><div><small>${escapeHtml(flight.departure_time || "-")} → ${escapeHtml(flight.arrival_time || "-")}</small><p>${hours}h${String(minutes).padStart(2, "0")} · ${flight.stops ? `${flight.stops} conexao(oes)` : "direto"}</p></div><div class="offer-price"><small>Preco encontrado</small><strong>${money.format(Number(flight.price || 0))}</strong><p>${escapeHtml(flight.travel_class || "")}</p><span class="offer-value">${estimateText} · ${cpmText}</span></div><div class="offer-actions"><button type="button" onclick="useBestCashPrice(${Number(flight.price || 0)})">Usar dinheiro</button><button type="button" onclick='useFlightComparison(${JSON.stringify(comparison).replace(/'/g, "&#39;")})'>Comparar</button></div></article>`;
}

function renderFlightFallback(data, message) {
  const urls = data.search_urls || {};
  const sources = data.sources || [];
  const cards = sources.map((source) => {
    const url = urls[source.id];
    return `<article class="meta-card"><h3>${escapeHtml(source.name)}</h3><p>${escapeHtml(source.best_for || "Fonte de consulta manual.")}</p>${url && url !== "#" ? `<a href="${escapeHtml(url)}" target="_blank" rel="noopener noreferrer">Abrir busca</a>` : ""}</article>`;
  }).join("");
  return `<div class="live-search-error"><strong>${escapeHtml(message)}</strong><a href="#metabuscadores">Usar pesquisa assistida</a></div><div class="meta-grid fallback-grid">${cards}</div>`;
}

function useFlightComparison(comparison) {
  if (!comparison || !comparison.cash_price) return;
  const decision = comparison.decision_payload || {};
  setFieldValue('#decision-form [name="cash_price"]', Number(comparison.cash_price).toFixed(2));
  setFieldValue('#decision-form [name="miles_required"]', String(Math.round(comparison.estimated_miles || 0)));
  setFieldValue('#decision-form [name="taxes"]', "0");
  if (decision.acquisition_cost_cpm) {
    setFieldValue('#decision-form [name="acquisition_cost_cpm"]', decision.acquisition_cost_cpm);
  }
  if (decision.category) {
    setFieldValue('#decision-form [name="category"]', decision.category);
  }
  if (decision.route_region) {
    setFieldValue('#decision-form [name="route_region"]', decision.route_region);
  }
  if (decision.cabin) {
    setFieldValue('#decision-form [name="cabin"]', decision.cabin);
  }
  const origin = document.querySelector("#origin")?.value || "";
  const destination = document.querySelector("#destination")?.value || "";
  if (origin && destination) {
    searchRouteAirlines(origin, destination);
  }
  updateCpmPanel();
  updateMilesEstimate();
  activateAppTab("decisao", { push: true });
}

async function loadSerpApiStatus() {
  const response = await fetch("/api/integrations/serpapi/status");
  const data = await response.json();
  const status = document.querySelector("#serpapi-status");
  status.textContent = data.configured ? "SerpApi conectada" : "SerpApi nao configurada";
  status.classList.toggle("connected", data.configured);
}

function renderOffer(offer) {
  const formatCash = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
  return `<article class="offer">
    <div><small>${offer.provider}</small><h3>${offer.title}</h3><p>${offer.subtitle}</p></div>
    <div><small>${offer.departure} - ${offer.arrival}</small><p>${offer.duration}</p></div>
    <div class="offer-price"><small>A partir de</small><strong>${offer.miles_price.toLocaleString("pt-BR")} milhas</strong><p>ou ${formatCash.format(offer.cash_price)}</p><span class="offer-value">${offer.cents_per_mile.toFixed(2)} centavos/milha</span></div>
    <button onclick="selectOffer('${offer.provider}')">Selecionar</button>
  </article>`;
}

form.addEventListener("submit", (event) => { event.preventDefault(); loadOffers(); });
document.querySelector("#sort").addEventListener("change", loadOffers);
["origin", "destination", "travel-date", "return-date", "travelers"].forEach((id) => {
  const input = document.querySelector(`#${id}`);
  if (input) input.addEventListener(input.type === "date" || input.tagName === "SELECT" ? "change" : "input", () => {
    syncScraperFormFromMainSearch(false);
  });
});

document.querySelector("#meta-kind").addEventListener("change", (event) => {
  document.querySelector("#meta-origin-label").classList.toggle("hidden", event.target.value === "hotel");
});

document.querySelector("#meta-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  currentMetaPayload = Object.fromEntries(new FormData(event.currentTarget).entries());
  currentMetaPayload.include_airlines = currentMetaPayload.include_airlines === "1";
  currentMetaPayload.quotes = [];
  syncMilhaCertaFieldsFromSearch(currentMetaPayload);
  await runMetaSearch(false);
});

async function runMetaSearch(includeQuotes) {
  const results = document.querySelector("#meta-results");
  results.classList.remove("hidden");
  results.innerHTML = "Preparando pesquisa assistida...";
  if (includeQuotes) {
    currentMetaPayload.quotes = [...document.querySelectorAll(".meta-price")].map((input) => ({ source_id: input.dataset.source, price: input.value }));
  }
  const response = await fetch("/api/search/unified", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(currentMetaPayload),
  });
  const data = await response.json();
  if (!response.ok) {
    results.innerHTML = `<div class="program-error">${data.error}</div>`;
    return;
  }
  renderMetaPlan(data.plan ? { ...data.plan, sources: data.sources, search_urls: data.search_urls, compliance: data.compliance } : data, results);
}

function renderMetaPlan(data, element) {
  const money = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
  const strategy = data.strategy || {};
  element.innerHTML = `
    <div class="meta-summary"><div><span>PESQUISA ASSISTIDA</span><strong>${escapeHtml(data.search_text)}</strong></div>${data.best_cash_quote ? `<div><span>MELHOR PRECO INFORMADO</span><strong>${money.format(data.best_cash_quote.price)}</strong></div>` : ""}</div>
    ${strategy.levels ? `<div class="assist-strategy">${strategy.levels.map((level) => `<div><span>Nivel ${Number(level.level)}</span><strong>${escapeHtml(level.name)}</strong><p>${(level.sources || []).map(escapeHtml).join(" · ")}</p></div>`).join("")}</div>` : ""}
    ${strategy.route_priority ? `<div class="route-priority"><strong>Fontes priorizadas para a rota</strong><span>${strategy.route_priority.map(escapeHtml).join(" · ")}</span></div>` : ""}
    ${data.compliance ? `<div class="route-priority"><strong>Coleta automatica</strong><span>${escapeHtml(data.compliance.notice || "")}</span></div>` : ""}
    <div class="meta-grid">${data.sources.map((source) => {
      const searchUrl = (data.search_urls || {})[source.id] || source.url;
      return `<article class="meta-card"><h3>${source.name}</h3><div class="source-badges">${sourceBadge(source.automation_level)}${sourceBadge(`confianca ${source.reliability}`)}</div><p>${source.best_for}</p>${source.warning ? `<p class="source-warning">${escapeHtml(source.warning)}</p>` : ""}${searchUrl && searchUrl !== "#" ? `<a href="${searchUrl}" target="_blank" rel="noopener noreferrer">Abrir fonte</a>` : ""}${data.kind === "award" ? "" : `<label>Preco final confirmado<input class="meta-price" data-source="${source.id}" type="number" min="0" step="0.01" value="${quoteValue(source.id)}" placeholder="R$ 0,00"></label>`}</article>`;
    }).join("")}</div>
    ${data.kind === "award" ? `<div class="meta-actions"><button class="primary" type="button" onclick="runSearchBot()">Abrir bot assistido</button><a class="text-button" href="${escapeHtml((data.search_urls || {}).seats_aero || "https://seats.aero/")}" target="_blank" rel="noopener noreferrer">Abrir Seats.aero</a></div><div id="search-bot-result" class="meta-auto-check award-bot-result"></div>` : `<div class="meta-actions"><button class="primary" type="button" onclick="runSearchBot()">Abrir fontes e enviar ao motor</button><button class="text-button" type="button" onclick="runMetaSearch(true)">Comparar valores confirmados</button>${data.best_cash_quote ? `<button class="text-button" type="button" onclick="useBestCashPrice(${data.best_cash_quote.price})">Usar ${money.format(data.best_cash_quote.price)} na decisao</button>` : ""}</div><div id="search-bot-result" class="meta-auto-check"></div><div id="meta-auto-check" class="meta-auto-check hidden"></div>`}
    <div class="meta-checklist"><strong>Antes de decidir</strong>${data.checklist.map((item) => `<p>${item}</p>`).join("")}</div>`;
}

function sourceBadge(value) {
  if (!value) return "";
  return `<small>${escapeHtml(String(value).replace(/_/g, " "))}</small>`;
}

async function runSearchBot() {
  if (!currentMetaPayload) return;
  const target = document.querySelector("#search-bot-result");
  if (!target) return;
  const cabin = document.querySelector('#decision-form [name="cabin"]')?.value || "";
  const program = selectedAwardProgram();
  syncMilhaCertaFieldsFromSearch({ ...currentMetaPayload, cabin });
  target.classList.remove("hidden");
  target.innerHTML = "Abrindo navegador automatizado e preparando fontes confiaveis...";
  const response = await fetch("/api/search-bot/round", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      ...currentMetaPayload,
      cabin,
      loyalty_program: program?.program || "",
      partner_airlines: program?.partners?.airlines || [],
      headless: true,
      javascript_stealth: true,
      timeout_ms: 8000,
    }),
  });
  const data = await response.json();
  if (!response.ok) {
    target.innerHTML = `
      <div class="program-error">
        <strong>Bot indisponivel</strong>
        <p>${escapeHtml(data.error || "Nao foi possivel executar o bot.")}</p>
        ${data.install_command ? `<code>${escapeHtml(data.install_command)}</code>` : ""}
      </div>`;
    return;
  }
  applyBestBotResultToDecision(data);
  renderSearchBotResult(data, target);
}

function renderSearchBotResult(data, element) {
  const statusLabel = data.status === "loaded" ? "Todas carregadas" : data.status === "partial" ? "Carregamento parcial" : "Falhou";
  const results = data.results || [];
  const label = data.kind === "award" ? "BOT AWARD" : data.kind === "hotel" ? "BOT HOSPEDAGEM" : "BOT DINHEIRO";
  const strategy = data.strategy || {};
  element.innerHTML = `
    <div class="auto-summary">
      <div><span>${label}</span><strong>${statusLabel}</strong><p>${escapeHtml(data.notice || "")}${data.history_id ? ` Historico: ${escapeHtml(data.history_id)}.` : ""}</p></div>
      <strong>${Number(data.loaded_count || 0)} / ${Number(data.total_count || results.length)} fontes</strong>
    </div>
    ${strategy.route_priority ? `<div class="route-priority"><strong>Ordem sugerida</strong><span>${strategy.route_priority.map(escapeHtml).join(" · ")}</span></div>` : ""}
    <div class="auto-source-grid">${results.map((item) => renderSearchBotSource(item)).join("")}</div>
    <div class="meta-checklist bot-checklist"><strong>Depois do bot</strong>${(data.next_steps || []).map((item) => `<p>${escapeHtml(item)}</p>`).join("")}</div>`;
}

function renderSearchBotSource(item) {
  const status = item.success ? "found" : "failed";
  const prefilled = item.prefilled || {};
  const label = item.status === "loaded" ? "Carregada" : item.status === "partial" ? "Parcial" : "Bloqueada";
  const details = `${prefilled.origin || ""} -> ${prefilled.destination || ""} em ${prefilled.departure_date || ""} | ${prefilled.travelers || 1} viajante(s)${prefilled.cabin ? ` | ${prefilled.cabin}` : ""}`;
  const found = item.cash_price ? `Preco ${Number(item.cash_price).toLocaleString("pt-BR", { style: "currency", currency: "BRL" })}` : item.miles ? `${Number(item.miles).toLocaleString("pt-BR")} milhas` : "";
  const description = found || item.error || `${item.title || item.tool_name || "Fonte aberta"} - ${details}`;
  const steps = (item.connector_steps || []).slice(0, 5).map((step) => `<small class="${step.status === "ok" ? "ok" : "manual"}">${escapeHtml(step.step)}: ${escapeHtml(step.status)}</small>`).join("");
  const key = sourceInputKey(item.tool || item.tool_name || "fonte");
  return `<article class="auto-source ${status}">
    <div>
      <span>${escapeHtml(label)}</span>
      <strong>${escapeHtml(item.tool_name || item.tool || "Fonte award")}</strong>
      <div class="source-badges">${sourceBadge(item.automation_level)}${sourceBadge(item.extraction_status)}${item.browser_profile === "javascript_stealth" ? sourceBadge("javascript stealth") : ""}${sourceBadge(`confianca ${item.extraction_confidence || item.reliability || "manual"}`)}</div>
      <p>${escapeHtml(description)}</p>
      ${steps ? `<div class="connector-steps">${steps}</div>` : ""}
      ${item.success && !item.cash_price && !item.miles ? `<label class="bot-source-input">Valor confirmado manualmente<input id="bot-source-${key}" type="number" min="0" step="0.01" placeholder="R$ ou milhas"></label>` : ""}
    </div>
    <div class="bot-source-actions">
      ${(item.cash_price || item.miles) ? `<button type="button" onclick="useBotResultInDecision('${escapeHtml(item.tool || "")}', ${Number(item.cash_price || 0)}, ${Number(item.miles || 0)})">Usar no motor</button>` : ""}
      ${item.success && !item.cash_price && !item.miles ? `<button type="button" onclick="useManualBotResult('${key}', '${escapeHtml(item.tool || "")}')">Usar valor</button>` : ""}
      <a href="${escapeHtml(item.url || item.requested_url)}" target="_blank" rel="noopener noreferrer">Abrir</a>
    </div>
  </article>`;
}

function sourceInputKey(value) {
  return String(value || "fonte").replace(/[^a-z0-9_-]/gi, "_");
}

function useManualBotResult(key, source) {
  const input = document.querySelector(`#bot-source-${key}`);
  const value = Number(input?.value || 0);
  if (!value) {
    toast.textContent = "Informe o valor encontrado antes de enviar para o motor.";
    toast.classList.add("show");
    setTimeout(() => toast.classList.remove("show"), 3000);
    return;
  }
  const kind = currentMetaPayload?.kind || "flight";
  if (kind === "award") useBotResultInDecision(source, 0, value);
  else useBotResultInDecision(source, value, 0);
}

function applyBestBotResultToDecision(data) {
  const cash = data.best_cash_result || null;
  const miles = data.best_miles_result || null;
  if (cash?.cash_price) useBotResultInDecision(cash.tool, Number(cash.cash_price), 0, false);
  if (miles?.miles) useBotResultInDecision(miles.tool, 0, Number(miles.miles), false);
  if (cash?.cash_price || miles?.miles) {
    toast.textContent = "Melhor resultado do bot enviado para o Motor de decisao.";
    toast.classList.add("show");
    setTimeout(() => toast.classList.remove("show"), 3500);
  }
}

function useBotResultInDecision(source, cashPrice, miles, scroll = true) {
  if (cashPrice > 0) {
    setFieldValue('#decision-form [name="cash_price"]', cashPrice.toFixed(2));
    setFieldValue('#quick-compare-form [name="cash_price"]', cashPrice.toFixed(2));
  }
  if (miles > 0) {
    setFieldValue('#decision-form [name="miles_required"]', String(Math.round(miles)));
  }
  updateMilesEstimate();
  updateCpmPanel();
  if (scroll) {
    activateAppTab("decisao", { push: true });
    toast.textContent = `${source || "Resultado"} enviado para o Motor de decisao.`;
    toast.classList.add("show");
    setTimeout(() => toast.classList.remove("show"), 3000);
  }
}

async function runAutoMetaCheck() {
  if (!currentMetaPayload) return;
  const target = document.querySelector("#meta-auto-check");
  if (!target) return;
  target.classList.remove("hidden");
  target.innerHTML = "Verificando fontes publicas em paralelo...";
  const response = await fetch("/api/metasearch/auto-check", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(currentMetaPayload),
  });
  const data = await response.json();
  if (!response.ok) {
    target.innerHTML = `<div class="program-error">${escapeHtml(data.error)}</div>`;
    return;
  }
  renderAutoMetaCheck(data, target);
}

function renderAutoMetaCheck(data, element) {
  const money = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
  const best = data.best_quote;
  const details = data.detailed_results || [];
  element.innerHTML = `
    <div class="auto-summary">
      <div><span>VERIFICACAO AUTOMATICA</span><strong>${best ? money.format(best.price) : "Nenhum preco extraido"}</strong><p>${escapeHtml(data.notice || "")}</p></div>
      ${best ? `<button class="primary" type="button" onclick="useBestCashPrice(${best.price})">Usar melhor preco</button>` : ""}
    </div>
    <div class="auto-source-grid">${details.map((item) => renderAutoSource(item, data.search_urls || {})).join("")}</div>
  `;
}

function renderAutoSource(item, urls) {
  const status = item.success && item.item_count ? "found" : item.success ? "empty" : "failed";
  const label = status === "found" ? `${item.item_count} item(ns)` : status === "empty" ? "Sem preco" : "Bloqueado";
  const url = urls[item.source_id];
  return `<article class="auto-source ${status}"><div><span>${label}</span><strong>${escapeHtml(item.source_name)}</strong><p>${item.error ? escapeHtml(item.error) : `Tempo: ${item.duration_ms} ms`}</p></div>${url ? `<a href="${url}" target="_blank" rel="noopener noreferrer">Abrir busca</a>` : ""}</article>`;
}

function escapeHtml(value) {
  return String(value).replace(/[&<>'"]/g, (character) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;" })[character]);
}

function quoteValue(sourceId) {
  const quote = currentMetaPayload.quotes.find((item) => item.source_id === sourceId);
  return quote && Number(quote.price) > 0 ? quote.price : "";
}

function useBestCashPrice(price) {
  document.querySelector('#decision-form [name="cash_price"]').value = price;
  const quickCash = document.querySelector('#quick-compare-form [name="cash_price"]');
  if (quickCash) quickCash.value = price;
  updateMilesEstimate();
  activateAppTab("decisao", { push: true });
  toast.textContent = "Melhor preco enviado para a calculadora de milhas.";
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
}

const catalogCategories = {
  programs: [["", "Todas"], ["airline", "Companhias aereas"], ["hotel", "Redes hoteleiras"], ["flexible", "Pontos flexiveis"]],
  airlines: [["active", "Somente ativas"], ["all", "Ativas e historicas"], ["inactive", "Somente inativas"]],
  "search-tools": [["", "Todas"], ["cash_flight", "Voos em dinheiro"], ["cash_hotel", "Hoteis em dinheiro"], ["award_flight", "Voos award"], ["award_hotel", "Hoteis award"], ["route_map", "Rotas e mapas"], ["ota", "Agencias online"]],
};

document.querySelector("#card-cpm-form")?.addEventListener("submit", runCardCpm);
document.querySelector("#card-select")?.addEventListener("change", syncSelectedCardDefaults);
document.querySelector("#card-catalog-form")?.addEventListener("submit", (event) => {
  event.preventDefault();
  renderCardCatalog();
});
document.querySelector("#card-program-filter")?.addEventListener("change", renderCardCatalog);
document.querySelector("#card-query")?.addEventListener("input", renderCardCatalog);
document.querySelector("#reset-card-database")?.addEventListener("click", resetCardDatabase);
document.querySelector("#finance-card-cpm-select")?.addEventListener("change", applySelectedFinanceCardToCpm);
window.addEventListener("milhacerta:finance-cards-updated", () => {
  populateFinanceCardCpmSelect();
  syncFinanceSpendHint();
  renderAppDashboard();
});
document.querySelector('#card-cpm-form [name="monthly_spend"]')?.addEventListener("input", (event) => {
  event.currentTarget.dataset.manual = "true";
});

function safeJson(raw, fallback) {
  try {
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

async function loadCardCatalog() {
  const response = await fetch("/api/cards/catalog");
  const data = await response.json();
  cardCatalog = data.items || [];
  populateCardSelect();
  populateCardProgramFilter();
  populateFinanceCardCpmSelect();
  renderCardCatalog();
  syncSelectedCardDefaults();
  await loadCardDatabaseStatus();
  renderAppDashboard();
}

async function loadCardDatabaseStatus() {
  const status = document.querySelector("#card-db-status");
  if (!status) return;
  const response = await fetch("/api/cards/database");
  const data = await response.json();
  status.textContent = `${Number(data.count || 0).toLocaleString("pt-BR")} cartao(oes) na base local`;
  document.querySelector("#card-db-path").textContent = data.path || "";
}

async function resetCardDatabase() {
  const response = await fetch("/api/cards/database/reset", { method: "POST" });
  if (!response.ok) {
    toast.textContent = "Nao foi possivel recriar a base de cartoes.";
  } else {
    toast.textContent = "Base de cartoes recriada.";
    await loadCardCatalog();
  }
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
}

function populateCardSelect() {
  const select = document.querySelector("#card-select");
  if (!select) return;
  select.innerHTML = cardCatalog.map((card) => `<option value="${escapeHtml(card.id)}">${escapeHtml(card.name)} - ${escapeHtml(card.linked_program)}</option>`).join("");
}

function populateCardProgramFilter() {
  const select = document.querySelector("#card-program-filter");
  if (!select) return;
  const current = select.value;
  const programs = [...new Map(cardCatalog.map((card) => [card.linked_program_id, card.linked_program])).entries()]
    .filter(([id]) => id)
    .sort((a, b) => a[1].localeCompare(b[1], "pt-BR"));
  select.innerHTML = `<option value="">Todos</option>${programs.map(([id, name]) => `<option value="${escapeHtml(id)}">${escapeHtml(name)}</option>`).join("")}`;
  if (programs.some(([id]) => id === current)) select.value = current;
}

function selectedCard() {
  const cardId = document.querySelector("#card-select")?.value;
  return cardCatalog.find((card) => card.id === cardId) || null;
}

function syncSelectedCardDefaults() {
  const card = selectedCard();
  if (!card) return;
  const form = document.querySelector("#card-cpm-form");
  if (!form) return;
  lastCardCpmResult = null;
  form.elements.earning_rate.value = card.earning_rate ?? "";
  form.elements.earning_rate.placeholder = `${card.earning_rate}`;
  form.elements.annual_fee.value = card.annual_fee ?? "";
  form.elements.annual_fee.placeholder = `${card.annual_fee}`;
  form.elements.earning_unit.value = card.earning_unit || "";
  form.elements.minimum_spend.value = card.fee_policy?.minimum_spend ?? "";
  form.elements.annual_fee_discount_percent.value = card.fee_policy?.waiver_discount_percent ?? "";
  form.elements.discount_months.value = card.fee_policy?.discount_quantity ?? "";
  form.elements.use_catalog_benefits.checked = true;
  renderSelectedCardBenefits(card);
  syncFinanceSpendHint();
}

function financeCardMatchesCatalog(financeCard, catalogCard, financeCards = []) {
  if (financeCard.catalogId && financeCard.catalogId === catalogCard.id) return true;
  const catalogText = normalizeText(`${catalogCard.name} ${catalogCard.issuer} ${catalogCard.linked_program}`);
  const ignore = new Set(["cartao", "card", "visa", "mastercard", "black", "platinum", "gold", "banco"]);
  const catalogName = normalizeText(financeCard.catalogName || "");
  if (catalogName && (catalogText.includes(catalogName) || catalogName.includes(normalizeText(catalogCard.name)))) return true;
  const directText = normalizeText(`${financeCard.name} ${financeCard.issuer}`);
  const directTokens = directText.split(/\s+/).filter((token) => token.length > 2 && !ignore.has(token));
  const matchedTokens = directTokens.filter((token) => catalogText.includes(token));
  if (matchedTokens.length >= Math.min(2, directTokens.length) && directTokens.length > 0) return true;
  const sameProgram = normalizeText(financeCard.program || "") === normalizeText(catalogCard.linked_program || "");
  const sameProgramCards = financeCards.filter((item) => normalizeText(item.program || "") === normalizeText(catalogCard.linked_program || ""));
  return sameProgram && sameProgramCards.length === 1;
}

function financeCardsFromFinanceTab() {
  return Array.isArray(window.MilhaCertaFinanceCards?.cards) ? window.MilhaCertaFinanceCards.cards : [];
}

function populateFinanceCardCpmSelect() {
  const select = document.querySelector("#finance-card-cpm-select");
  if (!select) return;
  const current = select.value;
  const financeCards = financeCardsFromFinanceTab();
  select.innerHTML = `<option value="">Selecionar cartao financeiro</option>${financeCards.map((card) => {
    const spend = Number(card.monthlySpend || 0);
    const label = `${card.name || "Cartao"}${card.program ? ` - ${card.program}` : ""}${spend > 0 ? ` - ${new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" }).format(spend)}` : ""}`;
    return `<option value="${escapeHtml(card.id)}">${escapeHtml(label)}</option>`;
  }).join("")}`;
  if (financeCards.some((card) => card.id === current)) select.value = current;
}

function selectedFinanceCardForCpm() {
  const selectedId = document.querySelector("#finance-card-cpm-select")?.value || "";
  return financeCardsFromFinanceTab().find((card) => card.id === selectedId) || null;
}

function applySelectedFinanceCardToCpm() {
  const card = selectedFinanceCardForCpm();
  if (!card) return;
  applyFinanceCardSpendToCpm({
    card,
    month: window.MilhaCertaFinanceCards?.month,
    spend: Number(card.monthlySpend || 0),
  });
}

function syncFinanceSpendHint() {
  const form = document.querySelector("#card-cpm-form");
  const financeData = window.MilhaCertaFinanceCards;
  if (!form || !financeData?.cards?.length) return;
  const selected = selectedCard();
  const explicitFinanceCard = selectedFinanceCardForCpm();
  const match = explicitFinanceCard || (selected
    ? financeData.cards.find((item) => financeCardMatchesCatalog(item, selected, financeData.cards))
    : null);
  const spend = Number(match?.monthlySpend || 0);
  if (spend > 0 && form.elements.monthly_spend.dataset.manual !== "true") {
    form.elements.monthly_spend.value = spend.toFixed(2);
    form.elements.monthly_spend.dataset.source = "finance";
  }
}

function applyFinanceCardSpendToCpm(detail) {
  const form = document.querySelector("#card-cpm-form");
  if (!form || !detail) return;
  const spend = Number(detail.spend || 0);
  if (spend > 0) form.elements.monthly_spend.value = spend.toFixed(2);
  if (spend > 0) {
    form.elements.monthly_spend.dataset.source = "finance";
    form.elements.monthly_spend.dataset.manual = "false";
  }
  const financeSelect = document.querySelector("#finance-card-cpm-select");
  if (financeSelect && detail.card?.id && financeCardsFromFinanceTab().some((card) => card.id === detail.card.id)) {
    financeSelect.value = detail.card.id;
  }
  if (detail.card && cardCatalog.length) {
    const target = cardCatalog.find((card) => financeCardMatchesCatalog(detail.card, card, [detail.card]));
    if (target) {
      document.querySelector("#card-select").value = target.id;
      syncSelectedCardDefaults();
      if (spend > 0) form.elements.monthly_spend.value = spend.toFixed(2);
    }
  }
  activateAppTab("cartoes", { push: true });
  toast.textContent = `Gasto real do cartao aplicado: ${new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" }).format(spend)}.`;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
}

window.MilhaCertaApplyFinanceCardSpend = applyFinanceCardSpendToCpm;

function renderSelectedCardBenefits(card) {
  const result = document.querySelector("#card-cpm-result");
  if (!result) return;
  const money = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
  const benefits = card.benefits || [];
  const total = benefits.reduce((sum, item) => sum + Number(item.estimated_value || 0) * Number(item.quantity || 1) * Number(item.cash_equivalent_factor ?? 1), 0);
  const nominalTotal = benefits.reduce((sum, item) => sum + Number(item.estimated_value || 0) * Number(item.quantity || 1), 0);
  const sourceLink = card.source_url ? `<a href="${escapeHtml(card.source_url)}" target="_blank" rel="noopener noreferrer">Fonte oficial</a>` : "";
  const sourceMeta = [card.source_program, card.source_checked_at].filter(Boolean).join(" - ");
  result.className = "card-cpm-result empty";
  result.innerHTML = `<div class="card-benefit-preview"><span>Auto</span><h3>${escapeHtml(card.name)}</h3><p>Anuidade ${money.format(Number(card.annual_fee || 0))} · ${escapeHtml(card.earning_rate)} ponto(s) por ${escapeHtml(card.earning_unit)}</p>${sourceMeta || sourceLink ? `<p class="card-source-line">${escapeHtml(sourceMeta)} ${sourceLink}</p>` : ""}<div class="card-benefit-list">${benefits.map((item) => `<small>${escapeHtml(item.label)}: ${money.format(Number(item.estimated_value || 0) * Number(item.quantity || 1) * Number(item.cash_equivalent_factor ?? 1))} <em>${Math.round(Number(item.cash_equivalent_factor ?? 1) * 100)}%</em></small>`).join("") || "<small>Sem beneficio estimado na base.</small>"}</div><strong>${money.format(total)} equivalente em dinheiro</strong><p>Valor nominal: ${money.format(nominalTotal)}</p></div>`;
}

async function runCardCpm(event) {
  event?.preventDefault();
  const form = document.querySelector("#card-cpm-form");
  const result = document.querySelector("#card-cpm-result");
  if (!form || !result) return;
  result.className = "card-cpm-result loading-result";
  result.innerHTML = "Calculando CPM automatico...";
  const payload = Object.fromEntries(new FormData(form).entries());
  payload.use_catalog_benefits = form.elements.use_catalog_benefits.checked;
  const response = await fetch("/api/cards/cpm", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!response.ok) {
    result.className = "card-cpm-result error-result";
    result.innerHTML = `<h3>Nao foi possivel calcular</h3><p>${escapeHtml(data.error)}</p>`;
    return;
  }
  lastCardCpmResult = data;
  renderCardCpmResult(data);
}

function renderCardCpmResult(data) {
  const target = document.querySelector("#card-cpm-result");
  if (!target) return;
  const money = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
  const points = Number(data.period_points || 0).toLocaleString("pt-BR", { maximumFractionDigits: 0 });
  const benefitItems = data.catalog_benefits?.items || [];
  const nominalBenefits = Number(data.catalog_benefits?.total_nominal_value || 0);
  target.className = `card-cpm-result ${data.acquisition_cost_cpm <= 1.5 ? "good" : data.acquisition_cost_cpm <= 2.5 ? "ok" : "weak"}`;
  target.innerHTML = `
    <p class="result-label">${escapeHtml(data.card.linked_program)}</p>
    <h3>${Number(data.acquisition_cost_cpm).toFixed(2)} cpm</h3>
    <div class="card-cpm-metrics">
      <div><span>Pontos no periodo</span><strong>${points}</strong></div>
      <div><span>Anuidade bruta</span><strong>${money.format(Number(data.gross_cost || 0))}</strong></div>
      <div><span>Desconto anuidade</span><strong>${money.format(Number(data.fee_discount?.discount_value || 0))}</strong></div>
      <div><span>Beneficios abatidos</span><strong>${money.format(Number(data.benefit_value || 0))}</strong></div>
      <div><span>Beneficios nominais</span><strong>${money.format(nominalBenefits)}</strong></div>
      <div><span>Falta p/ desconto</span><strong>${money.format(Number(data.fee_discount?.next_discount_gap || 0))}</strong></div>
      <div><span>Custo liquido</span><strong>${money.format(Number(data.net_cost || 0))}</strong></div>
      <div><span>Milheiro efetivo</span><strong>${money.format(Number(data.cost_per_thousand || 0))}</strong></div>
      <div><span>Valor estimado</span><strong>${money.format(Number(data.estimated_value || 0))}</strong></div>
    </div>
    <div class="card-benefit-breakdown">${benefitItems.map((item) => `<small class="${item.eligible ? "eligible" : "blocked"}">${escapeHtml(item.label)}: ${item.eligible ? money.format(Number(item.period_value || 0)) : "gasto minimo nao atingido"} <em>${Math.round(Number(item.cash_equivalent_factor ?? 1) * 100)}%</em>${item.source_url ? ` · <a href="${escapeHtml(item.source_url)}" target="_blank" rel="noopener noreferrer">fonte</a>` : ""}</small>`).join("")}</div>
    ${data.warnings?.length ? `<div class="warnings">${data.warnings.map((item) => `<p>${escapeHtml(item)}</p>`).join("")}</div>` : ""}
    <div class="card-actions"><button class="primary" type="button" onclick="applyCardCpmToDecision()">Usar no motor</button><button class="text-button" type="button" onclick="saveCardCpmToWallet()">Salvar na carteira</button></div>
  `;
}

function renderCardCatalog() {
  const target = document.querySelector("#card-catalog-results");
  if (!target) return;
  const program = document.querySelector("#card-program-filter")?.value || "";
  const query = normalizeText(document.querySelector("#card-query")?.value || "");
  const items = cardCatalog.filter((card) => {
    const matchesProgram = !program || card.linked_program_id === program || card.transfer_partners?.includes(program);
    const haystack = normalizeText(`${card.name} ${card.issuer} ${card.network} ${card.tier} ${card.linked_program} ${(card.transfer_partners || []).join(" ")} ${card.notes} ${card.source_program || ""} ${(card.benefits || []).map((item) => item.label).join(" ")}`);
    const matchesQuery = !query || query.split(/\s+/).every((token) => haystack.includes(token));
    return matchesProgram && matchesQuery;
  });
  target.innerHTML = items.map(renderCardCatalogCard).join("") || "<p>Nenhum cartao encontrado.</p>";
}

function renderCardCatalogCard(card) {
  const source = card.source_url ? `<a href="${escapeHtml(card.source_url)}" target="_blank" rel="noopener noreferrer">Fonte oficial</a>` : "";
  const benefits = (card.benefits || []).slice(0, 3);
  const partners = (card.transfer_partners || []).slice(0, 6).map((program) => `<b>${escapeHtml(program)}</b>`).join("");
  return `<article class="card-catalog-card">
    <span>${escapeHtml(card.issuer)} · ${escapeHtml(card.network)}</span>
    <h3>${escapeHtml(card.name)}</h3>
    <p>${escapeHtml(card.earning_rate)} ponto(s) por ${escapeHtml(card.earning_unit)}</p>
    <small>${escapeHtml(card.linked_program)}${card.notes ? ` · ${escapeHtml(card.notes)}` : ""}</small>
    <div class="card-source-line">${escapeHtml([card.source_program, card.source_checked_at].filter(Boolean).join(" · "))}${source ? ` · ${source}` : ""}</div>
    <div class="card-benefit-list">${benefits.length ? benefits.map((item) => `<small>${escapeHtml(item.label)}</small>`).join("") : "<small>Sem beneficio destacado na base</small>"}</div>
    <div class="airline-programs">${partners || "<b>Sem parceiros informados</b>"}</div>
    <button type="button" onclick="useCardForCpm('${escapeHtml(card.id)}')">Calcular CPM</button>
  </article>`;
}

function useCardForCpm(cardId) {
  const select = document.querySelector("#card-select");
  if (!select) return;
  select.value = cardId;
  syncSelectedCardDefaults();
  activateAppTab("cartoes", { push: true });
  document.querySelector('#card-cpm-form [name="monthly_spend"]')?.focus();
}

function applyCardCpmToDecision() {
  if (!lastCardCpmResult) return;
  const card = lastCardCpmResult.card;
  const context = lastCardCpmResult.decision_context || {};
  setFieldValue('#decision-form [name="acquisition_cost_cpm"]', Number(lastCardCpmResult.acquisition_cost_cpm).toFixed(2));
  setFieldValue('#decision-form [name="transferable_points"]', String(Math.round(lastCardCpmResult.period_points || 0)));
  setFieldValue('#decision-form [name="card_name"]', context.card_name || card.name || "");
  setFieldValue('#decision-form [name="card_net_cost"]', Number(context.net_cost || 0).toFixed(2));
  setFieldValue('#decision-form [name="card_benefit_value"]', Number(context.benefit_value || 0).toFixed(2));
  setFieldValue('#decision-form [name="card_minimum_spend"]', Number(context.minimum_spend || 0).toFixed(2));
  setFieldValue('#decision-form [name="card_period_points"]', String(Math.round(context.period_points || lastCardCpmResult.period_points || 0)));
  const programSelect = document.querySelector("#decision-program");
  if (programSelect && [...programSelect.options].some((option) => option.value === card.linked_program_id)) {
    programSelect.value = card.linked_program_id;
    updateProgramCatalogPanel();
    renderBookingPanel();
  }
  updateCpmPanel();
  activateAppTab("decisao", { push: true });
  toast.textContent = "CPM automatico do cartao enviado para o motor.";
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
}

async function saveCardCpmToWallet() {
  if (!lastCardCpmResult) return;
  const item = lastCardCpmResult.suggested_wallet_item;
  const response = await fetch("/api/wallet", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      profile: activeProfile,
      account_type: "card",
      program: item.program,
      miles: item.miles,
      cost_cpm: item.cost_cpm,
      expires_on: "",
    }),
  });
  const data = await response.json().catch(() => ({}));
  toast.textContent = response.ok ? "CPM e pontos do cartao salvos na carteira." : (data.error || "Nao foi possivel salvar na carteira.");
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
  if (response.ok) {
    await loadWallet();
    activateAppTab("painel", { push: true });
  }
}

async function loadAutoScrapedOffers() {
  const resultsDiv = document.querySelector("#auto-scrape-results");
  if (!resultsDiv) return;
  
  resultsDiv.innerHTML = "<p>Consultando fontes assistidas para melhores precos...</p>";
  
  try {
    const payload = currentMetaPayload || {};
    const params = new URLSearchParams({
      origin: payload.origin || document.querySelector("#origin")?.value || "GRU",
      destination: payload.destination || document.querySelector("#destination")?.value || "REC",
      departure_date: payload.departure_date || document.querySelector("#departure-date")?.value || new Date().toISOString().slice(0, 10),
      return_date: payload.return_date || "",
      travelers: payload.travelers || "1",
      include_airlines: payload.include_airlines ? "1" : "",
    });
    const response = await fetch(`/api/metasearch/sources/${payload.kind || currentKind}?${params}`);
    const data = await response.json();
    const sources = (data.sources || []).filter((source) => !source.id.startsWith("airline_catalog_"));
    
    const allOffers = [];
    for (const source of sources) {
      try {
        const scrapeResponse = await fetch("/api/scraping/search", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url: source.url, kind: payload.kind || currentKind }),
        });
        const scrapeData = await scrapeResponse.json();
        if (scrapeData.items) {
          allOffers.push(...scrapeData.items.map(item => ({ ...item, source: scrapeData.source_title })));
        }
      } catch (error) {
        console.warn(`Erro ao scraping ${source.url}:`, error.message);
      }
    }
    
    if (allOffers.length === 0) {
      resultsDiv.innerHTML = "<p>Nenhum resultado encontrado nas fontes publicas.</p>";
      return;
    }
    
    const money = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
    const html = allOffers.slice(0, 10).map(item => `
      <article class="offer auto-scraped">
        <div>
          <small>${item.source}</small>
          <h3>${item.cash_price ? money.format(item.cash_price) : (item.miles ? item.miles.toLocaleString("pt-BR") + " milhas" : "Sem preco")}</h3>
          <p>${escapeHtml(item.summary)}</p>
        </div>
        ${item.cash_price ? `<button onclick="useBestCashPrice(${item.cash_price})">Usar este preco</button>` : ""}
      </article>
    `).join("");
    
    resultsDiv.innerHTML = `<h3>${allOffers.length} oferta(s) encontrada(s)</h3>${html}`;
  } catch (error) {
    console.error("Erro ao carregar fontes de pesquisa:", error);
    resultsDiv.innerHTML = "<p>Erro ao consultar fontes. Tente novamente.</p>";
  }
}

document.querySelector("#catalog-type").addEventListener("change", (event) => {
  document.querySelector("#catalog-category").innerHTML = catalogCategories[event.target.value].map(([value, label]) => `<option value="${value}">${label}</option>`).join("");
  loadCatalog();
});

document.querySelector("#catalog-form").addEventListener("submit", (event) => {
  event.preventDefault();
  loadCatalog();
});

document.querySelector("#route-program-form")?.addEventListener("submit", (event) => {
  event.preventDefault();
  searchRoutePrograms();
});

document.querySelector("#route-airline-form")?.addEventListener("submit", (event) => {
  event.preventDefault();
  searchRouteAirlines();
});

async function legacyLoadCatalog() {
  const type = document.querySelector("#catalog-type").value;
  const params = new URLSearchParams({ category: document.querySelector("#catalog-category").value, query: document.querySelector("#catalog-query").value });
  const response = await fetch(`/api/catalog/${type}?${params}`);
  const data = await response.json();
  const items = data.items || data.airlines || [];
  const total = type === "airlines" ? ` de ${data.total_dataset.toLocaleString("pt-BR")}` : "";
  document.querySelector("#catalog-count").textContent = `${items.length} item(ns) exibido(s)${total}`;
  document.querySelector("#catalog-results").innerHTML = items.map((item) => type === "programs"
    ? `<article class="catalog-card"><span>${escapeHtml(item.category)}</span><h3>${escapeHtml(item.name)}</h3><p>${escapeHtml(item.owner)} · ${escapeHtml(item.country)}</p></article>`
    : type === "airlines" ? renderAirlineCatalogCard(item)
    : `<article class="catalog-card tool"><span>${escapeHtml(item.category)}</span><h3>${escapeHtml(item.name)}</h3><p>${escapeHtml(item.region)}</p><a href="${item.url}" target="_blank" rel="noopener noreferrer">Abrir ferramenta</a></article>`
  ).join("") || "<p>Nenhum item encontrado.</p>";
}

function renderAirlineCatalogCard(item) {
  const codes = [item.iata, item.icao].filter(Boolean).join(" / ");
  const programs = item.programs.map((program) => `<b>${escapeHtml(program.name)}</b>`).join("");
  return `<article class="catalog-card airline-card"><span>${item.active ? "ATIVA" : "HISTORICA"}</span><h3>${escapeHtml(item.name)}</h3><p>${escapeHtml(codes || "Sem codigo")} · ${escapeHtml(item.country)}</p>${item.callsign ? `<small>Callsign: ${escapeHtml(item.callsign)}</small>` : ""}<div class="airline-programs">${programs || "Programa nao mapeado"}</div></article>`;
}

async function loadCatalog() {
  const type = document.querySelector("#catalog-type").value;
  const params = new URLSearchParams({ category: document.querySelector("#catalog-category").value, query: document.querySelector("#catalog-query").value });
  const response = await fetch(`/api/catalog/${type}?${params}`);
  const data = await response.json();
  const items = data.items || data.airlines || [];
  const total = type === "airlines" ? ` de ${data.total_dataset.toLocaleString("pt-BR")}` : "";
  document.querySelector("#catalog-count").textContent = `${items.length} item(ns) exibido(s)${total}`;
  document.querySelector("#catalog-results").innerHTML = items.map((item) => {
    if (type === "programs") return renderProgramCatalogCard(item);
    if (type === "airlines") return renderAirlineDecisionCard(item);
    return `<article class="catalog-card tool"><span>${escapeHtml(item.category)}</span><h3>${escapeHtml(item.name)}</h3><p>${escapeHtml(item.region)}</p><a href="${item.url}" target="_blank" rel="noopener noreferrer">Abrir ferramenta</a></article>`;
  }).join("") || "<p>Nenhum item encontrado.</p>";
}

function renderProgramCatalogCard(item) {
  const table = awardCatalog.find((program) => program.program === item.id);
  const partners = table?.partners?.airlines || [];
  return `<article class="catalog-card">
    <span>${escapeHtml(item.category)}</span>
    <h3>${escapeHtml(item.name)}</h3>
    <p>${escapeHtml(item.owner)} - ${escapeHtml(item.country)}</p>
    ${partners.length ? `<small>${escapeHtml(table.partners.alliance)}: ${partners.slice(0, 4).map(escapeHtml).join(", ")}${partners.length > 4 ? "..." : ""}</small>` : ""}
    ${table ? `<button type="button" onclick="useCatalogProgram('${escapeHtml(item.id)}')">Usar no motor</button>` : `<small>Sem tabela local de voo</small>`}
  </article>`;
}

function renderAirlineDecisionCard(item) {
  const codes = [item.iata, item.icao].filter(Boolean).join(" / ");
  const programs = item.programs.map((program) => {
    const table = awardCatalog.find((entry) => entry.program === program.id);
    const partnerText = table?.partners?.alliance ? ` title="${escapeHtml(table.partners.alliance)}"` : "";
    return `<button type="button" onclick="useCatalogProgram('${escapeHtml(program.id)}')"${partnerText}>${escapeHtml(program.name)}</button>`;
  }).join("");
  return `<article class="catalog-card airline-card">
    <span>${item.active ? "ATIVA" : "HISTORICA"}</span>
    <h3>${escapeHtml(item.name)}</h3>
    <p>${escapeHtml(codes || "Sem codigo")} - ${escapeHtml(item.country)}</p>
    ${item.callsign ? `<small>Callsign: ${escapeHtml(item.callsign)}</small>` : ""}
    <div class="airline-programs">${programs || "Programa nao mapeado"}</div>
  </article>`;
}

async function searchRoutePrograms() {
  const form = document.querySelector("#route-program-form");
  const target = document.querySelector("#route-program-results");
  if (!form || !target) return;
  const params = new URLSearchParams(Object.fromEntries(new FormData(form).entries()));
  params.set("limit", "12");
  target.innerHTML = "<p>Buscando programas pertinentes...</p>";
  const response = await fetch(`/api/award-tables/route-search?${params}`);
  const data = await response.json();
  if (!response.ok) {
    target.innerHTML = `<div class="program-error">${escapeHtml(data.error || "Falha na busca")}</div>`;
    return;
  }
  target.innerHTML = (data.items || []).map(renderRouteProgramCard).join("") || "<p>Nenhum programa encontrado para esse trecho.</p>";
}

function renderRouteProgramCard(item) {
  const partners = item.partners || {};
  const airlines = (partners.airlines || []).slice(0, 6).map((airline) => `<b>${escapeHtml(airline)}</b>`).join("");
  return `<article class="route-program-card">
    <span>${escapeHtml(item.route_region_label)} - ${escapeHtml(item.cabin_label)}</span>
    <h3>${escapeHtml(item.name)}</h3>
    <p>${escapeHtml(item.own_airline || "Programa")} · ${escapeHtml(partners.alliance || "parceiras")}</p>
    <div class="route-program-miles">
      <div><small>Dinamica ref.</small><strong>${Number(item.dynamic.reference).toLocaleString("pt-BR")}</strong></div>
      <div><small>Fixa/ref.</small><strong>${Number(item.fixed.reference).toLocaleString("pt-BR")}</strong></div>
    </div>
    <div class="airline-programs">${airlines || "<b>Confirmar parceiras</b>"}</div>
    <small>${escapeHtml(partners.note || "Confirme disponibilidade e taxas no programa emissor.")}</small>
    <button type="button" onclick="useCatalogProgram('${escapeHtml(item.program)}')">Usar no motor</button>
  </article>`;
}

async function searchRouteAirlines(originOverride = "", destinationOverride = "") {
  const form = document.querySelector("#route-airline-form");
  const target = document.querySelector("#route-airline-results");
  if (!form || !target) return;
  const values = Object.fromEntries(new FormData(form).entries());
  const origin = routeLocationValue(originOverride || values.origin || "");
  const destination = routeLocationValue(destinationOverride || values.destination || "");
  const limit = values.limit || "12";
  if (!origin || !destination) {
    target.innerHTML = "<p>Informe origem e destino para ver as companhias prioritárias.</p>";
    return;
  }
  setFieldValue('#route-airline-form [name="origin"]', origin);
  setFieldValue('#route-airline-form [name="destination"]', destination);
  target.innerHTML = "<p>Buscando companhias prioritarias da rota...</p>";
  try {
    const response = await fetch(`/api/route/airlines?${new URLSearchParams({ origin, destination, limit })}`);
    const data = await response.json();
    if (!response.ok) {
      target.innerHTML = `<div class="program-error">${escapeHtml(data.error || "Falha ao listar companhias")}</div>`;
      return;
    }
    const items = data.airlines || [];
    target.innerHTML = items.map(renderRouteAirlineCard).join("") || "<p>Nenhuma companhia encontrada para a rota.</p>";
  } catch (error) {
    target.innerHTML = `<div class="program-error">Falha ao consultar companhias da rota.</div>`;
  }
}

function renderRouteAirlineCard(item) {
  const programs = (item.programs || []).slice(0, 4).map((program) => `<b>${escapeHtml(program)}</b>`).join("");
  return `<article class="route-airline-card">
    <span>${escapeHtml(item.iata || item.icao || "CIA")} · ${escapeHtml(item.country || "Pais")}</span>
    <h3>${escapeHtml(item.name)}</h3>
    <p>${escapeHtml(item.reason || "Companhia priorizada para a rota.")}</p>
    <div class="airline-programs">${programs || "<b>Sem programa mapeado</b>"}</div>
  </article>`;
}

function useCatalogProgram(programId) {
  const select = document.querySelector("#decision-program");
  if (!select) return;
  select.value = programId;
  updateProgramCatalogPanel();
  renderBookingPanel();
  activateAppTab("decisao", { push: true });
  toast.textContent = "Programa enviado para o motor de decisao.";
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
}

function initializeAirportMap() {
  if (typeof L === "undefined") {
    document.querySelector("#airport-map").innerHTML = '<div class="map-loading">Mapa indisponivel sem conexao com a biblioteca Leaflet. A busca em lista continua funcionando.</div>';
    return;
  }
  airportMap = L.map("airport-map", { worldCopyJump: true }).setView([15, 0], 2);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(airportMap);
  airportLayer = L.layerGroup().addTo(airportMap);
}

document.querySelector("#airport-form").addEventListener("submit", (event) => {
  event.preventDefault();
  loadAirports(document.querySelector("#airport-query").value, document.querySelector("#airport-country").value);
});

document.querySelector("#airport-reset").addEventListener("click", () => {
  document.querySelector("#airport-query").value = "";
  document.querySelector("#airport-country").value = "";
  loadAirports();
});

async function loadAirports(query = "", country = "") {
  const params = new URLSearchParams({ query, country, limit: query || country ? "1000" : "500" });
  const response = await fetch(`/api/airports?${params}`);
  const data = await response.json();
  currentAirports = data.airports || [];
  document.querySelector("#airport-status").innerHTML = data.available
    ? `Base local: ${data.total_dataset.toLocaleString("pt-BR")} aeroportos com codigo. Exibindo ${data.count.toLocaleString("pt-BR")}. Fonte: OurAirports.`
    : 'Base nao encontrada. Execute <code>python sync_airports.py</code>.';
  renderAirportList();
  renderAirportMarkers();
}

function renderAirportList() {
  const list = document.querySelector("#airport-list");
  list.innerHTML = currentAirports.slice(0, 200).map((airport, index) => `<button type="button" onclick="focusAirport(${index})"><span>${escapeHtml(airport.iata || airport.icao)}</span><div><strong>${escapeHtml(airport.city || airport.name)}</strong><small>${escapeHtml(airport.name)} · ${escapeHtml(airport.country)} · ${escapeHtml(airport.icao)}</small></div></button>`).join("") || "<p>Nenhum aeroporto encontrado.</p>";
}

function renderAirportMarkers() {
  if (!airportMap || !airportLayer) return;
  airportLayer.clearLayers();
  airportMarkers = [];
  const bounds = [];
  currentAirports.forEach((airport) => {
    const marker = L.circleMarker([airport.latitude, airport.longitude], { radius: airport.type === "large_airport" ? 5 : 4, color: "#4c21d4", weight: 1, fillColor: "#6c3cff", fillOpacity: .72 })
      .bindPopup(`<strong>${escapeHtml(airport.iata || airport.icao)} · ${escapeHtml(airport.city || "")}</strong><br>${escapeHtml(airport.name)}<br><small>${escapeHtml(airport.icao)} · ${escapeHtml(airport.country)}</small>`)
      .addTo(airportLayer);
    airportMarkers.push(marker);
    bounds.push([airport.latitude, airport.longitude]);
  });
  if (bounds.length === 1) airportMap.setView(bounds[0], 9);
  else if (bounds.length > 1 && (document.querySelector("#airport-query").value || document.querySelector("#airport-country").value)) airportMap.fitBounds(bounds, { padding: [25, 25], maxZoom: 8 });
}

function focusAirport(index) {
  const airport = currentAirports[index];
  if (!airport || !airportMap) return;
  airportMap.setView([airport.latitude, airport.longitude], 10);
  if (airportMarkers[index]) airportMarkers[index].openPopup();
}

document.querySelector("#toggle-activity").addEventListener("click", (event) => {
  document.querySelector("#activity").classList.toggle("hidden");
  event.target.textContent = document.querySelector("#activity").classList.contains("hidden") ? "Ver movimentacoes" : "Ocultar movimentacoes";
});

document.querySelector("#transfer-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const response = await fetch("/api/transfer/quote", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ amount: document.querySelector("#transfer-amount").value, bonus_percent: document.querySelector("#transfer-bonus").value }) });
  const data = await response.json();
  document.querySelector("#quote-result").textContent = response.ok
    ? `Voce recebera ${data.received.toLocaleString("pt-BR")} milhas, incluindo ${data.bonus_percent}% de bonus.`
    : data.error;
});

document.querySelector("#decision-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const result = document.querySelector("#decision-result");
  const formData = new FormData(event.currentTarget);
  const payload = Object.fromEntries(formData.entries());
  result.className = "decision-result loading-result";
  result.innerHTML = "Calculando custo e valor das milhas...";

  const response = await fetch("/api/decision", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!response.ok) {
    result.className = "decision-result error-result";
    result.innerHTML = `<h3>Nao foi possivel analisar</h3><p>${data.error}</p>`;
    return;
  }
  renderDecision(data, result);
});

let estimateTimer = null;
["cash_price", "taxes", "miles_required", "mile_value_per_thousand", "route_region", "cabin"].forEach((name) => {
  const input = document.querySelector(`#decision-form [name="${name}"]`);
  if (input) input.addEventListener(input.tagName === "SELECT" ? "change" : "input", () => {
    clearTimeout(estimateTimer);
    estimateTimer = setTimeout(updateMilesEstimate, 250);
    updateProgramCatalogPanel();
    renderCompanyTables();
    updateCpmPanel();
  });
});

["decision_program", "decision_pricing_model"].forEach((name) => {
  const input = document.querySelector(`#decision-form [name="${name}"]`);
  if (input) input.addEventListener("change", () => {
    updateProgramCatalogPanel();
    renderBookingPanel();
  });
});

["booking-origin", "booking-destination", "booking-date", "booking-travelers"].forEach((id) => {
  const input = document.querySelector(`#${id}`);
  if (input) input.addEventListener(input.type === "date" ? "change" : "input", renderBookingPanel);
});

let routeAirlineTimer = null;
["origin", "destination"].forEach((id) => {
  const input = document.querySelector(`#${id}`);
  if (input) input.addEventListener("input", () => {
    clearTimeout(routeAirlineTimer);
    routeAirlineTimer = setTimeout(() => {
      if (currentKind !== "hotel") {
        searchRouteAirlines().catch(() => {});
      }
    }, 300);
  });
});

["meta-departure", "booking-date", "booking-travelers"].forEach((id) => {
  const input = document.querySelector(`#${id}`);
  if (input) input.addEventListener(input.type === "date" ? "change" : "input", loadSeatsPresets);
});
document.querySelector('#meta-form [name="travelers"]')?.addEventListener("input", loadSeatsPresets);

document.querySelector("#apply-mile-estimate").addEventListener("click", () => {
  const estimate = Number(document.querySelector("#apply-mile-estimate").dataset.estimate || 0);
  if (!estimate) return;
  document.querySelector('#decision-form [name="miles_required"]').value = estimate;
  updateCpmPanel();
  toast.textContent = "Estimativa aplicada nas milhas exigidas.";
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
});

document.querySelector("#apply-program-catalog").addEventListener("click", () => {
  const panel = document.querySelector("#program-catalog-panel");
  const estimate = Number(panel.dataset.estimate || 0);
  if (!estimate) return;
  document.querySelector('#decision-form [name="miles_required"]').value = estimate;
  const program = selectedAwardProgram();
  const wallet = walletForProgram(program);
  if (wallet) {
    document.querySelector('#decision-form [name="current_balance"]').value = wallet.miles || 0;
    if (Number(wallet.cost_cpm) > 0) document.querySelector('#decision-form [name="acquisition_cost_cpm"]').value = wallet.cost_cpm;
  }
  updateCpmPanel();
  toast.textContent = "Tabela e saldo do programa aplicados no motor.";
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
});

async function updateMilesEstimate() {
  const panel = document.querySelector("#miles-estimate-panel");
  const value = document.querySelector("#miles-estimate-value");
  const apply = document.querySelector("#apply-mile-estimate");
  const cashPrice = document.querySelector('#decision-form [name="cash_price"]').value;
  const taxes = document.querySelector('#decision-form [name="taxes"]').value;
  const mileValue = document.querySelector('#decision-form [name="mile_value_per_thousand"]').value;
  const routeRegion = document.querySelector('#decision-form [name="route_region"]').value;
  const cabin = document.querySelector('#decision-form [name="cabin"]').value;
  if (!cashPrice || Number(cashPrice) <= 0) {
    value.textContent = "Informe o preco em dinheiro";
    apply.dataset.estimate = "";
    panel.classList.remove("ready");
    return;
  }
  try {
    const response = await fetch("/api/miles/estimate-ticket", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ cash_price: cashPrice, taxes, mile_value_per_thousand: mileValue, route_region: routeRegion, cabin }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Falha na estimativa");
    value.textContent = `${data.estimated_miles.toLocaleString("pt-BR")} milhas`;
    apply.dataset.estimate = data.estimated_miles;
    panel.classList.add("ready");
  } catch (error) {
    value.textContent = "Nao foi possivel estimar";
    apply.dataset.estimate = "";
    panel.classList.remove("ready");
  }
}

function updateCpmPanel() {
  const panel = document.querySelector("#cpm-panel");
  if (!panel) return;
  const value = document.querySelector("#cpm-value");
  const formula = document.querySelector("#cpm-formula");
  const cashPrice = Number(document.querySelector('#decision-form [name="cash_price"]').value || 0);
  const taxes = Number(document.querySelector('#decision-form [name="taxes"]').value || 0);
  const miles = Number(document.querySelector('#decision-form [name="miles_required"]').value || 0);
  if (cashPrice <= 0 || miles <= 0 || taxes < 0 || taxes >= cashPrice) {
    panel.className = "cpm-panel";
    value.textContent = "Informe preco e milhas";
    formula.textContent = "Formula: (preco em dinheiro - taxas) x 100 / milhas exigidas.";
    return;
  }
  const netCash = cashPrice - taxes;
  const cpm = netCash * 100 / miles;
  const label = cpm >= 4 ? "Excelente" : cpm >= 2 ? "Bom" : cpm >= 1.5 ? "Aceitavel" : "Fraco";
  const tone = cpm >= 4 ? "excellent" : cpm >= 2 ? "good" : cpm >= 1.5 ? "ok" : "weak";
  panel.className = `cpm-panel ${tone}`;
  value.textContent = `${cpm.toFixed(2)} cpm - ${label}`;
  formula.textContent = `(${moneyNumber(cashPrice)} - ${moneyNumber(taxes)}) x 100 / ${miles.toLocaleString("pt-BR")} milhas = ${cpm.toFixed(2)} centavos por milha.`;
}

function moneyNumber(value) {
  return Number(value || 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

function syncMilhaCertaFieldsFromSearch(payload) {
  if (!payload) return;
  const kind = payload.kind || "flight";
  const origin = routeLocationValue(payload.origin || "");
  const destination = routeLocationValue(payload.destination || "");
  const departure = payload.departure_date || "";
  const travelers = payload.travelers || "1";
  const cabin = normalizeCabin(payload.cabin || document.querySelector('#decision-form [name="cabin"]')?.value || "economy");
  const route = kind === "hotel" ? destination : `${origin || payload.origin || ""} -> ${destination || payload.destination || ""}`.trim();
  const region = inferRouteRegion(origin, destination, kind);

  setFieldValue('#quick-compare-form [name="route"]', route);
  setFieldValue('#quick-compare-form [name="travel_date"]', departure);
  setFieldValue('#quick-compare-form [name="route_region"]', region);
  setFieldValue('#quick-compare-form [name="cabin"]', cabin);

  setFieldValue('#decision-form [name="category"]', kind === "hotel" ? "hotel" : cabin === "business" || cabin === "first" ? "business" : region === "brazil" ? "domestic" : "international");
  setFieldValue('#decision-form [name="route_region"]', region);
  setFieldValue('#decision-form [name="cabin"]', cabin);

  setFieldValue("#booking-origin", origin || payload.origin || "");
  setFieldValue("#booking-destination", destination || payload.destination || "");
  setFieldValue("#booking-date", departure);
  setFieldValue("#booking-travelers", travelers);

  renderBookingPanel();
  loadSeatsPresets();
  searchRouteAirlines(origin, destination);
  updateMilesEstimate();
  updateCpmPanel();
  updateProgramCatalogPanel();
  renderCompanyTables();
}

function setFieldValue(selector, value) {
  const field = document.querySelector(selector);
  if (!field || value === undefined || value === null || value === "") return;
  field.value = value;
  field.dispatchEvent(new Event(field.tagName === "SELECT" || field.type === "date" ? "change" : "input", { bubbles: true }));
}

function normalizeCabin(value) {
  const key = String(value || "").toLowerCase();
  if (key.includes("first")) return "first";
  if (key.includes("business") || key.includes("executiva")) return "business";
  if (key.includes("premium")) return "premium_economy";
  return "economy";
}

function inferRouteRegion(origin, destination, kind) {
  if (kind === "hotel") return "other";
  const br = new Set(["GRU", "CGH", "VCP", "GIG", "SDU", "BSB", "CNF", "PLU", "SSA", "REC", "FOR", "BEL", "MAO", "CWB", "POA", "FLN", "NAT", "MCZ", "VIX", "GYN", "CGB", "IGU"]);
  const southAmerica = new Set(["EZE", "AEP", "SCL", "MVD", "LIM", "BOG", "UIO", "GYE", "ASU", "LPB", "VVI", "CCS"]);
  const northAmerica = new Set(["MIA", "MCO", "JFK", "EWR", "LGA", "BOS", "ATL", "DFW", "IAH", "ORD", "LAX", "SFO", "SEA", "YYZ", "YUL", "MEX", "CUN"]);
  const europe = new Set(["LIS", "OPO", "MAD", "BCN", "LHR", "LGW", "CDG", "ORY", "AMS", "FCO", "MXP", "LIN", "VCE", "FRA", "MUC", "ZRH", "IST"]);
  if (br.has(origin) && br.has(destination)) return "brazil";
  if (southAmerica.has(origin) || southAmerica.has(destination)) return "south_america";
  if (northAmerica.has(origin) || northAmerica.has(destination)) return "north_america";
  if (europe.has(origin) || europe.has(destination)) return "europe";
  return "other";
}

function syncBookingDefaults() {
  const origin = document.querySelector("#booking-origin");
  const destination = document.querySelector("#booking-destination");
  const date = document.querySelector("#booking-date");
  const travelers = document.querySelector("#booking-travelers");
  if (origin && !origin.value) origin.value = routeLocationValue(document.querySelector("#origin")?.value || document.querySelector("#meta-origin-label input")?.value || "GRU");
  if (destination && !destination.value) destination.value = routeLocationValue(document.querySelector("#destination")?.value || document.querySelector('#meta-form [name="destination"]')?.value || "REC");
  if (date && !date.value) date.value = document.querySelector("#travel-date")?.value || document.querySelector("#meta-departure")?.value || "";
  if (travelers && !travelers.value) travelers.value = document.querySelector("#travelers")?.value || "1";
  renderBookingPanel();
}

function routeLocationValue(value) {
  const text = String(value || "").trim();
  if (!text) return "";
  const normalized = normalizeAirportLabel(text);
  const code = airportCodeValue(normalized);
  return code || airportAliases[normalized] || text;
}

function airportCodeValue(value) {
  const text = normalizeAirportLabel(value);
  const parenthesized = text.match(/\(([A-Z0-9]{3,4})\)\s*$/);
  if (parenthesized) return parenthesized[1];
  const commaSeparated = text.split(",").pop().trim();
  if (/^[A-Z0-9]{3}$/.test(commaSeparated)) return commaSeparated;
  if (/^[A-Z0-9]{4}$/.test(commaSeparated)) return commaSeparated;
  if (/^[A-Z0-9]{3}$/.test(text)) return text;
  if (/^[A-Z0-9]{4}$/.test(text)) return text;
  return airportAliases[text] || "";
}

function normalizeAirportLabel(value) {
  return String(value || "")
    .trim()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toUpperCase();
}

function bookingContext() {
  return {
    origin: routeLocationValue(document.querySelector("#booking-origin")?.value),
    destination: routeLocationValue(document.querySelector("#booking-destination")?.value),
    date: document.querySelector("#booking-date")?.value || "",
    travelers: document.querySelector("#booking-travelers")?.value || "1",
  };
}

function renderBookingPanel() {
  const actions = document.querySelector("#booking-actions");
  const summary = document.querySelector("#booking-summary");
  if (!actions || !summary) return;
  const program = selectedAwardProgram();
  const context = bookingContext();
  const missing = [];
  if (!context.origin) missing.push("origem");
  if (!context.destination) missing.push("destino");
  if (!context.date) missing.push("data");
  const routeText = `${context.origin || "---"} -> ${context.destination || "---"} em ${context.date || "data pendente"} para ${context.travelers} passageiro(s)`;
  if (!program) {
    actions.innerHTML = "";
    summary.textContent = `Escolha um programa para montar o link. Dados atuais: ${routeText}.`;
    return;
  }
  const booking = bookingPrograms[program.program] || null;
  const url = booking ? buildBookingUrl(booking, context) : buildProgramSearchUrl(program, context);
  const label = booking ? `Abrir ${booking.name}` : `Buscar emissao ${program.name}`;
  const seatsUrl = buildSeatsAeroUrl(context);
  actions.innerHTML = `
    <a class="booking-link" href="${url}" target="_blank" rel="noopener noreferrer">${escapeHtml(label)}</a>
    <a class="booking-link secondary" href="${seatsUrl}" target="_blank" rel="noopener noreferrer">Abrir Seats.aero</a>
    <button type="button" onclick="copyBookingContext()">Copiar dados</button>
  `;
  summary.textContent = missing.length
    ? `Complete ${missing.join(", ")} antes de emitir. Dados atuais: ${routeText}.`
    : `Pronto para conferir no programa e no Seats.aero: ${program.name}, ${routeText}. Confirme milhas, taxas e disponibilidade no site aberto.`;
}

function buildBookingUrl(booking, context) {
  const params = booking.params
    .replaceAll("{origin}", encodeURIComponent(context.origin || ""))
    .replaceAll("{destination}", encodeURIComponent(context.destination || ""))
    .replaceAll("{date}", encodeURIComponent(context.date || ""))
    .replaceAll("{travelers}", encodeURIComponent(context.travelers || "1"));
  return `${booking.url}?${params}`;
}

function buildProgramSearchUrl(program, context) {
  const query = `${program.name} emitir passagem com pontos ${context.origin} ${context.destination} ${context.date}`.trim();
  return `https://www.google.com/search?q=${encodeURIComponent(query)}`;
}

function buildSeatsAeroUrl(context) {
  const params = new URLSearchParams({
    origin: context.origin || "",
    destination: context.destination || "",
    date: context.date || "",
    adults: context.travelers || "1",
    cabin: document.querySelector('#decision-form [name="cabin"]')?.value || "economy",
  });
  return `https://seats.aero/search?${params.toString()}`;
}

function copyBookingContext() {
  const program = selectedAwardProgram();
  const context = bookingContext();
  const text = [
    `Programa: ${program ? program.name : "nao selecionado"}`,
    `Origem: ${context.origin || "-"}`,
    `Destino: ${context.destination || "-"}`,
    `Ida: ${context.date || "-"}`,
    `Passageiros: ${context.travelers || "1"}`,
    `Seats.aero: ${buildSeatsAeroUrl(context)}`,
    `Milhas estimadas/exigidas: ${document.querySelector('#decision-form [name="miles_required"]').value || "-"}`,
    `Taxas: ${document.querySelector('#decision-form [name="taxes"]').value || "0"}`,
  ].join("\n");
  if (navigator.clipboard) navigator.clipboard.writeText(text);
  toast.textContent = "Dados do booking copiados.";
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
}

async function updateProgramCatalogPanel() {
  const panel = document.querySelector("#program-catalog-panel");
  if (!panel) return;
  const program = selectedAwardProgram();
  if (!program) {
    panel.dataset.estimate = "";
    panel.classList.remove("ready");
    panel.querySelector("strong").textContent = "Escolha um programa";
    panel.querySelector("p").textContent = "A tabela do programa preenche milhas, saldo salvo e custo medio quando houver dados na carteira.";
    renderPartnerPanel(null);
    return;
  }
  const model = document.querySelector("#decision-pricing-model").value;
  const cashPrice = Number(document.querySelector('#decision-form [name="cash_price"]').value || 0);
  const taxes = Number(document.querySelector('#decision-form [name="taxes"]').value || 0);
  const routeRegion = document.querySelector('#decision-form [name="route_region"]').value;
  const cabin = document.querySelector('#decision-form [name="cabin"]').value;
  const wallet = walletForProgram(program);
  if (cashPrice <= 0) {
    panel.dataset.estimate = "";
    panel.classList.remove("ready");
    panel.querySelector("strong").textContent = program.name;
    panel.querySelector("p").textContent = `${program.own_airline}. Informe o preco em dinheiro para estimar a tabela. Saldo salvo: ${wallet ? Number(wallet.miles).toLocaleString("pt-BR") : "0"} milhas.`;
    renderPartnerPanel(program);
    return;
  }
  try {
    const response = await fetch("/api/miles/estimate-ticket", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ cash_price: cashPrice, taxes, route_region: routeRegion, cabin }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Falha na tabela");
    const estimate = (data.program_estimates || []).find((item) => item.program === program.program);
    const chosen = estimate ? estimate[model] : null;
    if (!estimate || !chosen) throw new Error("Programa sem estimativa");
    panel.dataset.estimate = chosen.miles_required;
    panel.classList.add("ready");
    panel.querySelector("strong").textContent = `${program.name}: ${Number(chosen.miles_required).toLocaleString("pt-BR")} milhas`;
    panel.querySelector("p").textContent = `${program.own_airline} - faixa ${Number(chosen.low).toLocaleString("pt-BR")} a ${Number(chosen.high).toLocaleString("pt-BR")}. Saldo salvo: ${wallet ? Number(wallet.miles).toLocaleString("pt-BR") : "0"} milhas.`;
    renderPartnerPanel(program);
  } catch (error) {
    panel.dataset.estimate = "";
    panel.classList.remove("ready");
    panel.querySelector("strong").textContent = program.name;
    panel.querySelector("p").textContent = "Nao foi possivel calcular a tabela para os valores atuais.";
    renderPartnerPanel(program);
  }
}

function renderPartnerPanel(program) {
  const panel = document.querySelector("#partner-panel");
  const list = document.querySelector("#partner-list");
  if (!panel || !list) return;
  if (!program) {
    panel.classList.remove("ready");
    panel.querySelector("strong").textContent = "Escolha um programa";
    panel.querySelector("p").textContent = "As companhias parceiras aparecem aqui para orientar a busca award.";
    list.innerHTML = "";
    return;
  }
  const partners = program.partners || {};
  const airlines = partners.airlines || [];
  panel.classList.add("ready");
  panel.querySelector("strong").textContent = partners.alliance || "Parcerias do programa";
  panel.querySelector("p").textContent = `${partners.note || "Confirme disponibilidade, tabela e taxas no programa emissor."} Fonte: ${partners.source || "base local"}${partners.updated_on ? `, atualizada em ${partners.updated_on}` : ""}.`;
  list.innerHTML = airlines.map((airline) => `<span>${escapeHtml(airline)}</span>`).join("") || "<span>Confirme parceiras no programa</span>";
}

function renderDecision(data, element) {
  const money = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
  const tone = ["USE_MILES", "TRANSFER_AND_USE", "USE_MILES_AND_CASH"].includes(data.recommendation) ? "good" : data.recommendation === "PAY_CASH" ? "cash" : "neutral";
  const cashPrice = Number(document.querySelector('#decision-form [name="cash_price"]').value || 0);
  const taxes = Number(document.querySelector('#decision-form [name="taxes"]').value || 0);
  const miles = Number(document.querySelector('#decision-form [name="miles_required"]').value || 0);
  const confidence = data.warnings.length ? "Media" : data.score >= 75 ? "Alta" : "Boa";
  const sourceLabels = [
    "Preco: informado",
    "Milhas: informado/tabela",
    "Taxas: informado",
    "Programa: local",
  ];
  element.className = `decision-result ${tone}`;
  element.innerHTML = `
    <div class="score-ring" style="--score:${data.score}"><strong>${data.score}</strong><span>/100</span></div>
    <p class="result-label">RECOMENDACAO</p>
    <h3>${data.title}</h3>
    <div class="metrics">
      <div><span>Valor por milha</span><strong>${data.redemption_value_cpm.toFixed(2)} centavos</strong></div>
      <div><span>Referencia usada</span><strong>${data.target_value_cpm.toFixed(2)} centavos</strong></div>
      <div><span>Economia estimada</span><strong>${money.format(data.estimated_savings)}</strong></div>
      <div><span>Custo efetivo</span><strong>${money.format(data.effective_redemption_cost)}</strong></div>
      ${data.mixed_enabled ? `<div><span>Opcao mista</span><strong>${data.mixed_miles_required.toLocaleString("pt-BR")} + ${money.format(data.mixed_cash_amount)}</strong></div><div><span>Valor na opcao mista</span><strong>${data.mixed_value_cpm.toFixed(2)} centavos/milha</strong></div>` : ""}
    </div>
    <div class="decision-explain">
      <div><span>Confianca</span><strong>${confidence}</strong></div>
      <div><span>Formula</span><strong>(${money.format(cashPrice)} - ${money.format(taxes)}) x 100 / ${miles.toLocaleString("pt-BR")} = ${data.redemption_value_cpm.toFixed(2)} cpm</strong></div>
      <div><span>Rastreio</span><strong>${sourceLabels.join(" · ")}</strong></div>
    </div>
    <ul class="reasons">${data.reasons.map((item) => `<li>${item}</li>`).join("")}</ul>
    ${renderPlaybook(data.playbook)}
    ${data.warnings.length ? `<div class="warnings">${data.warnings.map((item) => `<p>${item}</p>`).join("")}</div>` : ""}
  `;
}

document.querySelector("#shopping-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const result = document.querySelector("#shopping-result");
  const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
  result.className = "shopping-result loading-result";
  result.innerHTML = "Calculando valor real da compra...";
  const response = await fetch("/api/shopping/decision", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!response.ok) {
    result.className = "shopping-result error-result";
    result.innerHTML = `<h3>Nao foi possivel analisar</h3><p>${escapeHtml(data.error)}</p>`;
    return;
  }
  renderShoppingDecision(data, result);
});

function renderShoppingDecision(data, element) {
  const money = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
  const tone = data.recommendation === "USE_MILES_FOR_SHOPPING" ? "good" : data.recommendation === "PAY_CASH_FOR_PRODUCT" ? "cash" : "neutral";
  element.className = `shopping-result ${tone}`;
  element.innerHTML = `<p class="result-label">RECOMENDACAO</p><h3>${escapeHtml(data.title)}</h3><div class="shopping-metrics"><div><span>Valor por milha</span><strong>${data.value_cpm.toFixed(2)} centavos</strong></div><div><span>Minimo definido</span><strong>${data.minimum_value_cpm.toFixed(2)} centavos</strong></div><div><span>Valor liquido</span><strong>${money.format(data.net_value)}</strong></div><div><span>Custo efetivo</span><strong>${money.format(data.effective_cost)}</strong></div><div><span>Economia estimada</span><strong>${money.format(data.estimated_savings)}</strong></div></div><ul class="reasons">${data.reasons.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>${data.warnings.length ? `<div class="warnings">${data.warnings.map((item) => `<p>${escapeHtml(item)}</p>`).join("")}</div>` : ""}`;
}

document.querySelector("#promotion-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
  payload.registration_required = event.currentTarget.elements.registration_required.checked;
  const response = await fetch("/api/promotions", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  const data = await response.json();
  if (!response.ok) {
    toast.textContent = data.error;
    toast.classList.add("show");
    setTimeout(() => toast.classList.remove("show"), 4000);
    return;
  }
  event.currentTarget.reset();
  document.querySelector("#promotion-start").value = new Date().toISOString().split("T")[0];
  document.querySelector("#promotion-end").value = new Date(Date.now() + 3 * 86400000).toISOString().split("T")[0];
  loadPromotions();
});

async function loadPromotions() {
  const response = await fetch("/api/promotions?include_expired=true");
  const data = await response.json();
  document.querySelector("#promotion-alert-count").textContent = data.alerts.length ? `${data.alerts.length} terminando em breve` : "Nenhum alerta urgente";
  document.querySelector("#promotion-list").innerHTML = data.promotions.map(renderPromotion).join("") || '<p class="no-promotions">Nenhuma promocao cadastrada.</p>';
  if (data.alerts.length) {
    toast.textContent = `${data.alerts.length} promocao(oes) termina(m) em ate 3 dias.`;
    toast.classList.add("show");
    setTimeout(() => toast.classList.remove("show"), 5000);
  }
}

function renderPromotion(item) {
  const labels = { active: "Ativa", upcoming: "Em breve", expired: "Encerrada" };
  const remaining = item.status === "active" ? `${item.days_remaining} dia(s) restante(s)` : item.status === "upcoming" ? `Comeca em ${item.days_until_start} dia(s)` : "Prazo encerrado";
  return `<article class="promotion-card ${item.status}"><div><span>${labels[item.status]}</span><h4>${escapeHtml(item.source_program)} → ${escapeHtml(item.destination_program)}</h4><p>${item.bonus_percent}% de bonus · ${remaining}</p></div><div><strong>Minimo ${item.minimum_points.toLocaleString("pt-BR")}</strong><small>${item.registration_required ? "Exige cadastro" : "Sem cadastro informado"}</small></div><button type="button" onclick="removePromotion('${item.id}')" aria-label="Excluir promocao">×</button></article>`;
}

async function removePromotion(id) {
  const response = await fetch(`/api/promotions/${id}`, { method: "DELETE" });
  if (response.ok) loadPromotions();
}

document.querySelector("#program-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const formData = new FormData(event.currentTarget);
  const quotes = [...document.querySelectorAll(".quote-row")].map((row) => ({
    program: row.dataset.program,
    miles_required: row.querySelector(".quote-required").value,
    current_balance: row.querySelector(".quote-balance").value,
    bonus_percent: row.querySelector(".quote-bonus").value,
  }));
  const results = document.querySelector("#program-results");
  results.classList.remove("hidden");
  results.innerHTML = "Comparando afinidade, saldo e custo da transferencia...";
  const response = await fetch("/api/programs/recommendation", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ region: formData.get("region"), goal: formData.get("goal"), bank_points: formData.get("bank_points"), quotes }),
  });
  const data = await response.json();
  if (!response.ok) {
    results.innerHTML = `<div class="program-error">${data.error}</div>`;
    return;
  }
  results.innerHTML = data.rankings.map(renderProgramRanking).join("") + renderResearchAlternatives(data.research_alternatives);
});

function renderProgramRanking(item) {
  const points = item.points_to_transfer.toLocaleString("pt-BR");
  return `<article class="program-rank ${item.position === 1 ? "winner" : ""}">
    <div class="rank-position">${item.position}</div>
    <div class="rank-main"><span>${item.status}</span><h3>${item.name}</h3><p>${item.strength}</p></div>
    <div class="rank-numbers">
      <div><span>Nota</span><strong>${item.score}/100</strong></div>
      <div><span>Pontos a transferir</span><strong>${points}</strong></div>
      <div><span>Cada 1.000 viram</span><strong>${item.miles_after_bonus_per_1000.toLocaleString("pt-BR")}</strong></div>
    </div>
    <div class="rank-details">
      ${item.reasons.map((reason) => `<p class="rank-reason">${reason}</p>`).join("")}
      ${item.warnings.map((warning) => `<p class="rank-warning">${warning}</p>`).join("")}
    </div>
  </article>`;
}

function renderResearchAlternatives(items) {
  if (!items || !items.length) return "";
  return `<section class="research-alternatives"><div><span>PROGRAMAS INTERNACIONAIS</span><h3>Alternativas para pesquisar</h3><p>Estas opcoes nao entram no ranking sem uma cotacao real.</p></div>${items.map((item) => `<article><strong>${item.name}</strong><p>${item.note}</p><small>${item.warning}</small></article>`).join("")}</section>`;
}

function renderCompanyTables() {
  const grid = document.querySelector("#company-table-grid");
  if (!grid) return;
  const route = document.querySelector('#decision-form [name="route_region"]')?.value || "brazil";
  const cabin = document.querySelector('#decision-form [name="cabin"]')?.value || "economy";
  const key = `${route}:${["premium_economy", "first"].includes(cabin) ? (cabin === "first" ? "business" : "economy") : cabin}`;
  grid.innerHTML = awardCatalog.slice(0, 36).map((program) => {
    const fixed = program.fixed_bands[key] || program.fixed_bands[`${route}:economy`] || program.fixed_bands["brazil:economy"];
    const dynamic = program.dynamic_bands[key] || program.dynamic_bands[`${route}:economy`] || program.dynamic_bands["brazil:economy"];
    return `<article>
      <span>${escapeHtml(program.own_airline || "companhia")}</span>
      <h3>${escapeHtml(program.name)}</h3>
      <p>Dinamica: ${Number(dynamic.low).toLocaleString("pt-BR")} - ${Number(dynamic.high).toLocaleString("pt-BR")}</p>
      <p>Fixa/ref.: ${Number(fixed.low).toLocaleString("pt-BR")} - ${Number(fixed.high).toLocaleString("pt-BR")}</p>
      <button type="button" onclick="useCatalogProgram('${escapeHtml(program.program)}')">Usar no motor</button>
    </article>`;
  }).join("") || "<p>Nenhuma tabela carregada.</p>";
}

function renderProgramBalanceBoard() {
  const board = document.querySelector("#program-balance-board");
  if (!board || !awardCatalog.length) return;
  const saved = new Set(walletItems.map((item) => normalizeText(item.program)));
  const pinned = awardCatalog.filter((program) => walletForProgram(program) || ["smiles", "latam_pass", "azul_fidelidade", "executive_club", "iberia_plus", "qatar_privilege_club"].includes(program.program));
  board.innerHTML = pinned.slice(0, 18).map((program) => {
    const wallet = walletForProgram(program);
    const hasSavedName = wallet && saved.has(normalizeText(wallet.program));
    return `<article class="${wallet ? "has-balance" : ""}">
      <span>${escapeHtml(program.own_airline || "programa")}</span>
      <h3>${escapeHtml(program.name)}</h3>
      <strong>${wallet ? Number(wallet.miles).toLocaleString("pt-BR") : "0"} milhas</strong>
      <p>${wallet && wallet.expires_on ? `Vence ${escapeHtml(wallet.expires_on)}` : hasSavedName ? "Saldo salvo" : "Sem saldo salvo"}${program.partners?.alliance ? ` · ${escapeHtml(program.partners.alliance)}` : ""}</p>
      <button type="button" onclick="useCatalogProgram('${escapeHtml(program.program)}')">Usar saldo/tabela</button>
    </article>`;
  }).join("");
}

document.querySelector("#hotel-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
  payload.fifth_night_free = event.currentTarget.elements.fifth_night_free.checked;
  payload.non_refundable = event.currentTarget.elements.non_refundable.checked;
  payload.alternative_refundable = event.currentTarget.elements.alternative_refundable.checked;
  payload.points_refundable = event.currentTarget.elements.points_refundable.checked;
  const result = document.querySelector("#hotel-result");
  result.className = "hotel-result loading-result";
  result.innerHTML = "Calculando custo efetivo da hospedagem...";
  const response = await fetch("/api/hotels/decision", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!response.ok) {
    result.className = "hotel-result error-result";
    result.innerHTML = `<h3>Nao foi possivel analisar</h3><p>${data.error}</p>`;
    return;
  }
  renderHotelDecision(data, result);
});

document.querySelector("#hotel-selector-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  await searchHotelSelector();
});

["destination", "checkin", "checkout"].forEach((name) => {
  document.querySelector(`#hotel-selector-form [name="${name}"]`)?.addEventListener("input", updateHotelExternalLinks);
});

async function searchHotelSelector() {
  const form = document.querySelector("#hotel-selector-form");
  const values = Object.fromEntries(new FormData(form).entries());
  const results = document.querySelector("#hotel-selector-results");
  results.innerHTML = "Pesquisando base de hoteis...";
  updateHotelExternalLinks();
  const query = values.destination || "";
  const propertyParams = new URLSearchParams({
    query,
    region: values.region || "",
    limit: "80",
  });
  const propertyResponse = await fetch(`/api/hotel-properties?${propertyParams}`);
  const propertyData = await propertyResponse.json();
  if (!propertyResponse.ok) {
    results.innerHTML = `<div class="program-error">${escapeHtml(propertyData.error || "Falha na busca")}</div>`;
    return;
  }
  hotelPropertyCatalog = propertyData.items || [];
  const programParams = new URLSearchParams({
    query,
    region: values.region || "",
    goal: values.goal || "",
    point_model: values.point_model || "",
  });
  const programResponse = await fetch(`/api/hotel-database?${programParams}`);
  const programData = await programResponse.json();
  hotelProgramCatalog = programResponse.ok ? programData.items || [] : [];
  const summary = propertyData.summary ? `<div class="hotel-db-summary"><strong>${Number(propertyData.summary.count || 0).toLocaleString("pt-BR")} hoteis</strong><span>${Number(programData.summary?.count || 0).toLocaleString("pt-BR")} programas e ${Number(programData.summary?.brands_count || 0).toLocaleString("pt-BR")} marcas</span></div>` : "";
  const properties = hotelPropertyCatalog.map(renderHotelPropertyCard).join("");
  const programs = hotelProgramCatalog.map(renderHotelSelectorCard).join("");
  results.innerHTML = `${summary}${properties ? `<div class="hotel-selector-group"><h3>Hoteis encontrados</h3>${properties}</div>` : ""}${programs ? `<div class="hotel-selector-group"><h3>Redes e programas</h3>${programs}</div>` : ""}${!properties && !programs ? "<p>Nenhum hotel ou programa encontrado para esses filtros.</p>" : ""}`;
}

function renderHotelPropertyCard(item) {
  const bestFor = (item.best_for || []).slice(0, 3).map((text) => `<p>${escapeHtml(text)}</p>`).join("");
  return `<article class="hotel-selector-card hotel-property-card">
    <div><span>${escapeHtml(item.brand || item.property_type || "hotel")}</span><h3>${escapeHtml(item.name)}</h3><small>${escapeHtml(item.city || "")}${item.country ? `, ${escapeHtml(item.country)}` : ""} - ${escapeHtml(item.program_name || item.program_id || "")}</small></div>
    <div class="selector-benefits">${bestFor || `<p>${escapeHtml(item.point_hint || "comparar dinheiro e pontos")}</p>`}</div>
    <div class="hotel-property-actions">
      <button type="button" onclick="selectHotelProperty('${escapeHtml(item.id)}')">Selecionar hotel</button>
      ${item.booking_url ? `<a href="${escapeHtml(item.booking_url)}" target="_blank" rel="noopener noreferrer">Abrir rede</a>` : ""}
    </div>
  </article>`;
}

function renderHotelSelectorCard(item) {
  const brands = (item.brands || []).slice(0, 5).map((brand) => `<span>${escapeHtml(brand)}</span>`).join("");
  const bestFor = (item.best_for || []).slice(0, 3).map((text) => `<p>${escapeHtml(text)}</p>`).join("");
  return `<article class="hotel-selector-card">
    <div><span>${escapeHtml(item.point_model || "programa")}</span><h3>${escapeHtml(item.name)}</h3><small>${escapeHtml(item.group || "")}</small></div>
    <div class="network-brands">${brands}</div>
    <div class="selector-benefits">${bestFor}</div>
    <button type="button" onclick="selectHotelProgram('${escapeHtml(item.id)}')">Selecionar no comparador</button>
  </article>`;
}

function selectHotelProperty(propertyId) {
  const property = hotelPropertyCatalog.find((item) => item.id === propertyId) || null;
  if (!property) return;
  selectedHotelProperty = property;
  const program = hotelProgramCatalog.find((item) => item.id === property.program_id) || {
    id: property.program_id,
    name: property.program_name || property.program_id,
    point_model: property.point_hint,
    award: [],
    brands: [property.brand],
    value_model: property.point_hint,
  };
  selectedHotelProgram = program;
  const defaults = hotelProgramDefaults(program);
  Object.entries(defaults.fields).forEach(([name, value]) => {
    setFieldValue(`#hotel-form [name="${name}"]`, value);
  });
  Object.entries(defaults.checks).forEach(([name, value]) => {
    const input = document.querySelector(`#hotel-form [name="${name}"]`);
    if (input) input.checked = value;
  });
  renderSelectedHotelContext(program, property);
  document.querySelector("#hotel-form")?.scrollIntoView({ behavior: "smooth", block: "center" });
}

function selectHotelProgram(programId) {
  const program = hotelProgramCatalog.find((item) => item.id === programId) || null;
  if (!program) return;
  selectedHotelProgram = program;
  const defaults = hotelProgramDefaults(program);
  Object.entries(defaults.fields).forEach(([name, value]) => {
    setFieldValue(`#hotel-form [name="${name}"]`, value);
  });
  Object.entries(defaults.checks).forEach(([name, value]) => {
    const input = document.querySelector(`#hotel-form [name="${name}"]`);
    if (input) input.checked = value;
  });
  selectedHotelProperty = null;
  renderSelectedHotelContext(program, null);
  document.querySelector("#hotel-form")?.scrollIntoView({ behavior: "smooth", block: "center" });
}

function hotelProgramDefaults(program) {
  const pointCost = {
    category_award: "2.2",
    fixed_cash_credit: "2",
    dynamic_award: "1.8",
    variable_award: "1.8",
    tiered_award: "1.5",
    cashback_credit: "1",
    discount_credit: "1",
    benefit_club: "0",
  }[program.point_model] || "2";
  const generatedValue = program.point_model === "fixed_cash_credit" ? "2" : pointCost;
  const fifthNight = (program.award || []).some((item) => normalizeText(item).includes("quinta") || normalizeText(item).includes("quatro noites"));
  return {
    fields: {
      point_cost_cpm: pointCost,
      earned_point_value_cpm: generatedValue,
      booking_channel: "direct",
    },
    checks: {
      fifth_night_free: fifthNight,
      points_refundable: true,
      alternative_refundable: true,
    },
  };
}

function renderSelectedHotelContext(program, property) {
  const target = document.querySelector("#selected-hotel-context");
  if (!target) return;
  const brands = (program.brands || []).slice(0, 4).join(", ");
  if (property) {
    target.innerHTML = `<strong>${escapeHtml(property.name)}</strong><span>${escapeHtml(property.city || "")}, ${escapeHtml(property.country || "")}</span><small>${escapeHtml(property.program_name || program.name || "")} - ${escapeHtml(property.brand || "")}</small>`;
    return;
  }
  target.innerHTML = `<strong>${escapeHtml(program.name)}</strong><span>${escapeHtml(program.value_model || program.point_model || "")}</span><small>${escapeHtml(brands)}</small>`;
}

function updateHotelExternalLinks() {
  const form = document.querySelector("#hotel-selector-form");
  if (!form) return;
  const destination = form.elements.destination?.value || "";
  const checkin = form.elements.checkin?.value || "";
  const checkout = form.elements.checkout?.value || "";
  const google = document.querySelector("#open-google-hotels");
  const rooms = document.querySelector("#open-rooms-aero");
  const params = new URLSearchParams();
  if (destination) params.set("q", destination);
  if (checkin) params.set("checkin", checkin);
  if (checkout) params.set("checkout", checkout);
  if (google) google.href = `https://www.google.com/travel/hotels${params.toString() ? "?" + params.toString() : ""}`;
  if (rooms) rooms.href = "https://rooms.aero/";
}

function renderHotelDecision(data, element) {
  const money = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
  element.className = `hotel-result ${data.recommendation === "USE_POINTS" ? "good" : "cash"}`;
  const options = (data.options || []).map((item) => {
    const detail = item.details || {};
    const badges = [
      detail.points_required ? `${Number(detail.points_required).toLocaleString("pt-BR")} pts` : "",
      detail.generated_cpm !== undefined ? `${Number(detail.generated_cpm).toFixed(2)} cpm gerado` : "",
      detail.risk_penalty ? `risco ${money.format(Number(detail.risk_penalty))}` : "",
    ].filter(Boolean).join(" - ");
    return `<article class="${item.position === 1 ? "best" : ""}"><span>#${item.position}</span><strong>${escapeHtml(item.label)}</strong><p>${money.format(Number(item.effective_total || 0))} efetivo · ${money.format(Number(item.effective_per_night || 0))}/noite</p>${badges ? `<small>${escapeHtml(badges)}</small>` : ""}</article>`;
  }).join("");
  element.innerHTML = `<p class="result-label">RECOMENDACAO</p><h3>${data.title}</h3><div class="hotel-metrics"><div><span>Melhor custo efetivo</span><strong>${money.format(Number(data.best_option?.effective_total || data.cash_effective))}</strong></div><div><span>Dinheiro calculado</span><strong>${money.format(data.cash_effective)}</strong></div><div><span>Pontos calculado</span><strong>${money.format(data.points_effective)}</strong></div><div><span>Break-even/noite</span><strong>${Number(data.break_even?.max_points_per_night || 0).toLocaleString("pt-BR")} pts</strong></div></div><div class="hotel-option-ranking">${options}</div><ul class="reasons">${data.reasons.map((item) => `<li>${item}</li>`).join("")}</ul>${renderPlaybook(data.playbook)}${data.warnings.length ? `<div class="warnings">${data.warnings.map((item) => `<p>${item}</p>`).join("")}</div>` : ""}`;
}

document.querySelector("#hotel-network-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await loadHotelNetworks(true);
});

document.querySelector("#show-hotel-networks").addEventListener("click", () => loadHotelNetworks(false));

async function loadHotelNetworks(recommend) {
  const form = document.querySelector("#hotel-network-form");
  const values = Object.fromEntries(new FormData(form).entries());
  const results = document.querySelector("#hotel-network-results");
  results.innerHTML = "Analisando redes, beneficios e elegibilidade...";
  let response;
  if (recommend) {
    response = await fetch("/api/hotel-networks/recommend", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(values) });
  } else {
    const params = new URLSearchParams({ query: values.query, region: values.region, goal: values.goal, point_model: values.point_model || "" });
    response = await fetch(`/api/hotel-networks?${params}`);
  }
  const data = await response.json();
  if (!response.ok) {
    results.innerHTML = `<div class="program-error">${escapeHtml(data.error)}</div>`;
    return;
  }
  hotelProgramCatalog = data.items || [];
  results.innerHTML = hotelProgramCatalog.map((item, index) => renderHotelNetwork(item, recommend ? index + 1 : null)).join("") || "<p>Nenhuma rede encontrada para esses filtros.</p>";
}

function renderHotelNetwork(item, position) {
  const brands = (item.brands || []).slice(0, 6).map((brand) => `<span>${escapeHtml(brand)}</span>`).join("");
  const channels = (item.earn_channels || []).slice(0, 4).map((channel) => `<p>${escapeHtml(channel)}</p>`).join("");
  return `<article class="hotel-network-card ${position === 1 ? "recommended" : ""}">
    <div class="network-title">${position ? `<span>${position}</span>` : ""}<div><small>${escapeHtml(item.group)}</small><h3>${escapeHtml(item.name)}</h3></div>${item.score !== undefined ? `<b>${item.score}/100</b>` : ""}</div>
    <div class="network-tags"><span>${escapeHtml(item.point_model || "programa")}</span>${item.goals.map((goal) => `<span>${escapeHtml(goal)}</span>`).join("")}</div>
    <div class="network-brands">${brands}</div>
    <div class="network-benefits"><div><strong>Melhor uso</strong>${(item.best_for || item.benefits).slice(0, 4).map((benefit) => `<p>${escapeHtml(benefit)}</p>`).join("")}</div><div><strong>Como gerar</strong>${channels || item.award.map((benefit) => `<p>${escapeHtml(benefit)}</p>`).join("")}</div></div>
    <div class="network-benefits"><div><strong>Beneficios</strong>${item.benefits.slice(0, 4).map((benefit) => `<p>${escapeHtml(benefit)}</p>`).join("")}</div><div><strong>Cuidados</strong>${(item.watch_for || [item.caveat]).slice(0, 4).map((warning) => `<p>${escapeHtml(warning)}</p>`).join("")}</div></div>
    ${item.reasons ? `<div class="network-reasons">${item.reasons.map((reason) => `<p>${escapeHtml(reason)}</p>`).join("")}</div>` : ""}
    <button type="button" onclick="selectHotelProgram('${escapeHtml(item.id)}')">Selecionar no comparador</button>
    <p class="network-caveat">${escapeHtml(item.caveat)}${item.warnings ? ` ${item.warnings.slice(1).map(escapeHtml).join(" ")}` : ""}</p>
  </article>`;
}

function selectOffer(provider) {
  toast.textContent = `Oferta ${provider} selecionada. Emissao simulada.`;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
}

// ─── Scraper Stealth ─────────────────────────────────────────────────────────

document.querySelector("#scraper-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  await runStealthScrape();
});

document.querySelector("#scraper-use-main-search")?.addEventListener("click", () => {
  syncScraperFormFromMainSearch(true);
  toast.textContent = "Campos do scraper ligados à busca principal.";
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
});

document.querySelector("#scraper-check-status")?.addEventListener("click", async () => {
  await checkScraperStatus();
});

document.querySelector("#refresh-scraper-status")?.addEventListener("click", async () => {
  await checkScraperStatus();
});

async function runStealthScrape() {
  const form = document.querySelector("#scraper-form");
  const result = document.querySelector("#scraper-result");
  const formData = new FormData(form);
  const payload = {
    url: formData.get("url") || "",
    kind: formData.get("kind"),
    source_id: formData.get("source_id") || "",
    origin: formData.get("origin") || "",
    destination: formData.get("destination") || "",
    departure_date: formData.get("departure_date") || "",
    return_date: formData.get("return_date") || "",
    travelers: parseInt(formData.get("travelers")) || 1,
    stealth: formData.get("stealth") === "on",
    headless: formData.get("headless") === "on",
    timeout_ms: parseInt(formData.get("timeout_ms")) || 30000,
    wait_for_selector: formData.get("wait_for_selector") || "",
    wait_for_text: formData.get("wait_for_text") || "",
    locale: formData.get("locale") || "",
    max_items: parseInt(formData.get("max_items")) || 50,
  };

  result.className = "scraper-result loading-result";
  result.innerHTML = `<div class="scraper-loading">
    <div class="spinner"></div>
    <h3>Abrindo navegador e executando scraping...</h3>
    <p>URL: ${escapeHtml(payload.url || "gerada pela rota")}</p>
    <p>Rota: ${escapeHtml(payload.origin || "---")} → ${escapeHtml(payload.destination || "---")} | ${escapeHtml(payload.departure_date || "data pendente")} | ${escapeHtml(String(payload.travelers || 1))} viajante(s)</p>
    <p>Tecnicas stealth: ${payload.stealth ? "Ativadas" : "Desativadas"} | Modo: ${payload.headless ? "Invisivel" : "Visivel"} | Timeout: ${payload.timeout_ms}ms</p>
  </div>`;

  try {
    const response = await fetch("/api/scrape/stealth", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    renderScraperResult(data, result);
  } catch (error) {
    result.className = "scraper-result error-result";
    result.innerHTML = `<h3>Falha na requisicao</h3><p>${escapeHtml(error.message)}</p>`;
  }
}

function syncScraperFormFromMainSearch(clearUrl = false) {
  const form = document.querySelector("#scraper-form");
  if (!form) return;
  const origin = routeLocationValue(document.querySelector("#origin")?.value || "");
  const destination = routeLocationValue(document.querySelector("#destination")?.value || "");
  const departureDate = document.querySelector("#travel-date")?.value || "";
  const returnDate = document.querySelector("#return-date")?.value || "";
  const travelers = document.querySelector("#travelers")?.value || "1";
  setFieldValue('#scraper-form [name="kind"]', currentKind);
  setFieldValue('#scraper-form [name="origin"]', origin);
  setFieldValue('#scraper-form [name="destination"]', destination);
  setFieldValue('#scraper-form [name="departure_date"]', departureDate);
  setFieldValue('#scraper-form [name="return_date"]', returnDate);
  setFieldValue('#scraper-form [name="travelers"]', travelers);
  if (clearUrl) {
    const urlField = document.querySelector('#scraper-form [name="url"]');
    if (urlField) urlField.value = "";
  }
}

function renderScraperResult(data, element) {
  const money = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });

  if (!data.success && !data.items?.length) {
    element.className = "scraper-result error-result";
    element.innerHTML = `
      <div class="scraper-error-detail">
        <h3>Scraping falhou</h3>
        <p>${escapeHtml(data.error || "Nao foi possivel extrair dados da pagina.")}</p>
        <div class="scraper-meta">
          <div><span>Status</span><strong>${escapeHtml(data.status || "failed")}</strong></div>
          <div><span>Tempo</span><strong>${data.total_time_ms}ms</strong></div>
          <div><span>Metodo</span><strong>${escapeHtml(data.method)}</strong></div>
          ${data.final_url ? `<div><span>URL final</span><strong>${escapeHtml(data.final_url)}</strong></div>` : ""}
          ${data.page_text_length ? `<div><span>Tam. pagina</span><strong>${data.page_text_length} chars</strong></div>` : ""}
        </div>
        ${data.html_snippet ? `<details class="scraper-html-detail"><summary>Ver HTML snippet</summary><pre>${escapeHtml(data.html_snippet)}</pre></details>` : ""}
      </div>`;
    return;
  }

  const blockedBadge = data.blocked
    ? `<span class="scraper-badge blocked">BLOQUEADO - ${escapeHtml(data.block_type.toUpperCase())}</span>`
    : data.cloudflare_bypassed
    ? `<span class="scraper-badge bypassed">CLOUDFLARE BYPASSED</span>`
    : `<span class="scraper-badge success">ACESSO DIRETO</span>`;

  element.className = `scraper-result ${data.blocked ? "blocked" : "success"}`;

  const itemsHtml = data.items.length
    ? `<div class="scraper-items"><h3>${data.items.length} item(ns) extraido(s)</h3>
        <div class="scraper-item-list">${data.items.map((item, index) => `
          <article class="scraper-item">
            <span class="item-index">${index + 1}</span>
            <div class="item-details">
              ${item.cash_price ? `<div class="item-price"><span>Preco</span><strong>${money.format(item.cash_price)}</strong></div>` : ""}
              ${item.miles ? `<div class="item-miles"><span>Milhas</span><strong>${Number(item.miles).toLocaleString("pt-BR")}</strong></div>` : ""}
              ${item.bonus_percent ? `<div class="item-bonus"><span>Bonus</span><strong>${item.bonus_percent}%</strong></div>` : ""}
            </div>
            <p class="item-summary">${escapeHtml(item.summary)}</p>
          </article>
        `).join("")}</div>`
    : `<div class="scraper-no-items"><p>Nenhum preco, milha ou bonus encontrado no texto da pagina.</p></div>`;

  element.innerHTML = `
    <div class="scraper-result-header">
      <p class="result-label">SCRAPER STEALTH</p>
      <h3>${escapeHtml(data.title || "Sem titulo")}</h3>
      ${blockedBadge}
    </div>
    <div class="scraper-meta">
      <div><span>URL</span><strong>${escapeHtml(data.final_url || data.url)}</strong></div>
      <div><span>Tempo total</span><strong>${data.total_time_ms}ms</strong></div>
      <div><span>Status</span><strong>${escapeHtml(data.status)}</strong></div>
      <div><span>Metodo</span><strong>${escapeHtml(data.method)}</strong></div>
      ${data.page_text_length ? `<div><span>Texto extraido</span><strong>${data.page_text_length} caracteres</strong></div>` : ""}
    </div>
    ${itemsHtml}
    ${data.error ? `<div class="scraper-warnings"><p>${escapeHtml(data.error)}</p></div>` : ""}
    <div class="scraper-actions">
      ${data.items.some(item => item.cash_price) ? `<button class="primary" type="button" onclick="useScraperBestCashPrice()">Usar melhor preco no motor</button>` : ""}
      ${data.items.some(item => item.miles) ? `<button class="text-button" type="button" onclick="useScraperMilesInDecision()">Usar milhas na decisao</button>` : ""}
      <button class="text-button" type="button" onclick="scraperResultHtmlSnippet()">Ver HTML</button>
    </div>
  `;
}

function useScraperBestCashPrice() {
  const resultDiv = document.querySelector("#scraper-result");
  const prices = [...resultDiv.querySelectorAll(".item-price strong")].map(el => {
    const text = el.textContent || "";
    return parseFloat(text.replace(/[R$\s.]/g, "").replace(",", "."));
  }).filter(v => v > 0);
  if (!prices.length) return;
  const best = Math.min(...prices);
  setFieldValue('#decision-form [name="cash_price"]', best.toFixed(2));
  setFieldValue('#quick-compare-form [name="cash_price"]', best.toFixed(2));
  updateMilesEstimate();
  updateCpmPanel();
  activateAppTab("decisao", { push: true });
  toast.textContent = `Melhor preco extraido (${new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" }).format(best)}) enviado para o motor.`;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3500);
}

function useScraperMilesInDecision() {
  const resultDiv = document.querySelector("#scraper-result");
  const milesValues = [...resultDiv.querySelectorAll(".item-miles strong")].map(el => {
    const text = el.textContent || "";
    return parseInt(text.replace(/[^0-9]/g, "")) || 0;
  }).filter(v => v > 0);
  if (!milesValues.length) return;
  const best = Math.min(...milesValues);
  setFieldValue('#decision-form [name="miles_required"]', String(best));
  updateCpmPanel();
  activateAppTab("decisao", { push: true });
  toast.textContent = `${best.toLocaleString("pt-BR")} milhas extraidas enviadas para o motor.`;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3500);
}

function scraperResultHtmlSnippet() {
  const htmlBlock = document.querySelector("#scraper-result .scraper-html-detail");
  if (htmlBlock) {
    htmlBlock.open = !htmlBlock.open;
    return;
  }
  toast.textContent = "HTML snippet nao disponivel. Execute um scraping primeiro.";
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 3000);
}

async function checkScraperStatus() {
  const panel = document.querySelector("#scraper-status-panel");
  const content = document.querySelector("#scraper-status-content");
  if (!panel || !content) return;
  panel.classList.remove("hidden");
  content.innerHTML = "<p>Verificando status do modulo...</p>";
  try {
    const response = await fetch("/api/scrape/stealth/status");
    const data = await response.json();
    content.innerHTML = `
      <div class="${data.ready ? "bot-ready" : "bot-missing"}">
        <strong>${data.ready ? "Modulo pronto" : "Modulo indisponivel"}</strong>
        <span>Playwright: ${data.available ? "Instalado" : "Nao instalado"} | Browser: ${data.browser_installed ? "Instalado" : "Nao instalado"}</span>
      </div>
      <div><strong>Tecnicas stealth</strong><span>${(data.stealth_techniques || []).join(", ")}</span></div>
      <div><strong>Detecao de bloqueio</strong><span>${(data.block_detection || []).join(", ")}</span></div>
      <div><strong>Extracao</strong><span>${(data.extraction || []).join(", ")}</span></div>
      ${!data.ready ? `<div><strong>Instalar</strong><span>${escapeHtml(data.install_command || "")}</span></div>` : ""}
    `;
  } catch (error) {
    content.innerHTML = `<div class="program-error"><p>${escapeHtml(error.message)}</p></div>`;
  }
}

// ─── Initialization ──────────────────────────────────────────────────────────

loadAwardCatalog().then(loadCatalog);
loadValuePrograms();
loadCardCatalog();
initializeAirportMap();
loadAirports();
loadProfiles().then(loadWallet);
loadDailyHistory();
loadDailyAlerts();
loadPromotions();
loadSeatsPresets();
loadSystemAbout();
loadReleaseChecklist();
loadSerpApiStatus();
checkScraperStatus();
updateCpmPanel();
syncBookingDefaults();
syncScraperFormFromMainSearch(false);
