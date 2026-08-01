(function () {
  const USERS_KEY = "fina.web.users.v2";
  const SESSION_KEY = "fina.web.session.v2";
  const AUTO_BACKUP_KEY = "fina.web.autoBackup.v1";
  const DEFAULT_CATEGORIES = ["Salario", "Contas", "Alimentacao", "Moradia", "Transporte", "Saude", "Lazer", "Educacao", "Investimento", "Assinaturas", "Impostos", "Outros"];
  const DEFAULT_PROFILE = {
    investorHorizon: "medium",
    investorRisk: "low",
    emergencyReserve: 0,
    monthlyInvestment: 0,
    investmentGoal: "reserve",
  };

  let state = {
    user: null,
    transactions: [],
    budgets: {},
    goals: [],
    recurring: [],
    financeCards: [],
    financeInvoices: [],
    auditLog: [],
    portfolio: [],
    financialProfile: { ...DEFAULT_PROFILE },
    editingId: "",
    editingCardId: "",
    selectedInvoiceId: "",
  };
  let baseCardCatalog = [];

  const money = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });

  function $(selector) {
    return document.querySelector(selector);
  }

  function all(selector) {
    return [...document.querySelectorAll(selector)];
  }

  function uuid() {
    return window.crypto?.randomUUID ? window.crypto.randomUUID() : `id-${Date.now()}-${Math.random().toString(16).slice(2)}`;
  }

  function todayISO() {
    return new Date().toISOString().slice(0, 10);
  }

  function currentMonth() {
    return todayISO().slice(0, 7);
  }

  function addMonths(month, offset) {
    const [year, monthIndex] = String(month || currentMonth()).split("-").map(Number);
    const date = new Date(year, (monthIndex || 1) - 1 + offset, 1);
    return date.toISOString().slice(0, 7);
  }

  function billMonthFor(dateValue, closingDay) {
    const date = new Date(`${dateValue || todayISO()}T12:00:00`);
    const close = Number(closingDay || 0);
    if (!close || date.getDate() <= close) return date.toISOString().slice(0, 7);
    return addMonths(date.toISOString().slice(0, 7), 1);
  }

  function dueDateForBill(month, dueDay) {
    const [year, monthIndex] = String(month || currentMonth()).split("-").map(Number);
    const last = new Date(year, monthIndex, 0).getDate();
    const day = Math.min(Math.max(Number(dueDay || 1), 1), last);
    return `${month}-${String(day).padStart(2, "0")}`;
  }

  function safeJson(raw, fallback) {
    try {
      return raw ? JSON.parse(raw) : fallback;
    } catch {
      return fallback;
    }
  }

  function key(namespace = "transactions") {
    return `fina.web.${namespace}.${state.user.id}`;
  }

  function parseMoney(value) {
    const text = String(value || "").trim().replace(/\s/g, "").replace(/^R\$\s?/, "");
    if (!text) return 0;
    const lastComma = text.lastIndexOf(",");
    const lastDot = text.lastIndexOf(".");
    let normalized = text;
    if (lastComma > lastDot) normalized = normalized.replace(/\./g, "").replace(",", ".");
    else if (lastDot > lastComma) {
      const decimalDigits = normalized.length - lastDot - 1;
      normalized = decimalDigits === 3 && /^\d{1,3}(\.\d{3})+$/.test(normalized)
        ? normalized.replace(/\./g, "")
        : normalized.replace(/,/g, "");
    }
    const parsed = Number(normalized);
    return Number.isFinite(parsed) ? parsed : 0;
  }

  function normalizeType(value) {
    const text = String(value || "").trim().toLowerCase();
    if (["receita", "income", "entrada", "credit", "credito"].includes(text)) return "Receita";
    return "Despesa";
  }

  function download(filename, content, type = "application/json;charset=utf-8") {
    const blob = new Blob([content], { type });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  function currentUser() {
    const users = safeJson(localStorage.getItem(USERS_KEY), []);
    if (!Array.isArray(users)) return null;
    const sessionId = sessionStorage.getItem(SESSION_KEY);
    const storedProfile = localStorage.getItem("milhacerta_profile");
    return users.find((item) => item.id === sessionId)
      || users.find((item) => item.name === storedProfile || item.email === storedProfile)
      || users[0]
      || null;
  }

  function loadState() {
    state.user = currentUser();
    if (!state.user?.id) {
      $("#finance-status").textContent = "Crie ou entre com um usuario local para usar as financas.";
      setFinanceLocked(true);
      return false;
    }
    setFinanceLocked(false);
    state.transactions = safeJson(localStorage.getItem(key("transactions")), []);
    state.budgets = safeJson(localStorage.getItem(key("budgets")), {});
    state.goals = safeJson(localStorage.getItem(key("goals")), []);
    state.recurring = safeJson(localStorage.getItem(key("recurring")), []);
    state.financeCards = safeJson(localStorage.getItem(key("financeCards")), []);
    state.financeInvoices = safeJson(localStorage.getItem(key("financeInvoices")), []);
    state.auditLog = safeJson(localStorage.getItem(key("auditLog")), []);
    state.portfolio = safeJson(localStorage.getItem(key("portfolio")), []);
    state.financialProfile = { ...DEFAULT_PROFILE, ...safeJson(localStorage.getItem(key("financialProfile")), {}) };
    $("#finance-status").textContent = `Dados financeiros locais de ${state.user.name || state.user.email || "usuario"} carregados.`;
    return true;
  }

  function setFinanceLocked(locked) {
    all("#financas input, #financas select, #financas button").forEach((element) => {
      if (element.id === "finance-refresh") return;
      element.disabled = locked;
    });
  }

  function save(namespace, value) {
    localStorage.setItem(key(namespace), JSON.stringify(value));
    saveAutoBackup();
  }

  function saveAutoBackup() {
    if (!state.user?.id) return;
    const payload = {
      version: "milhacerta-finance.v1",
      exportedAt: new Date().toISOString(),
      transactions: state.transactions,
      budgets: state.budgets,
      goals: state.goals,
      recurring: state.recurring,
      financeCards: state.financeCards,
      financeInvoices: state.financeInvoices,
      auditLog: state.auditLog,
      portfolio: state.portfolio,
      financialProfile: state.financialProfile,
    };
    localStorage.setItem(`${AUTO_BACKUP_KEY}.${state.user.id}`, JSON.stringify(payload));
  }

  function recordAudit(action, target, detail) {
    if (!state.user?.id) return;
    state.auditLog = [
      { id: uuid(), at: new Date().toISOString(), action, target, detail },
      ...state.auditLog,
    ].slice(0, 80);
    localStorage.setItem(key("auditLog"), JSON.stringify(state.auditLog));
    saveAutoBackup();
  }

  function totals() {
    const month = $("#finance-month")?.value || currentMonth();
    const monthRows = state.transactions.filter((tx) => (tx.billMonth || String(tx.tx_date || "").slice(0, 7)) === month);
    const income = monthRows.filter((tx) => tx.tx_type === "Receita").reduce((sum, tx) => sum + Number(tx.amount || 0), 0);
    const expense = monthRows.filter((tx) => tx.tx_type !== "Receita" && tx.status !== "estornada").reduce((sum, tx) => sum + Number(tx.amount || 0), 0);
    const recurring = state.recurring.reduce((sum, item) => sum + Number(item.amount || 0), 0);
    const invested = state.portfolio.reduce((sum, item) => sum + Number(item.quantity || 0) * Number(item.avgPrice || 0), 0);
    const current = state.portfolio.reduce((sum, item) => sum + Number(item.quantity || 0) * Number(item.currentPrice || item.avgPrice || 0), 0);
    return { month, income, expense, balance: income - expense, recurring, invested, current };
  }

  function render() {
    if (!loadState()) return;
    renderCategories();
    renderKpis();
    renderProfessionalDashboard();
    renderTransactions();
    renderFinanceCards();
    renderInvoices();
    renderPlanning();
    renderPortfolio();
    renderProfileForm();
    renderEducation();
    renderReports();
  }

  function renderCategories() {
    const categories = [...new Set([...DEFAULT_CATEGORIES, ...state.transactions.map((tx) => tx.category).filter(Boolean), ...Object.keys(state.budgets)])].sort();
    const list = $("#finance-category-list");
    if (list) list.innerHTML = categories.map((item) => `<option value="${escapeHtml(item)}"></option>`).join("");
  }

  function renderKpis() {
    const data = totals();
    const ratio = data.income > 0 ? Math.round((data.expense / data.income) * 100) : 0;
    $("#finance-kpis").innerHTML = [
      ["Receitas", money.format(data.income), data.month],
      ["Despesas", money.format(data.expense), `${ratio}% da renda`],
      ["Saldo", money.format(data.balance), data.balance >= 0 ? "positivo" : "negativo"],
      ["Fixos mensais", money.format(data.recurring), "recorrencias"],
      ["Cartoes", money.format(cardSpendForMonth(data.month)), `${state.financeCards.length} cadastrado(s)`],
      ["Reserva", money.format(Number(state.financialProfile.emergencyReserve || 0)), "perfil"],
      ["Portfolio", money.format(data.current), `resultado ${money.format(data.current - data.invested)}`],
    ].map(([label, value, hint]) => `<article><span>${label}</span><strong>${value}</strong><small>${hint}</small></article>`).join("");
  }

  function renderProfessionalDashboard() {
    const data = totals();
    const month = data.month;
    const cardSpend = cardSpendForMonth(month);
    const ratio = data.income > 0 ? data.expense / data.income : 0;
    const topCategories = categoryTotals(month).slice(0, 5);
    const alerts = [];
    const recommendations = [];

    for (const card of state.financeCards) {
      const spend = cardSpendForMonth(month, card.id);
      const limit = Number(card.limit || 0);
      const target = Number(card.targetMonthlySpend || 0);
      if (limit > 0 && spend / limit >= 0.8) alerts.push(`${card.name}: fatura em ${Math.round((spend / limit) * 100)}% do limite.`);
      if (target > 0 && spend < target) alerts.push(`${card.name}: faltam ${money.format(target - spend)} para o gasto minimo/beneficio.`);
      if (card.dueDay) alerts.push(`${card.name}: vencimento estimado ${dueDateForBill(month, card.dueDay)}.`);
      if (target > 0 && spend >= target) recommendations.push(`${card.name}: gasto minimo atingido; use esse valor no CPM antes de concentrar mais compras.`);
    }

    if (ratio > 0.9) alerts.push("Despesa acima de 90% da renda do mes.");
    if (data.balance < 0) recommendations.push("Saldo negativo: priorize reduzir categorias recorrentes antes de buscar mais pontos.");
    else if (cardSpend > 0) recommendations.push("Use a fatura real na aba Cartoes para calcular CPM com base no gasto efetivo.");
    if (!state.financeCards.length) recommendations.push("Cadastre pelo menos um cartao financeiro para ligar despesas, fatura e CPM.");
    if (!state.transactions.length) recommendations.push("Lance receitas e despesas para o motor recomendar dinheiro, milhas ou concentracao de cartao.");

    const actionDashboard = $("#finance-action-dashboard");
    if (actionDashboard) {
      actionDashboard.innerHTML = [
        ["Renda do mes", money.format(data.income)],
        ["Fatura total", money.format(cardSpend)],
        ["Saldo livre", money.format(data.balance)],
        ["Projecao anual de fatura", money.format(cardSpend * 12)],
      ].map(([label, value]) => `<div><strong>${label}</strong><span>${value}</span></div>`).join("");
    }

    const alertList = $("#finance-alert-list");
    if (alertList) alertList.innerHTML = alerts.slice(0, 8).map((item) => `<div><strong>${escapeHtml(item)}</strong><span>Acao recomendada no mes atual.</span></div>`).join("") || "<p>Nenhum alerta critico no mes.</p>";

    const ranking = $("#finance-category-ranking");
    if (ranking) ranking.innerHTML = topCategories.map(([category, amount]) => `<div><strong>${escapeHtml(category)}</strong><span>${money.format(amount)}</span></div>`).join("") || "<p>Nenhuma despesa categorizada.</p>";

    const recList = $("#finance-recommendations");
    if (recList) recList.innerHTML = recommendations.slice(0, 8).map((item) => `<div><strong>${escapeHtml(item)}</strong><span>Gerado pelos dados locais do usuario.</span></div>`).join("") || "<p>Dados equilibrados para o mes atual.</p>";
  }

  function filteredTransactions() {
    const search = ($("#finance-search")?.value || "").trim().toLowerCase();
    const month = $("#finance-month")?.value || "";
    const type = $("#finance-type-filter")?.value || "";
    return state.transactions
      .filter((tx) => !month || (tx.billMonth || String(tx.tx_date || "").slice(0, 7)) === month)
      .filter((tx) => !type || tx.tx_type === type)
      .filter((tx) => !search || `${tx.description} ${tx.category} ${tx.note}`.toLowerCase().includes(search))
      .sort((a, b) => String(b.tx_date || "").localeCompare(String(a.tx_date || "")));
  }

  function renderTransactions() {
    const rows = filteredTransactions();
    const target = $("#finance-transaction-list");
    target.innerHTML = rows.map((tx) => renderTransactionRow(tx, { actions: true })).join("") || "<p>Nenhum lancamento encontrado.</p>";
    bindFinanceTableActions(target);
  }

  function cardSpendForMonth(month, cardId = "") {
    return state.transactions
      .filter((tx) => tx.tx_type !== "Receita")
      .filter((tx) => !cardId || tx.cardId === cardId)
      .filter((tx) => (tx.billMonth || String(tx.tx_date || "").slice(0, 7)) === month)
      .filter((tx) => tx.status !== "estornada")
      .reduce((sum, tx) => sum + Number(tx.amount || 0), 0);
  }

  function cardExpensesForMonth(month, cardId = "") {
    return state.transactions
      .filter((tx) => tx.tx_type !== "Receita" && tx.cardId)
      .filter((tx) => !cardId || tx.cardId === cardId)
      .filter((tx) => (tx.billMonth || String(tx.tx_date || "").slice(0, 7)) === month)
      .sort((a, b) => String(b.tx_date || "").localeCompare(String(a.tx_date || "")));
  }

  function categoryTotals(month) {
    const totalsByCategory = {};
    for (const tx of state.transactions.filter((item) => item.tx_type !== "Receita" && item.status !== "estornada" && (item.billMonth || String(item.tx_date || "").slice(0, 7)) === month)) {
      totalsByCategory[tx.category || "Outros"] = (totalsByCategory[tx.category || "Outros"] || 0) + Number(tx.amount || 0);
    }
    return Object.entries(totalsByCategory).sort((a, b) => b[1] - a[1]);
  }

  function findDuplicateExpense(item) {
    return state.transactions.find((tx) => tx.cardId === item.cardId
      && tx.description === item.description
      && tx.tx_date === item.tx_date
      && Number(tx.amount || 0) === Number(item.amount || 0)
      && (tx.billMonth || "") === (item.billMonth || ""));
  }

  function invoiceId(cardId, month) {
    return `${cardId || "sem-cartao"}::${month || currentMonth()}`;
  }

  function getOrCreateInvoice(card, month) {
    const id = invoiceId(card.id, month);
    let invoice = state.financeInvoices.find((item) => item.id === id);
    if (!invoice) {
      invoice = {
        id,
        cardId: card.id,
        cardName: card.name,
        month,
        status: "aberta",
        dueDate: dueDateForBill(month, card.dueDay),
        createdAt: new Date().toISOString(),
      };
      state.financeInvoices.push(invoice);
    }
    invoice.cardName = card.name;
    invoice.dueDate = dueDateForBill(month, card.dueDay);
    return invoice;
  }

  function invoiceRecord(card, month) {
    return state.financeInvoices.find((item) => item.id === invoiceId(card.id, month))
      || {
        id: invoiceId(card.id, month),
        cardId: card.id,
        cardName: card.name,
        month,
        status: "aberta",
        dueDate: dueDateForBill(month, card.dueDay),
      };
  }

  function invoiceSummaries(month) {
    const cardIds = new Set([
      ...state.financeCards.map((card) => card.id),
      ...state.transactions.filter((tx) => tx.cardId && (tx.billMonth || String(tx.tx_date || "").slice(0, 7)) === month).map((tx) => tx.cardId),
      ...state.financeInvoices.filter((item) => item.month === month).map((item) => item.cardId),
    ]);
    return [...cardIds].map((cardId) => {
      const card = state.financeCards.find((item) => item.id === cardId) || { id: cardId, name: "Cartao removido", dueDay: 1, limit: 0, targetMonthlySpend: 0 };
      const invoice = invoiceRecord(card, month);
      const expenses = cardExpensesForMonth(month, cardId);
      const spend = expenses.filter((tx) => tx.status !== "estornada").reduce((sum, tx) => sum + Number(tx.amount || 0), 0);
      return { card, invoice, expenses, spend };
    }).filter((item) => item.spend > 0 || state.financeInvoices.some((invoice) => invoice.id === item.invoice.id));
  }

  function statusLabel(status) {
    return {
      aberta: "Aberta",
      fechada: "Fechada",
      paga: "Paga",
      pendente: "Pendente",
      confirmada: "Confirmada",
      estornada: "Estornada",
    }[status] || status || "Aberta";
  }

  function statusChip(status) {
    const normalized = String(status || "aberta").toLowerCase();
    return `<span class="status-chip ${escapeHtml(normalized)}">${escapeHtml(statusLabel(normalized))}</span>`;
  }

  function renderTransactionRow(tx, options = {}) {
    const isCardExpense = Boolean(tx.cardId);
    const status = tx.status || (tx.tx_type === "Receita" ? "confirmada" : "pendente");
    const parcel = Number(tx.installments || 1) > 1 ? `${tx.installmentNumber || 1}/${tx.installments}` : "";
    const meta = [
      tx.billMonth ? `Fatura ${tx.billMonth}` : "",
      tx.dueDate ? `Vence ${tx.dueDate}` : "",
      tx.cardName || tx.account || tx.tx_type || "",
      parcel ? `Parcela ${parcel}` : "",
    ].filter(Boolean).join(" | ");
    const actions = options.actions ? `<div class="row-actions">
      <button type="button" data-finance-edit="${escapeHtml(tx.id)}">Editar</button>
      ${isCardExpense ? `<button type="button" data-tx-status="confirmada" data-tx-id="${escapeHtml(tx.id)}">Confirmar</button><button type="button" data-tx-status="paga" data-tx-id="${escapeHtml(tx.id)}">Pagar</button><button type="button" data-tx-status="estornada" data-tx-id="${escapeHtml(tx.id)}">Estornar parcela</button>${tx.groupId ? `<button type="button" data-tx-status="estornada" data-tx-group="${escapeHtml(tx.groupId)}">Estornar compra</button>` : ""}` : ""}
    </div>` : "";
    return `<div class="finance-table-row">
      <span>${escapeHtml(tx.tx_date || "")}</span>
      <strong>${escapeHtml(tx.description || "")}</strong>
      <small>${escapeHtml(tx.category || "Sem categoria")} | ${escapeHtml(meta)}</small>
      ${statusChip(status)}
      <b>${money.format(Number(tx.amount || 0))}</b>
      ${actions}
    </div>`;
  }

  function bindFinanceTableActions(root) {
    if (!root) return;
    root.querySelectorAll("[data-finance-edit]").forEach((button) => button.addEventListener("click", () => editTransaction(button.dataset.financeEdit)));
    root.querySelectorAll("[data-tx-status]").forEach((button) => button.addEventListener("click", () => updateTransactionStatus(button.dataset.txId, button.dataset.txGroup, button.dataset.txStatus)));
  }

  function updateTransactionStatus(txId, groupId, status) {
    const changed = [];
    state.transactions = state.transactions.map((tx) => {
      if ((groupId && tx.groupId === groupId) || (!groupId && tx.id === txId)) {
        changed.push(tx.description);
        return { ...tx, status };
      }
      return tx;
    });
    save("transactions", state.transactions);
    recordAudit("atualizou", groupId ? "compra" : "parcela", `${statusLabel(status)}: ${changed[0] || txId || groupId}`);
    render();
  }

  function selectedFinanceCardId() {
    return $("#finance-card-select")?.value || state.financeCards[0]?.id || "";
  }

  async function loadBaseCardCatalog() {
    const select = $("#finance-base-card-select");
    if (!select) return;
    try {
      const response = await fetch("/api/cards/catalog");
      const data = await response.json();
      baseCardCatalog = Array.isArray(data.items) ? data.items : [];
      renderBaseCardSelect();
    } catch {
      select.innerHTML = `<option value="">Base de cartoes indisponivel</option>`;
    }
  }

  function renderBaseCardSelect() {
    const select = $("#finance-base-card-select");
    if (!select) return;
    const current = select.value;
    select.innerHTML = `<option value="">Selecionar cartao da base</option>${baseCardCatalog.map((card) => `<option value="${escapeHtml(card.id)}">${escapeHtml(card.name)} - ${escapeHtml(card.linked_program || card.issuer || "")}</option>`).join("")}`;
    if (baseCardCatalog.some((card) => card.id === current)) select.value = current;
  }

  function applyBaseCardToFinanceForm() {
    const form = $("#finance-card-form");
    const card = baseCardCatalog.find((item) => item.id === form?.elements.catalogId.value);
    if (!form || !card) return;
    form.elements.name.value = card.name || "";
    form.elements.issuer.value = card.issuer || "";
    form.elements.catalogName.value = card.name || "";
    if (form.elements.program && card.linked_program) {
      const exists = [...form.elements.program.options].some((option) => option.value === card.linked_program);
      if (!exists) form.elements.program.add(new Option(card.linked_program, card.linked_program));
      form.elements.program.value = card.linked_program;
    }
    if (form.elements.targetMonthlySpend && card.fee_policy?.minimum_spend) {
      form.elements.targetMonthlySpend.value = card.fee_policy.minimum_spend;
    }
    if (form.elements.limit && !form.elements.limit.value) form.elements.limit.placeholder = "Informe seu limite real";
  }

  function renderFinanceCards() {
    const programSelect = $("#finance-card-program");
    if (programSelect) {
      const programs = [...new Set([
        "Livelo",
        "Esfera",
        "LATAM Pass",
        "Smiles",
        "Azul Fidelidade",
        "AAdvantage",
        ...state.financeCards.map((card) => card.program).filter(Boolean),
      ])].sort((a, b) => a.localeCompare(b, "pt-BR"));
      const current = programSelect.value;
      programSelect.innerHTML = `<option value="">Nao vincular</option>${programs.map((item) => `<option value="${escapeHtml(item)}">${escapeHtml(item)}</option>`).join("")}`;
      if (programs.includes(current)) programSelect.value = current;
    }

    const expenseSelect = $("#finance-card-select");
    if (expenseSelect) {
      const current = expenseSelect.value;
      expenseSelect.innerHTML = state.financeCards.length
        ? state.financeCards.map((card) => `<option value="${escapeHtml(card.id)}">${escapeHtml(card.name)}</option>`).join("")
        : `<option value="">Cadastre um cartao primeiro</option>`;
      if (state.financeCards.some((card) => card.id === current)) expenseSelect.value = current;
    }

    const month = $("#finance-month")?.value || currentMonth();
    const list = $("#finance-card-list");
    if (list) {
      list.innerHTML = state.financeCards.map((card) => {
        const spend = cardSpendForMonth(month, card.id);
        const limit = Number(card.limit || 0);
        const pct = limit > 0 ? Math.round((spend / limit) * 100) : 0;
        const target = Number(card.targetMonthlySpend || 0);
        const gap = target > 0 ? Math.max(0, target - spend) : 0;
        return `<div><span><strong>${escapeHtml(card.name)}</strong><p>${escapeHtml(card.issuer || "Sem banco")} | ${escapeHtml(card.program || "sem programa")} | ${money.format(spend)} na fatura${limit > 0 ? ` | ${pct}% do limite` : ""}${target > 0 ? ` | falta ${money.format(gap)}` : ""}</p></span><button type="button" data-finance-card-edit="${escapeHtml(card.id)}">Editar</button></div>`;
      }).join("") || "<p>Nenhum cartao financeiro cadastrado.</p>";
    }

    const monthLabel = $("#finance-card-month-label");
    if (monthLabel) monthLabel.textContent = month;
    const selectedId = selectedFinanceCardId();
    const rows = cardExpensesForMonth(month, selectedId);
    const expenseList = $("#finance-card-expense-list");
    if (expenseList) {
      expenseList.innerHTML = rows.map((tx) => renderTransactionRow(tx, { actions: true })).join("") || "<p>Nenhuma despesa de cartao neste mes.</p>";
      bindFinanceTableActions(expenseList);
    }

    all("[data-finance-card-edit]").forEach((button) => button.addEventListener("click", () => editFinanceCard(button.dataset.financeCardEdit)));
    publishFinanceCardData();
  }

  function renderInvoices() {
    const month = $("#finance-month")?.value || currentMonth();
    const summaries = invoiceSummaries(month);
    if (!state.selectedInvoiceId || !summaries.some((item) => item.invoice.id === state.selectedInvoiceId)) {
      state.selectedInvoiceId = summaries[0]?.invoice.id || "";
    }
    const list = $("#finance-invoice-list");
    if (list) {
      list.innerHTML = summaries.map(({ card, invoice, spend }) => {
        const limit = Number(card.limit || 0);
        const target = Number(card.targetMonthlySpend || 0);
        const limitPct = limit > 0 ? Math.min(100, Math.round((spend / limit) * 100)) : 0;
        const targetPct = target > 0 ? Math.min(100, Math.round((spend / target) * 100)) : 0;
        return `<button type="button" class="${invoice.id === state.selectedInvoiceId ? "active" : ""}" data-invoice-select="${escapeHtml(invoice.id)}">
          <span>${escapeHtml(card.name)}</span>
          <strong>${money.format(spend)}</strong>
          <small>${escapeHtml(invoice.month)} | vence ${escapeHtml(invoice.dueDate || "")} ${statusChip(invoice.status)}</small>
          ${limit > 0 ? `<i style="--pct:${limitPct}%"><em></em></i><small>Limite ${limitPct}%</small>` : ""}
          ${target > 0 ? `<i style="--pct:${targetPct}%"><em></em></i><small>Beneficio ${targetPct}%</small>` : ""}
        </button>`;
      }).join("") || "<p>Nenhuma fatura encontrada para este mes.</p>";
      list.querySelectorAll("[data-invoice-select]").forEach((button) => button.addEventListener("click", () => {
        state.selectedInvoiceId = button.dataset.invoiceSelect;
        renderInvoices();
      }));
    }

    const selected = summaries.find((item) => item.invoice.id === state.selectedInvoiceId);
    const title = $("#finance-invoice-title");
    const actions = $("#finance-invoice-actions");
    const detail = $("#finance-invoice-detail");
    if (!selected) {
      if (title) title.textContent = "Selecione uma fatura";
      if (actions) actions.innerHTML = "";
      if (detail) detail.innerHTML = "<p>Nenhuma fatura selecionada.</p>";
      return;
    }
    if (title) title.textContent = `${selected.card.name} | ${selected.invoice.month} | ${money.format(selected.spend)}`;
    if (actions) {
      actions.innerHTML = `
        <button class="text-button" type="button" data-invoice-status="fechada">Fechar fatura</button>
        <button class="text-button" type="button" data-invoice-status="paga">Marcar paga</button>
        <button class="text-button" type="button" data-invoice-status="aberta">Reabrir</button>
        <button class="text-button" id="finance-invoice-cpm" type="button">Usar no CPM</button>
      `;
      actions.querySelectorAll("[data-invoice-status]").forEach((button) => button.addEventListener("click", () => updateInvoiceStatus(selected.invoice.id, button.dataset.invoiceStatus)));
      actions.querySelector("#finance-invoice-cpm")?.addEventListener("click", () => syncInvoiceToCpm(selected.invoice.id));
    }
    if (detail) {
      detail.innerHTML = selected.expenses.map((tx) => renderTransactionRow(tx, { actions: true })).join("") || "<p>Nenhuma despesa nesta fatura.</p>";
      bindFinanceTableActions(detail);
    }
  }

  function updateInvoiceStatus(id, status) {
    const [cardId, month] = String(id).split("::");
    const card = state.financeCards.find((item) => item.id === cardId);
    if (!card) return;
    const invoice = getOrCreateInvoice(card, month);
    invoice.status = status;
    invoice.updatedAt = new Date().toISOString();
    if (status === "paga") {
      invoice.paidAt = invoice.updatedAt;
      state.transactions = state.transactions.map((tx) => tx.cardId === cardId && (tx.billMonth || String(tx.tx_date || "").slice(0, 7)) === month && tx.status !== "estornada" ? { ...tx, status: "paga" } : tx);
      save("transactions", state.transactions);
    }
    save("financeInvoices", state.financeInvoices);
    recordAudit("atualizou", "fatura", `${card.name} ${month}: ${statusLabel(status)}`);
    render();
  }

  function syncInvoiceToCpm(id) {
    const [cardId, month] = String(id).split("::");
    const card = state.financeCards.find((item) => item.id === cardId);
    const spend = cardSpendForMonth(month, cardId);
    if (!card || spend <= 0) return;
    if (window.MilhaCertaApplyFinanceCardSpend) {
      window.MilhaCertaApplyFinanceCardSpend({ card, month, spend });
    }
  }

  function clearFinanceCardForm() {
    state.editingCardId = "";
    $("#finance-card-form")?.reset();
  }

  function editFinanceCard(id) {
    const card = state.financeCards.find((item) => item.id === id);
    if (!card) return;
    state.editingCardId = id;
    const form = $("#finance-card-form");
    for (const [name, value] of Object.entries(card)) {
      if (form.elements[name]) form.elements[name].value = value;
    }
    if (form.elements.catalogId && card.catalogId) form.elements.catalogId.value = card.catalogId;
  }

  function renderPlanning() {
    const data = totals();
    const expensesByCategory = {};
    for (const tx of state.transactions.filter((item) => item.tx_type !== "Receita" && item.status !== "estornada" && (item.billMonth || String(item.tx_date || "").slice(0, 7)) === data.month)) {
      expensesByCategory[tx.category || "Outros"] = (expensesByCategory[tx.category || "Outros"] || 0) + Number(tx.amount || 0);
    }
    $("#finance-budget-list").innerHTML = Object.entries(state.budgets).map(([category, limit]) => {
      const used = expensesByCategory[category] || 0;
      const pct = Number(limit) > 0 ? Math.round((used / Number(limit)) * 100) : 0;
      return `<div><span><strong>${escapeHtml(category)}</strong><p>${money.format(used)} de ${money.format(limit)} (${pct}%)</p></span><button type="button" data-budget-delete="${escapeHtml(category)}">Excluir</button></div>`;
    }).join("") || "<p>Nenhum limite cadastrado.</p>";
    $("#finance-plan-list").innerHTML = [
      ...state.goals.map((goal) => `<div><span><strong>${escapeHtml(goal.name)}</strong><p>${money.format(goal.current)} de ${money.format(goal.target)}</p></span><button type="button" data-goal-delete="${escapeHtml(goal.id)}">Excluir</button></div>`),
      ...state.recurring.map((item) => `<div><span><strong>${escapeHtml(item.description)}</strong><p>${money.format(item.amount)} | ${escapeHtml(item.category || "Recorrente")}</p></span><button type="button" data-recurring-delete="${escapeHtml(item.id)}">Excluir</button></div>`),
    ].join("") || "<p>Nenhuma meta ou recorrencia cadastrada.</p>";
    all("[data-budget-delete]").forEach((button) => button.addEventListener("click", () => deleteBudget(button.dataset.budgetDelete)));
    all("[data-goal-delete]").forEach((button) => button.addEventListener("click", () => deleteGoal(button.dataset.goalDelete)));
    all("[data-recurring-delete]").forEach((button) => button.addEventListener("click", () => deleteRecurring(button.dataset.recurringDelete)));
  }

  function renderPortfolio() {
    $("#finance-portfolio-list").innerHTML = state.portfolio.map((item) => {
      const invested = Number(item.quantity || 0) * Number(item.avgPrice || 0);
      const current = Number(item.quantity || 0) * Number(item.currentPrice || item.avgPrice || 0);
      return `<div><span><strong>${escapeHtml(item.name)}</strong><p>${escapeHtml(item.type)} | investido ${money.format(invested)} | atual ${money.format(current)}</p></span><button type="button" data-portfolio-delete="${escapeHtml(item.id)}">Excluir</button></div>`;
    }).join("") || "<p>Nenhum ativo cadastrado.</p>";
    all("[data-portfolio-delete]").forEach((button) => button.addEventListener("click", () => deletePortfolio(button.dataset.portfolioDelete)));
  }

  function renderProfileForm() {
    const form = $("#finance-profile-form");
    if (!form) return;
    for (const [name, value] of Object.entries(state.financialProfile)) {
      if (form.elements[name]) form.elements[name].value = value;
    }
  }

  function renderEducation() {
    const data = totals();
    const ratio = data.income > 0 ? data.expense / data.income : 0;
    const reserveTarget = Math.max(data.expense * 6, data.income * 3);
    const lessons = [
      data.income <= 0 ? "Cadastre renda para medir gasto, saldo e capacidade de aporte." : `Sua despesa do mes consome ${Math.round(ratio * 100)}% da renda.`,
      Number(state.financialProfile.emergencyReserve || 0) < reserveTarget ? `Reserva alvo estimada: ${money.format(reserveTarget)}.` : "Reserva declarada cobre a meta estimada.",
      data.balance > 0 ? `Saldo positivo de ${money.format(data.balance)} pode virar aporte, reserva ou meta.` : "Saldo negativo exige revisar categorias antes de aumentar risco.",
      state.recurring.length ? `Fixos cadastrados: ${money.format(data.recurring)} por mes.` : "Cadastre recorrencias para antecipar o gasto fixo mensal.",
    ];
    $("#finance-education").innerHTML = lessons.map((item) => `<div><strong>${escapeHtml(item)}</strong><span>Atualizado pelos lancamentos locais.</span></div>`).join("");
    $("#finance-diagnosis").innerHTML = [
      ["Saude do mes", data.balance >= 0 ? "Saldo positivo" : "Saldo negativo"],
      ["Gasto sobre renda", data.income > 0 ? `${Math.round(ratio * 100)}%` : "sem renda"],
      ["Metas", `${state.goals.length} cadastrada(s)`],
      ["Ativos", `${state.portfolio.length} item(ns)`],
    ].map(([label, value]) => `<div><strong>${label}</strong><span>${value}</span></div>`).join("");
  }

  function renderReports() {
    const data = totals();
    $("#finance-report-list").innerHTML = [
      ["Mes analisado", data.month],
      ["Receitas", money.format(data.income)],
      ["Despesas", money.format(data.expense)],
      ["Fatura cartoes", money.format(cardSpendForMonth(data.month))],
      ["Saldo", money.format(data.balance)],
      ["Portfolio atual", money.format(data.current)],
    ].map(([label, value]) => `<div><strong>${label}</strong><span>${value}</span></div>`).join("");
    const audit = $("#finance-audit-list");
    if (audit) {
      audit.innerHTML = state.auditLog.slice(0, 12).map((item) => `<div><strong>${escapeHtml(item.action)} ${escapeHtml(item.target)}</strong><span>${escapeHtml(item.detail || "")} | ${new Date(item.at).toLocaleString("pt-BR")}</span></div>`).join("") || "<p>Nenhuma alteracao auditada.</p>";
    }
  }

  function editTransaction(id) {
    const tx = state.transactions.find((item) => item.id === id);
    if (!tx) return;
    state.editingId = id;
    const form = $("#finance-transaction-form");
    for (const [name, value] of Object.entries(tx)) {
      if (form.elements[name]) form.elements[name].value = value;
    }
  }

  function clearTransactionForm() {
    state.editingId = "";
    const form = $("#finance-transaction-form");
    form?.reset();
    if (form?.elements.tx_date) form.elements.tx_date.value = todayISO();
    if (form?.elements.tx_type) form.elements.tx_type.value = "Despesa";
  }

  function handleTransaction(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const existing = state.transactions.find((tx) => tx.id === (form.elements.id.value || state.editingId)) || {};
    const item = {
      id: form.elements.id.value || state.editingId || uuid(),
      tx_date: form.elements.tx_date.value || todayISO(),
      description: form.elements.description.value.trim(),
      category: form.elements.category.value.trim() || "Outros",
      amount: parseMoney(form.elements.amount.value),
      tx_type: form.elements.tx_type.value,
      account: form.elements.account.value.trim(),
      note: form.elements.note.value.trim(),
      cardId: form.elements.cardId?.value || existing.cardId || "",
      cardName: form.elements.cardName?.value || existing.cardName || "",
      billMonth: existing.billMonth || String(form.elements.tx_date.value || todayISO()).slice(0, 7),
      dueDate: existing.dueDate || "",
      groupId: existing.groupId || "",
      status: existing.status || "confirmada",
      installments: Number(form.elements.installments?.value || existing.installments || 1),
      installmentNumber: Number(existing.installmentNumber || 1),
    };
    const index = state.transactions.findIndex((tx) => tx.id === item.id);
    if (index >= 0) state.transactions[index] = item;
    else state.transactions.push(item);
    save("transactions", state.transactions);
    recordAudit(index >= 0 ? "atualizou" : "criou", "lancamento", item.description);
    clearTransactionForm();
    render();
  }

  function deleteTransaction() {
    if (!state.editingId) return;
    const tx = state.transactions.find((item) => item.id === state.editingId);
    state.transactions = state.transactions.filter((tx) => tx.id !== state.editingId);
    save("transactions", state.transactions);
    recordAudit("excluiu", "lancamento", tx?.description || state.editingId);
    clearTransactionForm();
    render();
  }

  function handleFinanceCard(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const item = {
      id: form.elements.id.value || state.editingCardId || uuid(),
      catalogId: form.elements.catalogId.value,
      name: form.elements.name.value.trim(),
      issuer: form.elements.issuer.value.trim(),
      program: form.elements.program.value,
      catalogName: form.elements.catalogName.value.trim(),
      closingDay: Number(form.elements.closingDay.value || 0),
      dueDay: Number(form.elements.dueDay.value || 0),
      limit: parseMoney(form.elements.limit.value),
      targetMonthlySpend: parseMoney(form.elements.targetMonthlySpend.value),
    };
    const index = state.financeCards.findIndex((card) => card.id === item.id);
    if (index >= 0) state.financeCards[index] = item;
    else state.financeCards.push(item);
    save("financeCards", state.financeCards);
    recordAudit(index >= 0 ? "atualizou" : "criou", "cartao", item.name);
    clearFinanceCardForm();
    render();
  }

  function handleFinanceCardExpense(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const card = state.financeCards.find((item) => item.id === form.elements.cardId.value);
    if (!card) {
      $("#finance-status").textContent = "Cadastre ou selecione um cartao financeiro antes de lancar despesa.";
      return;
    }
    const installments = Math.max(1, Number(form.elements.installments.value || 1));
    const amount = parseMoney(form.elements.amount.value);
    const installmentAmount = Math.round((amount / installments) * 100) / 100;
    const txDate = form.elements.tx_date.value || todayISO();
    const firstBillMonth = form.elements.billMonth.value || billMonthFor(txDate, card.closingDay);
    const groupId = uuid();
    const items = Array.from({ length: installments }, (_, index) => {
      const billMonth = addMonths(firstBillMonth, index);
      return {
        id: uuid(),
        groupId,
        tx_date: txDate,
        billMonth,
        dueDate: dueDateForBill(billMonth, card.dueDay),
        description: installments > 1 ? `${form.elements.description.value.trim()} (${index + 1}/${installments})` : form.elements.description.value.trim(),
        category: form.elements.category.value.trim() || "Outros",
        amount: index === installments - 1 ? Math.round((amount - installmentAmount * (installments - 1)) * 100) / 100 : installmentAmount,
        tx_type: "Despesa",
        account: card.name,
        note: `Despesa cadastrada no cartao ${card.name}.`,
        cardId: card.id,
        cardName: card.name,
        installments,
        installmentNumber: index + 1,
        status: form.elements.status.value || "confirmada",
      };
    });
    if (findDuplicateExpense(items[0])) {
      $("#finance-status").textContent = "Possivel duplicidade detectada. A despesa nao foi cadastrada novamente.";
      return;
    }
    state.transactions.push(...items);
    [...new Set(items.map((item) => item.billMonth))].forEach((month) => getOrCreateInvoice(card, month));
    save("transactions", state.transactions);
    save("financeInvoices", state.financeInvoices);
    recordAudit("criou", "despesa_cartao", `${card.name}: ${money.format(amount)} em ${installments}x`);
    form.reset();
    if (form.elements.tx_date) form.elements.tx_date.value = todayISO();
    if (form.elements.billMonth) form.elements.billMonth.value = currentMonth();
    if (form.elements.installments) form.elements.installments.value = 1;
    if (form.elements.status) form.elements.status.value = "confirmada";
    render();
  }

  function deleteFinanceCard() {
    if (!state.editingCardId) return;
    const card = state.financeCards.find((item) => item.id === state.editingCardId);
    state.financeCards = state.financeCards.filter((item) => item.id !== state.editingCardId);
    state.financeInvoices = state.financeInvoices.filter((item) => item.cardId !== state.editingCardId);
    state.transactions = state.transactions.map((tx) => tx.cardId === state.editingCardId ? { ...tx, cardId: "", cardName: "", account: tx.account === card?.name ? "" : tx.account } : tx);
    save("financeCards", state.financeCards);
    save("financeInvoices", state.financeInvoices);
    save("transactions", state.transactions);
    recordAudit("excluiu", "cartao", card?.name || state.editingCardId);
    clearFinanceCardForm();
    render();
  }

  function deleteBudget(category) {
    delete state.budgets[category];
    save("budgets", state.budgets);
    recordAudit("excluiu", "orcamento", category);
    render();
  }

  function deleteGoal(id) {
    const item = state.goals.find((goal) => goal.id === id);
    state.goals = state.goals.filter((item) => item.id !== id);
    save("goals", state.goals);
    recordAudit("excluiu", "meta", item?.name || id);
    render();
  }

  function deleteRecurring(id) {
    const item = state.recurring.find((recurring) => recurring.id === id);
    state.recurring = state.recurring.filter((item) => item.id !== id);
    save("recurring", state.recurring);
    recordAudit("excluiu", "recorrencia", item?.description || id);
    render();
  }

  function deletePortfolio(id) {
    const item = state.portfolio.find((portfolio) => portfolio.id === id);
    state.portfolio = state.portfolio.filter((item) => item.id !== id);
    save("portfolio", state.portfolio);
    recordAudit("excluiu", "ativo", item?.name || id);
    render();
  }

  function exportCsv() {
    const header = ["data_compra", "mes_fatura", "vencimento", "descricao", "categoria", "tipo", "valor", "conta", "cartao", "status", "parcela", "parcelas", "observacao"];
    const rows = filteredTransactions().map((tx) => [tx.tx_date, tx.billMonth, tx.dueDate, tx.description, tx.category, tx.tx_type, String(tx.amount).replace(".", ","), tx.account, tx.cardName, tx.status, tx.installmentNumber || "", tx.installments || "", tx.note]
      .map((value) => `"${String(value || "").replace(/"/g, '""')}"`).join(";"));
    download(`financas_${todayISO()}.csv`, `\ufeff${header.join(";")}\n${rows.join("\n")}`, "text/csv;charset=utf-8");
  }

  function exportJson() {
    const payload = {
      version: "milhacerta-finance.v1",
      exportedAt: new Date().toISOString(),
      transactions: state.transactions,
      budgets: state.budgets,
      goals: state.goals,
      recurring: state.recurring,
      financeCards: state.financeCards,
      financeInvoices: state.financeInvoices,
      auditLog: state.auditLog,
      portfolio: state.portfolio,
      financialProfile: state.financialProfile,
    };
    download(`financas_backup_${todayISO()}.json`, JSON.stringify(payload, null, 2));
  }

  function exportReport() {
    const data = totals();
    const cardSpend = cardSpendForMonth(data.month);
    const categories = categoryTotals(data.month).map(([category, amount]) => `<li>${escapeHtml(category)}: ${money.format(amount)}</li>`).join("");
    const html = `<!doctype html><meta charset="utf-8"><title>Relatorio financeiro</title><h1>Relatorio financeiro</h1><p>Usuario: ${escapeHtml(state.user.name || state.user.email || state.user.id)}</p><p>Mes: ${data.month}</p><p>Receitas: ${money.format(data.income)}</p><p>Despesas: ${money.format(data.expense)}</p><p>Fatura de cartoes: ${money.format(cardSpend)}</p><p>Saldo: ${money.format(data.balance)}</p><h2>Categorias</h2><ul>${categories}</ul>`;
    download(`financas_relatorio_${todayISO()}.html`, html, "text/html;charset=utf-8");
  }

  async function importJsonFile(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    const payload = JSON.parse(await file.text());
      state.transactions = Array.isArray(payload.transactions) ? payload.transactions.map((tx) => ({
        id: tx.id || uuid(),
        tx_date: tx.tx_date || tx.date || tx.data || todayISO(),
        description: tx.description || tx.descricao || tx.name || "",
        category: tx.category || tx.categoria || "Outros",
        amount: parseMoney(tx.amount ?? tx.valor ?? tx.value ?? 0),
        tx_type: normalizeType(tx.tx_type || tx.tipo || tx.type),
        account: tx.account || tx.accountId || "",
        cardId: tx.cardId || tx.card_id || "",
        cardName: tx.cardName || tx.card_name || tx.cartao || "",
        billMonth: tx.billMonth || tx.bill_month || tx.mes_fatura || String(tx.tx_date || tx.date || tx.data || todayISO()).slice(0, 7),
        dueDate: tx.dueDate || tx.due_date || tx.vencimento || "",
        groupId: tx.groupId || tx.group_id || "",
        status: tx.status || "confirmada",
        installmentNumber: Number(tx.installmentNumber || tx.installment_number || tx.parcela || 1),
        installments: Number(tx.installments || tx.parcelas || 1),
        note: tx.note || tx.observacao || "",
      })) : [];
    state.budgets = payload.budgets || {};
    state.goals = Array.isArray(payload.goals) ? payload.goals : [];
    state.recurring = Array.isArray(payload.recurring) ? payload.recurring : [];
    state.financeCards = Array.isArray(payload.financeCards) ? payload.financeCards : [];
    state.financeInvoices = Array.isArray(payload.financeInvoices) ? payload.financeInvoices : [];
    state.auditLog = Array.isArray(payload.auditLog) ? payload.auditLog : [];
    state.portfolio = Array.isArray(payload.portfolio) ? payload.portfolio : [];
    state.financialProfile = { ...DEFAULT_PROFILE, ...(payload.financialProfile || {}) };
    save("transactions", state.transactions);
    save("budgets", state.budgets);
    save("goals", state.goals);
    save("recurring", state.recurring);
    save("financeCards", state.financeCards);
    save("financeInvoices", state.financeInvoices);
    save("auditLog", state.auditLog);
    save("portfolio", state.portfolio);
    save("financialProfile", state.financialProfile);
    $("#finance-backup-status").textContent = "Backup financeiro importado com lancamentos, cartoes, faturas, metas e portfolio.";
    recordAudit("importou", "backup", `${state.transactions.length} lancamento(s)`);
    render();
  }

  function syncFinanceCardToCpm() {
    const month = $("#finance-month")?.value || currentMonth();
    const cardId = selectedFinanceCardId();
    const card = state.financeCards.find((item) => item.id === cardId);
    const spend = cardSpendForMonth(month, cardId);
    if (!card) {
      $("#finance-status").textContent = "Cadastre ou selecione um cartao antes de enviar a fatura ao CPM.";
      return;
    }
    if (spend <= 0) {
      $("#finance-status").textContent = `Nenhuma fatura com valor para ${card.name} em ${month}.`;
      return;
    }
    if (window.MilhaCertaApplyFinanceCardSpend) {
      window.MilhaCertaApplyFinanceCardSpend({ card, month, spend });
    }
  }

  function activateFinancePanel(panelName) {
    all("[data-finance-view]").forEach((item) => item.classList.toggle("active", item.dataset.financeView === panelName));
    all("[data-finance-panel]").forEach((panel) => panel.classList.toggle("active", panel.dataset.financePanel === panelName));
  }

  function quickCardExpense() {
    activateFinancePanel("cards");
    $("#finance-card-expense-form input[name='description']")?.focus();
  }

  function quickInvoices() {
    activateFinancePanel("invoices");
    renderInvoices();
  }

  function publishFinanceCardData() {
    const month = $("#finance-month")?.value || currentMonth();
    window.MilhaCertaFinanceCards = {
      month,
      cards: state.financeCards.map((card) => ({ ...card, monthlySpend: cardSpendForMonth(month, card.id) })),
      totalSpend: cardSpendForMonth(month),
    };
    window.dispatchEvent(new CustomEvent("milhacerta:finance-cards-updated", { detail: window.MilhaCertaFinanceCards }));
  }

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
  }

  function bind() {
    all("[data-finance-view]").forEach((button) => button.addEventListener("click", () => {
      all("[data-finance-view]").forEach((item) => item.classList.toggle("active", item === button));
      all("[data-finance-panel]").forEach((panel) => panel.classList.toggle("active", panel.dataset.financePanel === button.dataset.financeView));
    }));
    $("#finance-transaction-form")?.addEventListener("submit", handleTransaction);
    $("#finance-delete-transaction")?.addEventListener("click", deleteTransaction);
    $("#finance-clear-transaction")?.addEventListener("click", clearTransactionForm);
    $("#finance-card-form")?.addEventListener("submit", handleFinanceCard);
    $("#finance-card-expense-form")?.addEventListener("submit", handleFinanceCardExpense);
    $("#finance-base-card-select")?.addEventListener("change", applyBaseCardToFinanceForm);
    $("#finance-delete-card")?.addEventListener("click", deleteFinanceCard);
    $("#finance-sync-card-cpm")?.addEventListener("click", syncFinanceCardToCpm);
    $("#finance-quick-card-expense")?.addEventListener("click", quickCardExpense);
    $("#finance-quick-cpm")?.addEventListener("click", syncFinanceCardToCpm);
    $("#finance-top-card-expense")?.addEventListener("click", quickCardExpense);
    $("#finance-top-invoices")?.addEventListener("click", quickInvoices);
    $("#finance-top-cpm")?.addEventListener("click", syncFinanceCardToCpm);
    $("#finance-card-select")?.addEventListener("change", renderFinanceCards);
    $("#finance-refresh")?.addEventListener("click", render);
    $("#finance-search")?.addEventListener("input", renderTransactions);
    $("#finance-month")?.addEventListener("change", render);
    $("#finance-type-filter")?.addEventListener("change", renderTransactions);
    $("#finance-export-csv")?.addEventListener("click", exportCsv);
    $("#finance-export-json")?.addEventListener("click", exportJson);
    $("#finance-export-report")?.addEventListener("click", exportReport);
    $("#finance-import-json")?.addEventListener("click", () => $("#finance-import-file")?.click());
    $("#finance-import-file")?.addEventListener("change", importJsonFile);
    $("#finance-budget-form")?.addEventListener("submit", (event) => {
      event.preventDefault();
      const form = event.currentTarget;
      state.budgets[form.elements.category.value.trim()] = parseMoney(form.elements.limit.value);
      save("budgets", state.budgets);
      recordAudit("salvou", "orcamento", form.elements.category.value.trim());
      form.reset();
      render();
    });
    $("#finance-goal-form")?.addEventListener("submit", (event) => {
      event.preventDefault();
      const form = event.currentTarget;
      state.goals.push({ id: uuid(), name: form.elements.name.value.trim(), target: parseMoney(form.elements.target.value), current: parseMoney(form.elements.current.value) });
      save("goals", state.goals);
      recordAudit("criou", "meta", form.elements.name.value.trim());
      form.reset();
      render();
    });
    $("#finance-recurring-form")?.addEventListener("submit", (event) => {
      event.preventDefault();
      const form = event.currentTarget;
      state.recurring.push({ id: uuid(), description: form.elements.description.value.trim(), amount: parseMoney(form.elements.amount.value), category: form.elements.category.value.trim() || "Outros" });
      save("recurring", state.recurring);
      recordAudit("criou", "recorrencia", form.elements.description.value.trim());
      form.reset();
      render();
    });
    $("#finance-profile-form")?.addEventListener("submit", (event) => {
      event.preventDefault();
      const form = event.currentTarget;
      state.financialProfile = {
        investorHorizon: form.elements.investorHorizon.value,
        investorRisk: form.elements.investorRisk.value,
        emergencyReserve: parseMoney(form.elements.emergencyReserve.value),
        monthlyInvestment: parseMoney(form.elements.monthlyInvestment.value),
        investmentGoal: form.elements.investmentGoal.value,
      };
      save("financialProfile", state.financialProfile);
      recordAudit("atualizou", "perfil_financeiro", state.financialProfile.investmentGoal);
      render();
    });
    $("#finance-portfolio-form")?.addEventListener("submit", (event) => {
      event.preventDefault();
      const form = event.currentTarget;
      state.portfolio.push({
        id: uuid(),
        name: form.elements.name.value.trim(),
        type: form.elements.type.value,
        quantity: parseMoney(form.elements.quantity.value),
        avgPrice: parseMoney(form.elements.avgPrice.value),
        currentPrice: parseMoney(form.elements.currentPrice.value) || parseMoney(form.elements.avgPrice.value),
      });
      save("portfolio", state.portfolio);
      recordAudit("criou", "ativo", form.elements.name.value.trim());
      form.reset();
      render();
    });
  }

  if ($("#financas")) {
    window.MilhaFinanceRefresh = render;
    bind();
    clearTransactionForm();
    clearFinanceCardForm();
    if ($("#finance-month") && !$("#finance-month").value) $("#finance-month").value = currentMonth();
    const cardExpenseForm = $("#finance-card-expense-form");
    if (cardExpenseForm?.elements.tx_date) cardExpenseForm.elements.tx_date.value = todayISO();
    if (cardExpenseForm?.elements.billMonth) cardExpenseForm.elements.billMonth.value = currentMonth();
    if (cardExpenseForm?.elements.status) cardExpenseForm.elements.status.value = "confirmada";
    render();
    loadBaseCardCatalog();
  }
})();
