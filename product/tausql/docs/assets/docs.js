(function () {
  "use strict";

  const THEME_KEY = "tausql-docs-theme";
  const isJa = document.documentElement.lang === "ja";

  const COPY_LABEL = isJa ? "コピー" : "Copy";
  const COPIED_LABEL = isJa ? "コピー済み" : "Copied";
  const EMPTY_SEARCH = isJa
    ? "該当するセクションが見つかりません。"
    : "No matching documentation sections found.";

  /* ==================== THEME ==================== */
  function getPreferredTheme() {
    try {
      const saved = localStorage.getItem(THEME_KEY);
      if (saved === "dark" || saved === "light") return saved;
    } catch (_) {
      // ignore storage errors
    }
    return window.matchMedia &&
      window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  }

  function applyTheme(theme, persist) {
    document.documentElement.setAttribute("data-theme", theme);
    const btn = document.getElementById("themeToggle");
    if (btn) {
      const label =
        theme === "dark"
          ? isJa
            ? "ライトテーマに切り替え"
            : "Switch to light theme"
          : isJa
            ? "ダークテーマに切り替え"
            : "Switch to dark theme";
      btn.setAttribute("aria-label", label);
      btn.setAttribute("title", label);
    }
    if (persist) {
      try {
        localStorage.setItem(THEME_KEY, theme);
      } catch (_) {
        // ignore storage errors
      }
    }
  }

  /* ==================== SIDEBAR DRAWER (MOBILE) ==================== */
  function initMobileSidebar() {
    const toggle = document.getElementById("sidebarToggle");
    const closeBtn = document.getElementById("sidebarClose");
    const sidebar = document.getElementById("docsSidebar");
    const backdrop = document.getElementById("sidebarBackdrop");
    if (!toggle || !sidebar || !backdrop) return;

    function setOpen(open) {
      sidebar.classList.toggle("is-open", open);
      backdrop.classList.toggle("is-open", open);
      toggle.setAttribute("aria-expanded", String(open));
      document.body.style.overflow = open ? "hidden" : "";
    }

    toggle.addEventListener("click", () => {
      setOpen(!sidebar.classList.contains("is-open"));
    });
    if (closeBtn) {
      closeBtn.addEventListener("click", () => setOpen(false));
    }
    backdrop.addEventListener("click", () => setOpen(false));

    sidebar.querySelectorAll("a[href^='#']").forEach((link) => {
      link.addEventListener("click", () => {
        if (window.innerWidth <= 960) setOpen(false);
      });
    });

    window.addEventListener("resize", () => {
      if (window.innerWidth > 960 && sidebar.classList.contains("is-open")) {
        setOpen(false);
      }
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && sidebar.classList.contains("is-open")) {
        setOpen(false);
      }
    });
  }

  /* ==================== TOC & SCROLL SPY ==================== */
  function initTocAndScrollSpy() {
    const tocList = document.getElementById("tocList");
    const article = document.getElementById("docsArticle");
    if (!tocList || !article) return;

    const headings = Array.from(
      article.querySelectorAll("section.doc-section[id] > h2, h3[id]"),
    );

    const items = [];
    tocList.textContent = "";

    headings.forEach((heading) => {
      const section = heading.closest("section.doc-section[id]");
      const id = heading.id || (section ? section.id : "");
      if (!id) return;

      // Ensure anchor link works directly
      const clone = heading.cloneNode(true);
      clone.querySelectorAll(".heading-anchor, .badge").forEach((n) => n.remove());
      const title = clone.textContent.trim();
      if (!title) return;

      const li = document.createElement("li");
      li.className = heading.tagName === "H3" ? "toc-item is-sub" : "toc-item";
      const a = document.createElement("a");
      a.href = `#${id}`;
      a.textContent = title;
      a.dataset.targetId = id;
      li.appendChild(a);
      tocList.appendChild(li);
      const targetEl = heading.tagName === "H2" && section ? section : heading;
      items.push({ id, heading, targetEl, tocLink: a });
    });

    const sidebarLinks = new Map();
    document.querySelectorAll("#docsSidebar a.nav-link[href^='#']").forEach((a) => {
      const id = a.getAttribute("href").slice(1);
      sidebarLinks.set(id, a);
    });

    function setActive(activeId) {
      if (!activeId) return;
      items.forEach((item) => {
        item.tocLink.classList.toggle("is-active", item.id === activeId);
      });

      // Match sidebar link (either exact id or parent section id)
      let sidebarId = sidebarLinks.has(activeId) ? activeId : null;
      if (!sidebarId) {
        const el = document.getElementById(activeId);
        const parentSection = el ? el.closest("section.doc-section[id]") : null;
        if (parentSection && sidebarLinks.has(parentSection.id)) {
          sidebarId = parentSection.id;
        }
      }
      if (sidebarId) {
        sidebarLinks.forEach((link, id) => {
          link.classList.toggle("is-active", id === sidebarId);
        });
      }
    }

    if (items.length > 0) {
      setActive(items[0].id);
    }

    function syncFromScroll() {
      if (items.length === 0) return;
      const offset = 110;
      let current = items[0].id;
      for (let i = 0; i < items.length; i++) {
        const rect = items[i].targetEl.getBoundingClientRect();
        if (rect.top <= offset) {
          current = items[i].id;
        } else {
          break;
        }
      }
      // If scrolled to the very bottom, activate last heading
      if (
        window.innerHeight + window.scrollY >=
        document.documentElement.scrollHeight - 4
      ) {
        current = items[items.length - 1].id;
      }
      setActive(current);
    }

    let rafPending = false;
    function scheduleSync() {
      if (rafPending) return;
      rafPending = true;
      window.requestAnimationFrame(() => {
        rafPending = false;
        syncFromScroll();
      });
    }

    if ("IntersectionObserver" in window && items.length > 0) {
      const observer = new IntersectionObserver(
        () => {
          scheduleSync();
        },
        {
          rootMargin: "-64px 0px -60% 0px",
          threshold: [0, 1],
        },
      );

      items.forEach((item) => {
        observer.observe(item.heading);
      });
    }

    window.addEventListener("scroll", scheduleSync, { passive: true });
    window.addEventListener("hashchange", () => {
      const id = window.location.hash.slice(1);
      if (id) setActive(id);
    });
  }

  /* ==================== COPY CODE BUTTONS ==================== */
  function initCodeCopy() {
    document.querySelectorAll(".code-block .copy-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const block = btn.closest(".code-block");
        const codeEl = block ? block.querySelector("pre code") : null;
        if (!codeEl) return;
        const text = codeEl.textContent || "";

        let copied = false;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          try {
            await navigator.clipboard.writeText(text);
            copied = true;
          } catch (_) {
            copied = false;
          }
        }
        if (!copied) {
          const ta = document.createElement("textarea");
          ta.value = text;
          ta.setAttribute("readonly", "");
          ta.style.position = "fixed";
          ta.style.opacity = "0";
          document.body.appendChild(ta);
          ta.select();
          try {
            document.execCommand("copy");
            copied = true;
          } catch (_) {
            copied = false;
          }
          document.body.removeChild(ta);
        }

        const labelEl = btn.querySelector(".copy-label");
        if (labelEl) {
          labelEl.textContent = COPIED_LABEL;
        } else {
          btn.textContent = COPIED_LABEL;
        }
        btn.classList.add("is-copied");
        window.setTimeout(() => {
          if (labelEl) {
            labelEl.textContent = COPY_LABEL;
          } else {
            btn.textContent = COPY_LABEL;
          }
          btn.classList.remove("is-copied");
        }, 1800);
      });
    });
  }

  /* ==================== QUICK SEARCH MODAL (⌘K / /) ==================== */
  function initSearch() {
    const modal = document.getElementById("searchModal");
    const trigger = document.getElementById("searchTrigger");
    const backdrop = document.getElementById("searchBackdrop");
    const input = document.getElementById("searchInput");
    const list = document.getElementById("searchResults");
    const article = document.getElementById("docsArticle");
    if (!modal || !trigger || !input || !list || !article) return;

    // Build index from sections & subsections
    const index = [];
    const navGroupById = new Map();
    document.querySelectorAll("#docsSidebar .nav-group").forEach((group) => {
      const groupTitle = group.querySelector(".nav-group-title")?.textContent.trim() || "";
      group.querySelectorAll("a.nav-link[href^='#']").forEach((a) => {
        navGroupById.set(a.getAttribute("href").slice(1), groupTitle);
      });
    });

    article.querySelectorAll("section.doc-section[id]").forEach((section) => {
      const id = section.id;
      const h2 = section.querySelector(":scope > h2");
      if (!h2) return;
      const clone = h2.cloneNode(true);
      clone.querySelectorAll(".heading-anchor, .badge").forEach((n) => n.remove());
      const title = clone.textContent.trim();
      const firstPara = section.querySelector(":scope > p");
      const snippet = firstPara
        ? firstPara.textContent.trim().slice(0, 140)
        : "";
      const keywords = (section.getAttribute("data-keywords") || "") + " " + section.textContent;
      index.push({
        id,
        title,
        group: navGroupById.get(id) || (isJa ? "ドキュメント" : "Documentation"),
        snippet,
        haystack: (title + " " + keywords).toLowerCase(),
      });

      section.querySelectorAll("h3[id]").forEach((h3) => {
        const subClone = h3.cloneNode(true);
        subClone.querySelectorAll(".heading-anchor, .badge").forEach((n) => n.remove());
        const subTitle = subClone.textContent.trim();
        const nextP = h3.nextElementSibling;
        const subSnippet =
          nextP && nextP.tagName === "P" ? nextP.textContent.trim().slice(0, 140) : snippet;
        index.push({
          id: h3.id,
          title: subTitle,
          group: title,
          snippet: subSnippet,
          haystack: (subTitle + " " + title + " " + subSnippet).toLowerCase(),
        });
      });
    });

    let selectedIdx = 0;
    let currentMatches = [];

    function renderResults(query) {
      const q = query.trim().toLowerCase();
      if (!q) {
        currentMatches = index.filter((item) => navGroupById.has(item.id)).slice(0, 12);
      } else {
        const tokens = q.split(/\s+/).filter(Boolean);
        currentMatches = index
          .map((item) => {
            if (!tokens.every((t) => item.haystack.includes(t))) return null;
            let score = 0;
            const tl = item.title.toLowerCase();
            if (tl === q) score += 100;
            else if (tl.startsWith(q)) score += 60;
            else if (tl.includes(q)) score += 30;
            tokens.forEach((t) => {
              if (tl.includes(t)) score += 15;
            });
            return { item, score };
          })
          .filter(Boolean)
          .sort((a, b) => b.score - a.score)
          .slice(0, 14)
          .map((entry) => entry.item);
      }

      selectedIdx = 0;
      list.textContent = "";

      if (currentMatches.length === 0) {
        const empty = document.createElement("li");
        empty.className = "search-empty";
        empty.textContent = EMPTY_SEARCH;
        list.appendChild(empty);
        return;
      }

      currentMatches.forEach((item, i) => {
        const li = document.createElement("li");
        li.className = "search-result-item";
        const a = document.createElement("a");
        a.href = `#${item.id}`;
        if (i === 0) a.classList.add("is-selected");

        const top = document.createElement("div");
        top.className = "search-result-title";
        const titleSpan = document.createElement("span");
        titleSpan.textContent = item.title;
        const groupSpan = document.createElement("span");
        groupSpan.className = "search-result-group";
        groupSpan.textContent = item.group;
        top.appendChild(titleSpan);
        top.appendChild(groupSpan);

        a.appendChild(top);
        if (item.snippet) {
          const snip = document.createElement("div");
          snip.className = "search-result-snippet";
          snip.textContent = item.snippet;
          a.appendChild(snip);
        }

        a.addEventListener("click", () => closeModal());
        li.appendChild(a);
        list.appendChild(li);
      });
    }

    function updateSelected() {
      const links = list.querySelectorAll(".search-result-item a");
      links.forEach((el, i) => {
        el.classList.toggle("is-selected", i === selectedIdx);
        if (i === selectedIdx) {
          el.scrollIntoView({ block: "nearest" });
        }
      });
    }

    function openModal() {
      modal.hidden = false;
      input.value = "";
      renderResults("");
      window.requestAnimationFrame(() => input.focus());
    }

    function closeModal() {
      modal.hidden = true;
      trigger.focus({ preventScroll: true });
    }

    trigger.addEventListener("click", openModal);
    if (backdrop) backdrop.addEventListener("click", closeModal);
    input.addEventListener("input", () => renderResults(input.value));

    input.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        e.preventDefault();
        closeModal();
        return;
      }
      if (e.key === "ArrowDown") {
        e.preventDefault();
        if (currentMatches.length > 0) {
          selectedIdx = (selectedIdx + 1) % currentMatches.length;
          updateSelected();
        }
        return;
      }
      if (e.key === "ArrowUp") {
        e.preventDefault();
        if (currentMatches.length > 0) {
          selectedIdx = (selectedIdx - 1 + currentMatches.length) % currentMatches.length;
          updateSelected();
        }
        return;
      }
      if (e.key === "Enter") {
        const target = currentMatches[selectedIdx];
        if (target) {
          e.preventDefault();
          closeModal();
          const el = document.getElementById(target.id);
          if (el) {
            history.pushState(null, "", `#${target.id}`);
            el.scrollIntoView({ behavior: "smooth" });
          }
        }
      }
    });

    document.addEventListener("keydown", (e) => {
      const tag = e.target && e.target.tagName;
      const inField =
        tag === "INPUT" ||
        tag === "TEXTAREA" ||
        tag === "SELECT" ||
        (e.target && e.target.isContentEditable);

      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        if (modal.hidden) openModal();
        else closeModal();
        return;
      }
      if (e.key === "/" && !inField && !e.metaKey && !e.ctrlKey && !e.altKey && modal.hidden) {
        e.preventDefault();
        openModal();
        return;
      }
      if (e.key === "Escape" && !modal.hidden) {
        e.preventDefault();
        closeModal();
      }
    });
  }

  /* ==================== INIT ==================== */
  document.addEventListener("DOMContentLoaded", () => {
    applyTheme(getPreferredTheme(), false);

    const themeToggle = document.getElementById("themeToggle");
    if (themeToggle) {
      themeToggle.addEventListener("click", () => {
        const current = document.documentElement.getAttribute("data-theme") || "light";
        applyTheme(current === "dark" ? "light" : "dark", true);
      });
    }

    initMobileSidebar();
    initTocAndScrollSpy();
    initCodeCopy();
    initSearch();
  });
})();
