/* Quedadas — JS vanilla, sin build step. */

(function () {
  "use strict";

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.from((root || document).querySelectorAll(sel)); }

  function show(el, visible) {
    if (!el) return;
    el.classList.toggle("hidden", !visible);
  }

  async function api(url, options) {
    const res = await fetch(url, options);
    let data = null;
    try { data = await res.json(); } catch (e) { data = null; }
    if (!res.ok) {
      const msg = (data && (data.detail || data.message)) || ("Error " + res.status);
      throw new Error(typeof msg === "string" ? msg : JSON.stringify(msg));
    }
    return data;
  }

  /* ---------------- Página de creación ---------------- */

  function initCreatePage() {
    const form = $("#create-form");
    if (!form) return;

    $$(".presets .btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const months = parseInt(btn.dataset.months, 10);
        const d = new Date();
        d.setMonth(d.getMonth() + months);
        const max = $("#max_date");
        if (max) max.value = d.toISOString().slice(0, 10);
      });
    });

    form.addEventListener("submit", async function (ev) {
      ev.preventDefault();
      const errorEl = $("#create-error");
      show(errorEl, false);
      const weekdays = $$("input[name=weekdays]:checked").map(function (i) { return parseInt(i.value, 10); });
      const body = {
        title: $("#title").value.trim(),
        weekdays: weekdays,
        max_date: $("#max_date").value
      };
      try {
        const data = await api("/api/polls", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body)
        });
        const link = window.location.origin + data.url;
        const linkInput = $("#share-link");
        if (linkInput) linkInput.value = link;
        const meta = $("#create-meta");
        if (meta) meta.textContent = data.option_count + " opciones generadas. ID: " + data.id;
        show($("#create-result"), true);
        form.classList.add("hidden");
      } catch (err) {
        errorEl.textContent = err.message;
        show(errorEl, true);
      }
    });

    const copy = $("#copy-link");
    if (copy) {
      copy.addEventListener("click", async function () {
        const input = $("#share-link");
        if (!input) return;
        try {
          await navigator.clipboard.writeText(input.value);
        } catch (e) {
          input.select();
          document.execCommand("copy");
        }
        copy.textContent = "Copiado";
        setTimeout(function () { copy.textContent = "Copiar link"; }, 1500);
      });
    }
  }

  /* ---------------- Página de la encuesta ---------------- */

  function initPollPage() {
    const card = $(".card[data-poll-id]");
    if (!card) return;

    const pollId = card.dataset.pollId;
    const storageKey = "quedadas_voter_" + pollId;

    const nameStep = $("#name-step");
    const votingStep = $("#voting-step");
    const resultsSection = $("#results-section");
    const optionsList = $("#options-list");
    const statusEl = $("#vote-status");
    const nameError = $("#name-error");

    let voter = "";
    let myOptionIds = new Set();

    function currentVoter() {
      try { return (localStorage.getItem(storageKey) || "").trim(); }
      catch (e) { return ""; }
    }

    function setVoter(name) {
      voter = name.trim();
      try { localStorage.setItem(storageKey, voter); } catch (e) { /* ignore */ }
    }

    function clearVoter() {
      try { localStorage.removeItem(storageKey); } catch (e) { /* ignore */ }
      voter = "";
    }

    function renderOptions(options) {
      optionsList.innerHTML = "";
      options.forEach(function (o) {
        const label = document.createElement("label");
        label.className = "option";
        label.dataset.optionId = o.id;

        const cb = document.createElement("input");
        cb.type = "checkbox";
        cb.name = "option";
        cb.value = String(o.id);
        cb.checked = myOptionIds.has(o.id);

        const text = document.createElement("span");
        text.className = "option-label";
        text.textContent = o.label;

        const badge = document.createElement("span");
        badge.className = "badge";
        badge.dataset.votesFor = o.id;
        badge.textContent = o.votes;

        label.appendChild(cb);
        label.appendChild(text);
        label.appendChild(badge);
        optionsList.appendChild(label);
      });
    }

    function renderResults(data) {
      const list = $("#results-list");
      const total = $("#total-voters");
      if (total) total.textContent = data.total_voters;
      list.innerHTML = "";
      const maxVotes = data.options.reduce(function (m, o) { return Math.max(m, o.votes); }, 0);
      data.options.forEach(function (o) {
        const row = document.createElement("div");
        row.className = "result-row";

        const head = document.createElement("div");
        head.className = "result-head";
        const left = document.createElement("span");
        left.textContent = o.label;
        const right = document.createElement("span");
        right.textContent = o.votes + (o.votes === 1 ? " voto" : " votos");
        head.appendChild(left);
        head.appendChild(right);

        const bar = document.createElement("div");
        bar.className = "bar";
        const fill = document.createElement("span");
        const pct = maxVotes > 0 ? Math.round((o.votes / maxVotes) * 100) : 0;
        fill.style.width = pct + "%";
        bar.appendChild(fill);

        row.appendChild(head);
        row.appendChild(bar);

        if (o.names.length) {
          const names = document.createElement("div");
          names.className = "names";
          names.textContent = o.names.join(", ");
          row.appendChild(names);
        }
        list.appendChild(row);
      });
    }

    async function refreshResults() {
      const data = await api("/api/polls/" + pollId + "/results");
      // Los votos del votante actual (por nombre, case-insensitive).
      const mine = new Set();
      const me = voter.toLowerCase();
      data.options.forEach(function (o) {
        if ((o.names || []).some(function (n) { return n.toLowerCase() === me; })) {
          mine.add(o.id);
        }
      });
      if (myOptionIds.size === 0) {
        myOptionIds = mine;
      }
      renderOptions(data.options);
      renderResults(data);
      return data;
    }

    function setStatus(msg) {
      if (statusEl) statusEl.textContent = msg || "";
    }

    function markMine() {
      $$("#options-list input[type=checkbox]").forEach(function (cb) {
        cb.checked = myOptionIds.has(parseInt(cb.value, 10));
      });
    }

    function enterVoting(name) {
      setVoter(name);
      const label = $("#current-voter");
      if (label) label.textContent = voter;
      show(nameStep, false);
      show(votingStep, true);
      show(resultsSection, true);
      refreshResults().then(function () { markMine(); }).catch(function () {});
    }

    function leaveVoting() {
      clearVoter();
      myOptionIds = new Set();
      show(nameStep, true);
      show(votingStep, false);
      show(resultsSection, false);
      setStatus("");
    }

    // Nombre guardado -> entrar directamente a votar.
    const saved = currentVoter();
    if (saved) {
      enterVoting(saved);
    } else {
      show(nameStep, true);
    }

    $("#name-continue").addEventListener("click", function () {
      const input = $("#voter-name");
      const name = (input.value || "").trim();
      if (!name) {
        nameError.textContent = "Escribe tu nombre para continuar";
        show(nameError, true);
        return;
      }
      show(nameError, false);
      enterVoting(name);
    });

    $("#change-name").addEventListener("click", function () {
      leaveVoting();
      $("#voter-name").focus();
    });

    $("#submit-vote").addEventListener("click", async function () {
      const ids = $$("#options-list input[type=checkbox]:checked")
        .map(function (cb) { return parseInt(cb.value, 10); });
      try {
        await api("/api/polls/" + pollId + "/vote", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ voter: voter, option_ids: ids })
        });
        myOptionIds = new Set(ids);
        setStatus("Voto guardado. ¡Gracias!");
        await refreshResults();
        markMine();
      } catch (err) {
        setStatus("No se pudo guardar el voto: " + err.message);
      }
    });

    $("#edit-vote").addEventListener("click", function () {
      myOptionIds = new Set();
      markMine();
      setStatus("Elige de nuevo tus opciones y pulsa «Enviar mi voto».");
    });

    $("#delete-vote").addEventListener("click", async function () {
      try {
        await api("/api/polls/" + pollId + "/delete-vote", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ voter: voter })
        });
        myOptionIds = new Set();
        markMine();
        setStatus("Voto eliminado.");
        await refreshResults();
      } catch (err) {
        setStatus("No se pudo eliminar el voto: " + err.message);
      }
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initCreatePage();
    initPollPage();
  });
})();
