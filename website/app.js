(() => {
  const $ = (id) => document.getElementById(id);
  const data = JSON.parse($("study-data").textContent);
  const names = {
    baseline: "Original chunks",
    windows: "Small windows",
    neighbors: "Neighbor pairs",
  };
  const descriptions = {
    baseline: "Upstream-style 500-word chunks, maximum score",
    windows: "180-word windows, maximum score",
    neighbors: "180-word windows and each adjacent pair, maximum score",
  };
  const escape = (value) =>
    String(value).replace(
      /[&<>"']/g,
      (c) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[c],
    );
  const percent = (value) => (value * 100).toFixed(1) + "%";
  let selected = data.rows.find((r) => r.split === "test")?.id,
    method = "baseline",
    review = "all",
    paused = false,
    sceneVisible = true,
    animation;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const sceneObserver = new IntersectionObserver(
    ([entry]) => {
      sceneVisible = entry.isIntersecting;
      if (!sceneVisible) animation?.pause();
      else if (!paused && !reduced.matches && animation?.playState === "paused")
        animation.play();
    },
    { threshold: 0.15 },
  );
  function observeScene() {
    sceneObserver.disconnect();
    sceneObserver.observe(document.querySelector(".desk"));
  }
  function rows() {
    const term = $("search").value.trim().toLowerCase(),
      source = $("source").value,
      split = $("split").value;
    return data.rows.filter(
      (r) =>
        r.split === split &&
        (source === "all" || r.source === source) &&
        (review === "all" ||
          (r.scores &&
            r.scores.baseline > data.methods.baseline.dev.threshold !==
              r.scores.neighbors > data.methods.neighbors.dev.threshold)) &&
        (r.id + " " + r.claim_excerpt).toLowerCase().includes(term),
    );
  }
  function renderList() {
    const visible = rows();
    if (!visible.some((r) => r.id === selected)) selected = visible[0]?.id;
    $("case-count").textContent = visible.length + " sampled claims";
    $("case-list").innerHTML = visible.length
      ? visible
          .map(
            (r) =>
              '<li><button data-case="' +
              r.id +
              '" aria-current="' +
              (r.id === selected) +
              '"><small>' +
              escape(r.source.toUpperCase() + " / " + r.source_dataset) +
              "</small><strong>" +
              escape(r.claim_excerpt) +
              "</strong></button></li>",
          )
          .join("")
      : review === "changes"
        ? '<li>No decision-change cases match these filters. Reset filters to show all held-out claims.<button id="reset-filters">Reset filters</button></li>'
        : '<li>No claims match these filters. Reset filters to show all held-out claims.<button id="reset-filters">Reset filters</button></li>';
  }
  function renderDetail() {
    const row = data.rows.find((r) => r.id === selected);
    if (!row) {
      $("case-detail").innerHTML =
        '<h3 id="claim-heading">No selected claim</h3><p>Clear a filter to inspect the saved sample.</p>';
      return;
    }
    const evidence = row.evidence_excerpts?.[method];
    const windowName = (index) => {
      const count = row.windows?.windows.length || 0;
      return method === "neighbors" && index >= count
        ? "Pair " + (index - count + 1) + "+" + (index - count + 2)
        : "Window " + (index + 1);
    };
    let html =
      '<div class="sample-meta"><span>' +
      escape(row.id) +
      "</span><span>Benchmark label: " +
      (row.label ? "supported" : "unsupported") +
      "</span><span>" +
      escape(row.source_dataset + " · source ID " + row.original_id) +
      '</span><a href="https://github.com/Liyan06/AggreFact/blob/f0654b245232cd724d5caa5db4950abfb12d795e/data/aggre_fact_sota.csv">Original benchmark release</a></div><p class="claim-caption">Claim excerpt · Full summary was scored.</p><h3 class="claim" id="claim-heading">' +
      escape(row.claim_excerpt) +
      '</h3><div class="source-excerpt"><p>' +
      (evidence
        ? "Highest-scoring evidence · " + windowName(evidence.window_index)
        : "Source excerpt") +
      "</p><p>" +
      escape(evidence?.text || row.doc_excerpt) +
      '</p><p class="caption">Short excerpt. All policies scored the complete article in windows. A high-scoring window is not a verified explanation.</p></div><div class="method-buttons" role="group" aria-label="Evidence policy">';
    for (const key of Object.keys(names))
      html +=
        '<button data-method="' +
        key +
        '" aria-pressed="' +
        (method === key) +
        '">' +
        names[key] +
        "</button>";
    html += "</div>";
    if (row.scores) {
      const score = row.scores[method],
        threshold = data.methods[method].dev.threshold,
        pred = score > threshold;
      html +=
        '<div class="score-readout" role="status" aria-live="polite"><strong>' +
        percent(score) +
        "</strong><p>Maximum support score<br>" +
        names[method] +
        " predicts " +
        (pred ? "supported" : "unsupported") +
        " at threshold " +
        threshold.toFixed(3) +
        '</p></div><p class="method-note">' +
        descriptions[method] +
        ". " +
        (pred === Boolean(row.label) ? "Agrees with" : "Disagrees with") +
        ' the benchmark label.</p><div class="window-list" role="group" aria-label="Saved scores by evidence window">';
      row.windows[method].forEach((window, index) => {
        html +=
          '<div class="window-row"><span>' +
          windowName(index) +
          '</span><div class="track" aria-hidden="true"><div class="fill" style="width:' +
          Math.round(window.p * 1000) / 10 +
          '%"></div></div><span>' +
          percent(window.p) +
          "</span></div>";
      });
      html += "</div>";
    } else
      html +=
        '<p class="pending" role="status">Checkpoint inference is not complete. No model score or accuracy result is claimed for this case.</p>';
    $("case-detail").innerHTML = html;
  }
  function render() {
    document.querySelectorAll("[data-review]").forEach((button) => {
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.review === review),
      );
      button.disabled = button.dataset.review === "changes" && !data.methods;
    });
    $("review-note").textContent = data.methods
      ? "Use the saved decisions to inspect a context-policy change before adopting it."
      : "Decision-change queue becomes available after checkpoint inference.";
    renderList();
    renderDetail();
  }
  function replay() {
    animation?.cancel();
    if (reduced.matches || paused) return;
    animation = document
      .querySelector(".parcel")
      .animate(
        [{ transform: "translateX(0)" }, { transform: "translateX(236px)" }],
        { duration: 2200, easing: "cubic-bezier(.22,1,.36,1)", iterations: 1 },
      );
  }
  function adaptScale() {
    document.documentElement.classList.toggle(
      "large-type",
      parseFloat(
        getComputedStyle(document.documentElement).getPropertyValue(
          "--font-scale",
        ),
      ) >= 1.5,
    );
  }
  document.addEventListener("click", async (event) => {
    if (
      $("ui-content").isContentEditable &&
      event.target.closest("#ui-content")
    )
      return;
    if (event.target.closest("#reset-filters")) {
      $("search").value = "";
      $("source").value = "all";
      $("split").value = "test";
      review = "all";
      render();
      $("search").focus();
    }
    const row = event.target.closest("[data-case]");
    if (row) {
      selected = row.dataset.case;
      render();
      document.querySelector('[data-case="' + selected + '"]')?.focus();
    }
    const choice = event.target.closest("[data-method]");
    if (choice) {
      method = choice.dataset.method;
      renderDetail();
      document.querySelector('[data-method="' + method + '"]')?.focus();
    }
    const queue = event.target.closest("[data-review]");
    if (queue) {
      review = queue.dataset.review;
      document.querySelectorAll("[data-review]").forEach((button) => {
        button.setAttribute(
          "aria-pressed",
          String(button.dataset.review === review),
        );
      });
      render();
    }
    if (event.target.closest("#theme")) {
      const dark = document.documentElement.classList.toggle("dark");
      $("theme").textContent = dark ? "Light theme" : "Dark theme";
      localStorage.setItem("evidence-window-theme", dark ? "dark" : "light");
    }
    if (event.target.closest("#replay")) replay();
    if (event.target.closest("#motion")) {
      paused = !paused;
      $("motion").textContent = paused ? "Enable motion" : "Pause motion";
      $("motion").setAttribute("aria-pressed", String(paused));
      document.dispatchEvent(new CustomEvent("ui-motion-paused", { detail: paused }));
      if (paused) animation?.pause();
      else if (sceneVisible && animation?.playState === "paused")
        animation.play();
    }
    const copy = event.target.closest("[data-copy-code]");
    if (copy) {
      try {
        await navigator.clipboard.writeText(
          copy.previousElementSibling.textContent,
        );
        copy.textContent = "Copied";
      } catch {
        copy.textContent = "Copy unavailable";
      }
    }
  });
  document.addEventListener("input", (event) => {
    if (event.target.id === "search") render();
  });
  document.addEventListener("change", (event) => {
    if (["source", "split"].includes(event.target.id)) render();
  });
  document.addEventListener("ui-content-restored", () => {
    render();
    $("theme").textContent = document.documentElement.classList.contains("dark")
      ? "Light theme"
      : "Dark theme";
    $("motion").textContent = reduced.matches
      ? "Reduced motion"
      : paused
        ? "Enable motion"
        : "Pause motion";
    $("motion").disabled = reduced.matches;
    $("motion").setAttribute("aria-pressed", String(paused));
    observeScene();
  });
  document.addEventListener("ui-font-scale", adaptScale);
  new MutationObserver(adaptScale).observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["style"],
  });
  if (localStorage.getItem("evidence-window-theme") === "dark") {
    document.documentElement.classList.add("dark");
    $("theme").textContent = "Light theme";
  }
  if (reduced.matches) {
    $("motion").disabled = true;
    $("motion").textContent = "Reduced motion";
  }
  reduced.addEventListener("change", () => {
    if (reduced.matches) animation?.cancel();
    $("motion").disabled = reduced.matches;
    $("motion").textContent = reduced.matches
      ? "Reduced motion"
      : paused
        ? "Enable motion"
        : "Pause motion";
  });
  render();
  adaptScale();
  observeScene();
})();
