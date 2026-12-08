/* VoteWhen — vanilla JS, no build step. */

(function () {
  "use strict";

  var FALLBACK_EMOJIS = [
    "🦊", "🐼", "🐨", "🐯", "🦁", "🐸", "🐙", "🦄", "🐧", "🐢",
    "🦋", "🐝", "🐳", "🦉", "🐺", "🦝", "🐹", "🐰", "🐻", "🐮",
    "🐷", "🐔", "🦆", "🦅", "🦜", "🐬", "🦭", "🦔", "🦦", "🐿️",
    "🦌", "🐫", "🦒", "🦓", "🐘", "🦏", "🦍", "🐕", "🐈", "🦩"
  ];

  var EMOJIS = (window.VOTEWHEN_EMOJIS && window.VOTEWHEN_EMOJIS.length)
    ? window.VOTEWHEN_EMOJIS
    : FALLBACK_EMOJIS;

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.from((root || document).querySelectorAll(sel)); }

  function show(el, visible) {
    if (!el) return;
    el.classList.toggle("hidden", !visible);
  }

  function toISODate(d) {
    var year = d.getFullYear();
    var month = String(d.getMonth() + 1).padStart(2, "0");
    var day = String(d.getDate()).padStart(2, "0");
    return year + "-" + month + "-" + day;
  }

  function hashName(name) {
    var h = 2166136261;
    for (var i = 0; i < name.length; i += 1) {
      h ^= name.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return h >>> 0;
  }

  function badgeFor(name) {
    var h = hashName(name.toLowerCase());
    return { emoji: EMOJIS[h % EMOJIS.length], hue: h % 360 };
  }

  function randomIndex(length) {
    if (window.crypto && window.crypto.getRandomValues) {
      var buffer = new Uint32Array(1);
      window.crypto.getRandomValues(buffer);
      return buffer[0] % length;
    }
    return Math.floor(Math.random() * length);
  }

  function pickRandomEmoji(exclude) {
    var pool = EMOJIS.filter(function (emoji) { return emoji !== exclude; });
    var list = pool.length ? pool : EMOJIS;
    return list[randomIndex(list.length)];
  }

  function errorMessage(data, status) {
    if (!data) return "Error " + status;
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail) && data.detail.length) {
      var first = data.detail[0];
      var field = Array.isArray(first.loc) ? String(first.loc[first.loc.length - 1] || "") : "";
      var msg = String(first.msg || "Invalid value").replace(/^Value error,\s*/i, "");
      if (field && msg.toLowerCase().indexOf(field.toLowerCase()) === -1) {
        return field + ": " + msg;
      }
      return msg;
    }
    if (typeof data.message === "string") return data.message;
    return "Error " + status;
  }

  async function api(url, options) {
    var res = await fetch(url, options);
    var data = null;
    try { data = await res.json(); } catch (e) { data = null; }
    if (!res.ok) throw new Error(errorMessage(data, res.status));
    return data;
  }

  async function copyText(text, button, idleLabel) {
    try {
      await navigator.clipboard.writeText(text);
    } catch (e) {
      var area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      document.execCommand("copy");
      document.body.removeChild(area);
    }
    if (button) {
      button.textContent = "Copied";
      setTimeout(function () { button.textContent = idleLabel; }, 1500);
    }
  }

  /* ---------------- Create page ---------------- */

  function initCreatePage() {
    var form = $("#create-form");
    if (!form) return;

    var startInput = $("#start_date");
    var endInput = $("#end_date");

    function syncEndMinimum() {
      if (!startInput || !endInput) return;
      if (startInput.value) {
        endInput.min = startInput.value;
        if (endInput.value && endInput.value < startInput.value) {
          endInput.value = startInput.value;
        }
      }
    }

    if (startInput && endInput) {
      startInput.addEventListener("change", syncEndMinimum);
      syncEndMinimum();
    }

    $$(".presets .btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var months = parseInt(btn.dataset.months, 10);
        var base = startInput && startInput.value
          ? new Date(startInput.value + "T00:00:00")
          : new Date();
        base.setMonth(base.getMonth() + months);
        if (endInput) {
          endInput.value = toISODate(base);
          syncEndMinimum();
        }
      });
    });

    form.addEventListener("submit", async function (ev) {
      ev.preventDefault();
      var errorEl = $("#create-error");
      show(errorEl, false);
      var weekdays = $$("input[name=weekdays]:checked").map(function (i) {
        return parseInt(i.value, 10);
      });
      var body = {
        title: $("#title").value.trim(),
        weekdays: weekdays,
        start_date: startInput ? startInput.value : "",
        end_date: endInput ? endInput.value : ""
      };
      try {
        var data = await api("/api/polls", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body)
        });
        var link = window.location.origin + data.url;
        var linkInput = $("#share-link");
        if (linkInput) linkInput.value = link;
        var meta = $("#create-meta");
        if (meta) {
          meta.textContent = data.option_count + " date options generated · ID " + data.id;
        }
        show($("#create-result"), true);
        form.classList.add("hidden");
      } catch (err) {
        errorEl.textContent = err.message;
        show(errorEl, true);
      }
    });

    var copy = $("#copy-link");
    if (copy) {
      copy.addEventListener("click", function () {
        var input = $("#share-link");
        if (input) copyText(input.value, copy, "Copy link");
      });
    }
  }

  /* ---------------- Poll page ---------------- */

  function initPollPage() {
    var card = $(".card[data-poll-id]");
    if (!card) return;

    var pollId = card.dataset.pollId;
    var storageKey = "votewhen_voter_" + pollId;
    var emojiKey = "votewhen_emoji_" + pollId;

    var nameStep = $("#name-step");
    var votingStep = $("#voting-step");
    var optionsList = $("#options-list");
    var statusEl = $("#vote-status");
    var nameError = $("#name-error");
    var noticeEl = $("#vote-notice");
    var submitBtn = $("#submit-vote");

    var voter = "";
    var hasVoted = false;
    var myOptionIds = new Set();
    var refreshTimer = null;

    function normalize(name) { return (name || "").trim().toLowerCase(); }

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

    function currentEmoji() {
      try { return (localStorage.getItem(emojiKey) || "").trim(); }
      catch (e) { return ""; }
    }

    function setEmoji(emoji) {
      var value = (emoji || "").trim();
      if (!value) return;
      try { localStorage.setItem(emojiKey, value); } catch (e) { /* ignore */ }
      var el = $("#selected-emoji");
      if (el) el.textContent = value;
    }

    function ensureEmoji() {
      var emoji = currentEmoji();
      if (!emoji) {
        emoji = pickRandomEmoji();
        setEmoji(emoji);
      } else {
        var el = $("#selected-emoji");
        if (el) el.textContent = emoji;
      }
      return emoji;
    }

    function isMine(name) {
      return normalize(name) === normalize(voter);
    }

    function detectMyVotes(data) {
      var mine = new Set();
      data.options.forEach(function (o) {
        if ((o.names || []).some(isMine)) mine.add(o.id);
      });
      return mine;
    }

    function detectMyVoteEmoji(data) {
      for (var i = 0; i < data.options.length; i += 1) {
        var voters = data.options[i].voters || [];
        for (var j = 0; j < voters.length; j += 1) {
          if (isMine(voters[j].name)) return voters[j].emoji || "";
        }
      }
      return "";
    }

    function renderOptions(options) {
      optionsList.innerHTML = "";
      if (!options.length) {
        var empty = document.createElement("p");
        empty.className = "muted";
        empty.textContent = "No dates are available for this poll.";
        optionsList.appendChild(empty);
        return;
      }

      options.forEach(function (o) {
        var row = document.createElement("div");
        row.className = "option";
        row.dataset.optionId = o.id;

        var main = document.createElement("label");
        main.className = "option__main";

        var cb = document.createElement("input");
        cb.type = "checkbox";
        cb.name = "option";
        cb.value = String(o.id);
        cb.checked = myOptionIds.has(o.id);
        cb.disabled = hasVoted;

        var label = document.createElement("span");
        label.className = "option__label";
        label.textContent = o.label;

        var count = document.createElement("span");
        count.className = "option__count";
        count.dataset.votesFor = o.id;
        count.textContent = o.votes;

        main.appendChild(cb);
        main.appendChild(label);
        main.appendChild(count);

        var bar = document.createElement("div");
        bar.className = "option__bar";
        var fill = document.createElement("span");
        fill.dataset.barFor = o.id;
        bar.appendChild(fill);

        var chips = document.createElement("div");
        chips.className = "voter-chips";
        chips.dataset.chipsFor = o.id;

        var details = document.createElement("details");
        details.className = "voter-details";
        details.dataset.detailsFor = o.id;
        var summary = document.createElement("summary");
        summary.textContent = "Who voted?";
        var names = document.createElement("ul");
        names.className = "voter-names";
        details.appendChild(summary);
        details.appendChild(names);

        row.appendChild(main);
        row.appendChild(bar);
        row.appendChild(chips);
        row.appendChild(details);
        optionsList.appendChild(row);
      });
    }

    function renderVoterChips(container, voters) {
      container.innerHTML = "";
      if (!voters.length) {
        var empty = document.createElement("span");
        empty.className = "voter-chips__empty";
        empty.textContent = "No votes yet";
        container.appendChild(empty);
        return;
      }
      voters.forEach(function (voter) {
        var badge = badgeFor(voter.name);
        var chip = document.createElement("span");
        chip.className = "voter-chip";
        chip.style.setProperty("--hue", badge.hue);
        chip.textContent = voter.emoji || badge.emoji;
        chip.title = voter.name;
        chip.setAttribute("aria-label", voter.name);
        container.appendChild(chip);
      });
    }

    function renderVoterNames(list, names) {
      list.innerHTML = "";
      if (!names.length) {
        var empty = document.createElement("li");
        empty.className = "muted";
        empty.textContent = "No votes yet";
        list.appendChild(empty);
        return;
      }
      names.forEach(function (name) {
        var li = document.createElement("li");
        li.textContent = name;
        list.appendChild(li);
      });
    }

    function applyResults(data) {
      var total = $("#total-voters");
      if (total) total.textContent = data.total_voters;

      var maxVotes = data.options.reduce(function (m, o) {
        return Math.max(m, o.votes);
      }, 0);

      data.options.forEach(function (o) {
        var count = $('[data-votes-for="' + o.id + '"]', optionsList);
        if (count) count.textContent = o.votes;

        var fill = $('[data-bar-for="' + o.id + '"]', optionsList);
        if (fill) {
          var pct = maxVotes > 0 ? Math.round((o.votes / maxVotes) * 100) : 0;
          fill.style.width = pct + "%";
        }

        var voters = o.voters || (o.names || []).map(function (name) {
          return { name: name, emoji: badgeFor(name).emoji };
        });

        var chips = $('[data-chips-for="' + o.id + '"]', optionsList);
        if (chips) renderVoterChips(chips, voters);

        var details = $('[data-details-for="' + o.id + '"]', optionsList);
        if (details) {
          var names = voters.map(function (item) { return item.name; });
          details.classList.toggle("hidden", names.length === 0);
          renderVoterNames($(".voter-names", details), names);
        }
      });
    }

    function setStatus(msg) {
      if (statusEl) statusEl.textContent = msg || "";
    }

    function setNotice(msg, type) {
      if (!noticeEl) return;
      noticeEl.className = "notice" + (type ? " notice--" + type : "");
      noticeEl.textContent = msg;
      show(noticeEl, Boolean(msg));
    }

    function markMine() {
      $$("#options-list input[type=checkbox]").forEach(function (cb) {
        cb.checked = myOptionIds.has(parseInt(cb.value, 10));
      });
    }

    function lockBallot(message, type) {
      hasVoted = true;
      $$("#options-list input[type=checkbox]").forEach(function (cb) {
        cb.disabled = true;
      });
      markMine();
      if (submitBtn) submitBtn.classList.add("hidden");
      setNotice(message, type || "warning");
    }

    async function fetchResults() {
      return api("/api/polls/" + pollId + "/results", { cache: "no-store" });
    }

    async function refreshResults() {
      var data = await fetchResults();
      applyResults(data);
      return data;
    }

    function stopPolling() {
      if (refreshTimer) {
        clearInterval(refreshTimer);
        refreshTimer = null;
      }
    }

    function startPolling() {
      stopPolling();
      refreshTimer = setInterval(function () {
        if (document.visibilityState === "visible") {
          refreshResults().catch(function () { /* ignore transient errors */ });
        }
      }, 3000);
    }

    async function enterVoting(name) {
      setVoter(name);
      var label = $("#current-voter");
      if (label) label.textContent = voter;
      show(nameStep, false);
      show(votingStep, true);
      setStatus("");
      setNotice("", "");

      hasVoted = false;
      myOptionIds = new Set();

      try {
        var data = await fetchResults();
        myOptionIds = detectMyVotes(data);
        hasVoted = myOptionIds.size > 0;
        renderOptions(data.options);
        applyResults(data);
        if (hasVoted) {
          var storedEmoji = detectMyVoteEmoji(data);
          if (storedEmoji) setEmoji(storedEmoji);
          lockBallot("This name has already voted. Your ballot is locked.", "warning");
        } else if (submitBtn) {
          submitBtn.classList.remove("hidden");
        }
        startPolling();
      } catch (err) {
        setStatus("Could not load the poll: " + err.message);
      }
    }

    function leaveVoting() {
      stopPolling();
      clearVoter();
      hasVoted = false;
      myOptionIds = new Set();
      optionsList.innerHTML = "";
      show(nameStep, true);
      show(votingStep, false);
      setStatus("");
      setNotice("", "");
      if (submitBtn) submitBtn.classList.remove("hidden");
      var input = $("#voter-name");
      if (input) input.focus();
    }

    ensureEmoji();

    var shuffleEmoji = $("#shuffle-emoji");
    if (shuffleEmoji) {
      shuffleEmoji.addEventListener("click", function () {
        setEmoji(pickRandomEmoji(currentEmoji()));
      });
    }

    // Saved name -> go straight to the ballot.
    var saved = currentVoter();
    if (saved) {
      enterVoting(saved);
    } else {
      show(nameStep, true);
    }

    var nameContinue = $("#name-continue");
    if (nameContinue) {
      nameContinue.addEventListener("click", function () {
        var input = $("#voter-name");
        var name = (input.value || "").trim();
        if (!name) {
          nameError.textContent = "Enter your name to continue.";
          show(nameError, true);
          return;
        }
        show(nameError, false);
        enterVoting(name);
      });
    }

    var nameInput = $("#voter-name");
    if (nameInput) {
      nameInput.addEventListener("keydown", function (ev) {
        if (ev.key === "Enter") {
          ev.preventDefault();
          if (nameContinue) nameContinue.click();
        }
      });
    }

    var changeName = $("#change-name");
    if (changeName) {
      changeName.addEventListener("click", leaveVoting);
    }

    if (submitBtn) {
      submitBtn.addEventListener("click", async function () {
        var ids = $$("#options-list input[type=checkbox]:checked")
          .map(function (cb) { return parseInt(cb.value, 10); });
        if (!ids.length) {
          setStatus("Select at least one date before submitting.");
          return;
        }
        try {
          await api("/api/polls/" + pollId + "/vote", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ voter: voter, option_ids: ids, emoji: ensureEmoji() })
          });
          myOptionIds = new Set(ids);
          lockBallot("Vote saved. This name has already voted.", "success");
          setStatus("Vote saved. Thanks!");
          await refreshResults();
        } catch (err) {
          if (err.message && err.message.toLowerCase().indexOf("already voted") !== -1) {
            var data = await fetchResults();
            myOptionIds = detectMyVotes(data);
            applyResults(data);
            var storedEmoji = detectMyVoteEmoji(data);
            if (storedEmoji) setEmoji(storedEmoji);
            lockBallot("This name has already voted. Your ballot is locked.", "warning");
            setStatus("");
          } else {
            setStatus("Could not save vote: " + err.message);
          }
        }
      });
    }

    var copyPoll = $("#copy-poll-link");
    if (copyPoll) {
      copyPoll.addEventListener("click", function () {
        copyText(window.location.href, copyPoll, "Copy link");
      });
    }

    document.addEventListener("visibilitychange", function () {
      if (document.visibilityState === "visible" && voter) {
        refreshResults().catch(function () { /* ignore */ });
      }
    });

    window.addEventListener("beforeunload", stopPolling);
  }

  document.addEventListener("DOMContentLoaded", function () {
    initCreatePage();
    initPollPage();
  });
})();
