(function () {
  "use strict";

  const state = {
    view: "hero", // "hero" | "quiz" | "result"
    stepIndex: 0, // 0 = seleção de perfil, 1..N = perguntas do perfil
    perfil: null,
    respostas: {},
  };

  const ICONS = {
    home: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path><polyline points="9 22 9 12 15 12 15 22"></polyline></svg>',
    briefcase: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="7" width="20" height="14" rx="2" ry="2"></rect><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"></path></svg>',
    building: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2" width="16" height="20" rx="2" ry="2"></rect><path d="M9 22v-4h6v4"></path><path d="M8 6h.01"></path><path d="M16 6h.01"></path><path d="M12 6h.01"></path><path d="M12 10h.01"></path><path d="M12 14h.01"></path><path d="M16 10h.01"></path><path d="M16 14h.01"></path><path d="M8 10h.01"></path><path d="M8 14h.01"></path></svg>',
    chevron: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"></polyline></svg>',
    check: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>',
    alert: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>',
    calendar: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line></svg>',
  };

  const DATA_OFICIAL_EXIBICAO = "23/12/2026";
  const AVISO_DATA_OFICIAL =
    "CBS, IBS, IS e NFS-e de aluguel — Ato Conjunto RFB/CGIBS nº 27, DOU 23/12/2026.";

  const PERFIL_ORIGEM = {
    aluguel: "aluguel",
    autonomo_mei: "mei",
    simples: "simples",
  };

  const OFERTA_TITULO_POR_PERFIL = {
    aluguel: "Plano Completo 2027 para Aluguel PF: o que preparar antes de 1º de março",
    autonomo_mei: "Plano Completo 2027 para MEI e Autônomo: limites e clientes PJ sem erro",
    simples: "Plano Completo 2027 para Simples Nacional: unificado vs. regime regular",
  };

  // DOM References
  const el = {
    headerDateBadge: document.getElementById("headerDateBadge"),
    headerOfferLink: document.getElementById("headerOfferLink"),
    heroSubtitle: document.getElementById("heroSubtitle"),
    heroDirectOfferLink: document.getElementById("heroDirectOfferLink"),
    footerNotice: document.getElementById("footerNotice"),
    offerSection: document.getElementById("oferta"),
    offerHeading: document.getElementById("offerHeading"),
    offerNoActionNote: document.getElementById("offerNoActionNote"),
    checkoutCtaLink: document.getElementById("checkoutCtaLink"),
    brevoCard: document.getElementById("brevoCard"),
    brevoProvisionalForm: document.getElementById("brevoProvisionalForm"),
    leadName: document.getElementById("leadName"),
    leadEmail: document.getElementById("leadEmail"),
    leadFeedback: document.getElementById("leadFeedback"),
    mobileStickyBar: document.getElementById("mobileStickyBar"),
    mobileStickyBtn: document.getElementById("mobileStickyBtn"),

    progressBar: document.getElementById("quizProgressBar"),
    progressFill: document.getElementById("quizProgressFill"),

    viewHero: document.getElementById("viewHero"),
    viewQuiz: document.getElementById("viewQuiz"),
    viewResult: document.getElementById("viewResult"),

    btnStartQuiz: document.getElementById("btnStartQuiz"),
    btnQuizBack: document.getElementById("btnQuizBack"),
    btnRestartQuiz: document.getElementById("btnRestartQuiz"),
    brandHomeLink: document.getElementById("brandHomeLink"),

    quizStepLabel: document.getElementById("quizStepLabel"),
    quizQuestion: document.getElementById("quizQuestion"),
    quizHelp: document.getElementById("quizHelp"),
    quizOptions: document.getElementById("quizOptions"),

    datesBanner: document.getElementById("datesBanner"),
    resultCard: document.getElementById("resultCard"),
    resultProfileTag: document.getElementById("resultProfileTag"),
    resultRiskBadge: document.getElementById("resultRiskBadge"),
    resultTitle: document.getElementById("resultTitle"),
    resultSummary: document.getElementById("resultSummary"),
    resultRuleText: document.getElementById("resultRuleText"),
    resultPointsList: document.getElementById("resultPointsList"),
  };

  function getOrigemAtual() {
    return PERFIL_ORIGEM[state.perfil] || "direto";
  }

  function trackEvent(nome, payload) {
    const detail = Object.assign(
      {
        evento: nome,
        origem: getOrigemAtual(),
        perfil: state.perfil || "direto",
        ts: new Date().toISOString(),
      },
      payload || {}
    );
    window.__reformaEvents = window.__reformaEvents || [];
    window.__reformaEvents.push(detail);
    if (Array.isArray(window.dataLayer)) {
      window.dataLayer.push(Object.assign({ event: nome }, detail));
    }
    try {
      sessionStorage.setItem("reforma_eventos", JSON.stringify(window.__reformaEvents));
    } catch (_) {}
    document.dispatchEvent(new CustomEvent("reforma:evento", { detail: detail }));
    console.info("[GuiaReforma2027]", nome, detail);
  }

  function normalizarTextoOficial(texto) {
    if (!texto) return "";
    return String(texto)
      .replace(/1º\s+de\s+janeiro\s+de\s+2027/gi, "1º de março de 2027")
      .replace(/1º\/jan\b/gi, "1º/mar")
      .replace(/antes\s+de\s+janeiro/gi, "antes de 1º de março de 2027")
      .replace(/o\s+1º\/jan/gi, "1º/mar")
      .replace(/\(?(?:ainda\s+)?pendente\s+de\s+referendo(?:\s+no\s+STF)?\)?/gi, "(Ato Conjunto RFB/CGIBS nº 27, DOU 23/12/2026)")
      .replace(/após\s+o\s+referendo\s+do\s+STF/gi, "conforme o Ato Conjunto RFB/CGIBS nº 27, DOU 23/12/2026")
      .replace(/adiad[ao]\s+pelo\s+STF/gi, "definida pelo Ato Conjunto RFB/CGIBS nº 27 (DOU 23/12/2026)")
      .replace(/por\s+decisão\s+do\s+STF,?\s*/gi, "pelo Ato Conjunto RFB/CGIBS nº 27 (DOU 23/12/2026) ")
      .replace(/\s{2,}/g, " ")
      .trim();
  }

  function updateCheckoutLink() {
    if (!el.checkoutCtaLink) return;
    const origem = getOrigemAtual();
    el.checkoutCtaLink.dataset.origem = origem;
    const rawUrl = typeof CHECKOUT_URL === "string" && CHECKOUT_URL.trim() ? CHECKOUT_URL.trim() : "#oferta";
    if (
      rawUrl.indexOf("SEU_CHECKOUT_AQUI") !== -1 ||
      rawUrl.indexOf("COLE_AQUI") !== -1 ||
      rawUrl === "#oferta"
    ) {
      el.checkoutCtaLink.href = "#oferta";
      el.checkoutCtaLink.removeAttribute("target");
      el.checkoutCtaLink.removeAttribute("rel");
      return;
    }
    const sep = rawUrl.indexOf("?") === -1 ? "?" : "&";
    el.checkoutCtaLink.href = rawUrl + sep + "origem=" + encodeURIComponent(origem);
    el.checkoutCtaLink.target = "_blank";
    el.checkoutCtaLink.rel = "noopener noreferrer";
  }

  function hydrateConfig() {
    if (el.headerDateBadge) {
      el.headerDateBadge.textContent = "Verificado em " + DATA_OFICIAL_EXIBICAO;
    }
    if (el.heroSubtitle) {
      el.heroSubtitle.textContent =
        "Sem boatos e sem economês. Diagnóstico gratuito atualizado em " + DATA_OFICIAL_EXIBICAO + ".";
    }
    if (el.footerNotice) {
      el.footerNotice.textContent =
        "Conteúdo educativo verificado em " +
        DATA_OFICIAL_EXIBICAO +
        ". Não substitui orientação contábil individual.";
    }
    updateCheckoutLink();
    if (el.brevoCard && !BREVO_ENABLED) {
      el.brevoCard.classList.add("hidden");
    }
  }

  function updateStickyBarVisibility() {
    if (!el.mobileStickyBar) return;
    let show = false;
    if (state.view === "hero") {
      const heroRect = el.viewHero ? el.viewHero.getBoundingClientRect() : null;
      show = heroRect ? heroRect.bottom < 80 : window.scrollY > 420;
    } else {
      show = window.scrollY > 120 || state.view === "result";
    }
    el.mobileStickyBar.classList.toggle("is-visible", show);
    document.body.classList.toggle("has-sticky-bar", show);
  }

  function snapshotState() {
    return {
      view: state.view,
      stepIndex: state.stepIndex,
      perfil: state.perfil,
      respostas: Object.assign({}, state.respostas),
    };
  }

  function pushNavState(replace) {
    if (!window.history || typeof window.history.pushState !== "function") return;
    const snap = snapshotState();
    const hash =
      snap.view === "hero"
        ? ""
        : snap.view === "result"
        ? "#oferta"
        : "#passo-" + (snap.stepIndex + 1);
    const targetUrl = window.location.pathname + window.location.search + hash;
    if (replace) {
      window.history.replaceState(snap, "", targetUrl);
    } else {
      window.history.pushState(snap, "", targetUrl);
    }
  }

  function showView(viewName, options) {
    const opts = options || {};
    state.view = viewName;
    el.viewHero.classList.toggle("is-active", viewName === "hero");
    el.viewQuiz.classList.toggle("is-active", viewName === "quiz");
    el.viewResult.classList.toggle("is-active", viewName === "result");

    el.progressBar.classList.toggle("is-visible", viewName === "quiz");
    if (viewName !== "quiz") {
      el.progressFill.style.width = viewName === "result" ? "100%" : "0%";
    }

    if (!opts.skipScroll) {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
    updateStickyBarVisibility();
  }

  function scrollToOffer(origemEvento) {
    trackEvent("oferta_clique", { local: origemEvento || "atalho" });
    if (state.view !== "result") {
      renderDirectOfferView();
    }
    window.requestAnimationFrame(function () {
      if (el.offerSection) {
        el.offerSection.scrollIntoView({ behavior: "smooth", block: "start" });
      }
      updateStickyBarVisibility();
    });
  }

  function getTotalSteps() {
    if (!state.perfil) {
      return 3;
    }
    return 1 + QUIZ_CONFIG.etapas[state.perfil].length;
  }

  function updateProgressBar() {
    const total = getTotalSteps();
    const current = state.stepIndex + 1;
    const percent = Math.round((current / total) * 100);
    el.progressFill.style.width = percent + "%";
    el.quizStepLabel.textContent = state.perfil
      ? "Passo " + current + " de " + total
      : "Passo 1 • Seu perfil";
  }

  function renderQuizStep() {
    updateProgressBar();
    el.quizOptions.innerHTML = "";

    // Passo 1: Escolha do perfil
    if (state.stepIndex === 0) {
      el.quizQuestion.textContent = "Qual opção melhor descreve o seu caso hoje?";
      el.quizHelp.textContent = "Escolha a fonte de renda principal que você quer verificar para 2027.";

      QUIZ_CONFIG.perfis.forEach(function (perfil) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "option-btn";
        btn.dataset.perfil = perfil.id;
        btn.innerHTML =
          '<span class="option-icon" aria-hidden="true">' +
          (ICONS[perfil.icone] || ICONS.briefcase) +
          "</span>" +
          '<span class="option-content">' +
          '<span class="option-title">' +
          escapeHtml(perfil.titulo) +
          "</span>" +
          '<span class="option-subtitle">' +
          escapeHtml(perfil.subtitulo) +
          "</span>" +
          "</span>" +
          '<span class="option-chevron" aria-hidden="true">' +
          ICONS.chevron +
          "</span>";

        btn.addEventListener("click", function () {
          state.perfil = perfil.id;
          state.respostas = {};
          state.stepIndex = 1;
          renderQuizStep();
          pushNavState(false);
          window.scrollTo({ top: 0, behavior: "smooth" });
        });

        el.quizOptions.appendChild(btn);
      });
      return;
    }

    // Passos específicos do perfil
    const etapas = QUIZ_CONFIG.etapas[state.perfil];
    const etapaAtual = etapas[state.stepIndex - 1];
    if (!etapaAtual) {
      renderResult();
      return;
    }

    const perguntaTexto =
      typeof etapaAtual.pergunta === "function"
        ? etapaAtual.pergunta(state.respostas)
        : etapaAtual.pergunta;
    const ajudaTexto =
      typeof etapaAtual.ajuda === "function"
        ? etapaAtual.ajuda(state.respostas)
        : etapaAtual.ajuda;
    const opcoes =
      typeof etapaAtual.opcoes === "function"
        ? etapaAtual.opcoes(state.respostas)
        : etapaAtual.opcoes;

    el.quizQuestion.textContent = perguntaTexto;
    el.quizHelp.textContent = ajudaTexto || "";

    opcoes.forEach(function (opcao) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "option-btn";
      btn.dataset.valor = opcao.valor;
      btn.innerHTML =
        '<span class="option-content">' +
        '<span class="option-title">' +
        escapeHtml(opcao.label) +
        "</span>" +
        (opcao.detalhe
          ? '<span class="option-subtitle">' + escapeHtml(opcao.detalhe) + "</span>"
          : "") +
        "</span>" +
        '<span class="option-chevron" aria-hidden="true">' +
        ICONS.chevron +
        "</span>";

      btn.addEventListener("click", function () {
        state.respostas[etapaAtual.id] = opcao.valor;
        if (state.stepIndex < etapas.length) {
          state.stepIndex += 1;
          renderQuizStep();
          pushNavState(false);
          window.scrollTo({ top: 0, behavior: "smooth" });
        } else {
          renderResult();
        }
      });

      el.quizOptions.appendChild(btn);
    });
  }

  function renderDatesBanner() {
    el.datesBanner.innerHTML =
      '<h2 class="dates-banner-title">Data oficial em vigor</h2>' +
      '<div class="dates-grid">' +
      '<div class="date-item date-item--oficial">' +
      '<div class="date-item-head">' +
      ICONS.calendar +
      "<span>Início unificado • 1º de março de 2027</span></div>" +
      '<p class="date-item-text">' +
      escapeHtml(AVISO_DATA_OFICIAL) +
      "</p>" +
      "</div>" +
      '<div class="date-item date-item--oficial">' +
      '<div class="date-item-head">' +
      ICONS.check +
      "<span>Verificação editorial • " +
      escapeHtml(DATA_OFICIAL_EXIBICAO) +
      "</span></div>" +
      '<p class="date-item-text">Prazo único para CBS, IBS, IS e NFS-e de aluguel conforme publicação no DOU.</p>' +
      "</div>" +
      "</div>";
  }

  function renderOfferCopy(risco) {
    if (el.offerHeading) {
      el.offerHeading.textContent =
        OFERTA_TITULO_POR_PERFIL[state.perfil] ||
        "Plano Completo 2027: passo a passo para o seu caso";
    }
    if (el.offerNoActionNote) {
      if (risco === "baixo") {
        el.offerNoActionNote.textContent =
          "No seu caso, você não precisa agir agora. Este plano é opcional e serve apenas se quiser acompanhar o guia de referência caso sua renda ou carteira mude.";
        el.offerNoActionNote.classList.remove("hidden");
      } else {
        el.offerNoActionNote.textContent = "";
        el.offerNoActionNote.classList.add("hidden");
      }
    }
    updateCheckoutLink();
  }

  function renderDirectOfferView(fromHistory) {
    renderDatesBanner();
    if (el.resultCard) el.resultCard.classList.add("hidden");
    renderOfferCopy(null);
    clearLeadFeedback();
    showView("result", { skipScroll: true });
    if (!fromHistory) {
      pushNavState(false);
    }
  }

  function renderResult(fromHistory) {
    if (!state.perfil) {
      renderDirectOfferView(fromHistory);
      return;
    }

    const diag = calcularDiagnostico(state.perfil, state.respostas);

    renderDatesBanner();
    if (el.resultCard) el.resultCard.classList.remove("hidden");

    el.resultProfileTag.textContent = normalizarTextoOficial(diag.perfilLabel);
    el.resultRiskBadge.textContent = normalizarTextoOficial(diag.riscoLabel);
    el.resultRiskBadge.className = "risk-badge risk-badge--" + diag.risco;

    el.resultTitle.textContent = normalizarTextoOficial(diag.titulo);
    el.resultSummary.textContent = normalizarTextoOficial(diag.resumo);
    el.resultRuleText.textContent = normalizarTextoOficial(diag.enquadramento);

    el.resultPointsList.innerHTML = "";
    diag.pontosChave.forEach(function (ponto) {
      const li = document.createElement("li");
      li.className = "point-item";
      const isPositive = ponto.tipo === "oficial";
      li.innerHTML =
        '<span class="point-dot point-dot--' +
        escapeHtml(ponto.tipo) +
        '" aria-hidden="true">' +
        (isPositive ? ICONS.check : ICONS.alert) +
        "</span>" +
        '<div class="point-body">' +
        '<strong class="point-title">' +
        escapeHtml(normalizarTextoOficial(ponto.titulo)) +
        "</strong>" +
        '<p class="point-text">' +
        escapeHtml(normalizarTextoOficial(ponto.texto)) +
        "</p>" +
        "</div>";
      el.resultPointsList.appendChild(li);
    });

    renderOfferCopy(diag.risco);
    clearLeadFeedback();
    showView("result");

    if (!fromHistory) {
      pushNavState(false);
      trackEvent("quiz_conclusao", { risco: diag.risco });
    }
  }

  function handleBack() {
    if (window.history && window.history.state && window.history.state.view !== undefined) {
      window.history.back();
      return;
    }

    if (state.stepIndex === 0) {
      showView("hero");
      return;
    }

    state.stepIndex -= 1;
    if (state.stepIndex === 0) {
      state.perfil = null;
      state.respostas = {};
    }
    renderQuizStep();
  }

  function restartQuiz() {
    state.perfil = null;
    state.respostas = {};
    state.stepIndex = 0;
    renderQuizStep();
    showView("quiz");
    pushNavState(false);
    trackEvent("quiz_inicio", { origem_acao: "refazer" });
  }

  function clearLeadFeedback() {
    if (!el.leadFeedback) return;
    el.leadFeedback.textContent = "";
    el.leadFeedback.className = "lead-feedback";
  }

  function showLeadFeedback(message, type) {
    if (!el.leadFeedback) return;
    el.leadFeedback.textContent = message;
    el.leadFeedback.className = "lead-feedback is-visible lead-feedback--" + type;
  }

  function handlePopState(event) {
    const saved = event.state;
    if (!saved || !saved.view || saved.view === "hero") {
      state.perfil = null;
      state.respostas = {};
      state.stepIndex = 0;
      showView("hero");
      return;
    }

    state.perfil = saved.perfil || null;
    state.respostas = saved.respostas ? Object.assign({}, saved.respostas) : {};
    state.stepIndex = typeof saved.stepIndex === "number" ? saved.stepIndex : 0;

    if (saved.view === "quiz") {
      renderQuizStep();
      showView("quiz");
    } else if (saved.view === "result") {
      renderResult(true);
    }
  }

  function bindEvents() {
    el.btnStartQuiz.addEventListener("click", function () {
      state.perfil = null;
      state.respostas = {};
      state.stepIndex = 0;
      renderQuizStep();
      showView("quiz");
      pushNavState(false);
      trackEvent("quiz_inicio", { origem_acao: "hero" });
    });

    el.btnQuizBack.addEventListener("click", handleBack);
    el.btnRestartQuiz.addEventListener("click", restartQuiz);

    el.brandHomeLink.addEventListener("click", function (event) {
      if (state.view !== "hero") {
        event.preventDefault();
        state.perfil = null;
        state.respostas = {};
        state.stepIndex = 0;
        showView("hero");
        pushNavState(false);
      }
    });

    if (el.headerOfferLink) {
      el.headerOfferLink.addEventListener("click", function (event) {
        event.preventDefault();
        scrollToOffer("header");
      });
    }

    if (el.heroDirectOfferLink) {
      el.heroDirectOfferLink.addEventListener("click", function (event) {
        event.preventDefault();
        scrollToOffer("hero");
      });
    }

    if (el.mobileStickyBtn) {
      el.mobileStickyBtn.addEventListener("click", function (event) {
        event.preventDefault();
        scrollToOffer("sticky_mobile");
      });
    }

    if (el.checkoutCtaLink) {
      el.checkoutCtaLink.addEventListener("click", function () {
        trackEvent("oferta_clique", { local: "card_oferta", href: el.checkoutCtaLink.href });
      });
    }

    if (el.brevoProvisionalForm) {
      el.brevoProvisionalForm.addEventListener("submit", function (event) {
        event.preventDefault();
        const nome = el.leadName.value.trim();
        const email = el.leadEmail.value.trim();

        if (!nome) {
          showLeadFeedback("Informe seu nome para continuar.", "error");
          el.leadName.focus();
          return;
        }

        if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
          showLeadFeedback("Informe um endereço de e-mail válido.", "error");
          el.leadEmail.focus();
          return;
        }

        trackEvent("lead_captura", { tipo: "checklist_downsell" });
        showLeadFeedback(
          "Tudo certo, " +
            nome +
            "! Este é o formulário visual provisório. Para ativar o envio automático, cole o código do <form> da Brevo no local indicado em index.html.",
          "success"
        );
        el.brevoProvisionalForm.reset();
      });
    }

    window.addEventListener("popstate", handlePopState);
    window.addEventListener("scroll", updateStickyBarVisibility, { passive: true });
  }

  function escapeHtml(text) {
    return String(text)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  hydrateConfig();
  pushNavState(true);
  bindEvents();
  updateStickyBarVisibility();
})();
