(() => {
  const form = document.querySelector("[data-suggestions-url]");
  const input = form.querySelector("input");
  const list = form.querySelector(".search-suggestions");
  let timer;
  let request;
  let selected = -1;

  function setOpen(open) {
    list.hidden = !open;
    input.setAttribute("aria-expanded", String(open));
    if (!open) {
      selected = -1;
      input.removeAttribute("aria-activedescendant");
    }
  }

  function showSuggestions(results) {
    list.replaceChildren(...results.map((result, index) => {
      const row = document.createElement("li");
      row.setAttribute("role", "presentation");
      const link = document.createElement("a");
      link.id = `search-suggestion-${index}`;
      link.setAttribute("role", "option");
      link.setAttribute("aria-selected", "false");
      link.tabIndex = -1;
      link.textContent = result.title;
      link.href = result.url;
      row.append(link);
      return row;
    }));
    setOpen(list.childElementCount > 0);
  }

  input.addEventListener("input", () => {
    window.clearTimeout(timer);
    request?.abort();
    setOpen(false);
    const query = input.value.trim();
    if (query.length < 2) return;

    timer = window.setTimeout(async () => {
      const controller = new AbortController();
      request = controller;
      try {
        const url = new URL(form.dataset.suggestionsUrl, window.location.origin);
        url.searchParams.set("q", query);
        const response = await fetch(url, { signal: controller.signal });
        if (!response.ok) return;
        const { results } = await response.json();
        if (!controller.signal.aborted && document.activeElement === input) showSuggestions(results);
      } catch {
        if (request === controller) setOpen(false);
      }
    }, 280);
  });

  input.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      window.clearTimeout(timer);
      request?.abort();
      setOpen(false);
      return;
    }
    if (list.hidden) return;
    const links = [...list.querySelectorAll("a")];
    if (event.key === "Enter" && selected >= 0) {
      event.preventDefault();
      window.location.assign(links[selected].href);
    }
    if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
    event.preventDefault();
    selected = selected < 0 && event.key === "ArrowUp"
      ? links.length - 1
      : (selected + (event.key === "ArrowDown" ? 1 : -1) + links.length) % links.length;
    links.forEach((link, index) => link.setAttribute("aria-selected", String(index === selected)));
    input.setAttribute("aria-activedescendant", links[selected].id);
    links[selected].scrollIntoView({ block: "nearest" });
  });

  form.addEventListener("focusout", (event) => {
    if (!form.contains(event.relatedTarget)) setOpen(false);
  });
  document.addEventListener("pointerdown", (event) => {
    if (!form.contains(event.target)) setOpen(false);
  });
})();
