function showActionError(message) {
  const toast = document.querySelector("#action-error");
  toast.querySelector("[data-error-text]").textContent = message;
  bootstrap.Toast.getOrCreateInstance(toast, { delay: 6000 }).show();
}

function goToLogin(loginUrl) {
  const target = new URL(loginUrl, window.location.origin);
  target.searchParams.set("next", window.location.pathname + window.location.search + window.location.hash);
  window.location.assign(target);
}

document.addEventListener("submit", async (event) => {
  const form = event.target;
  const voting = form.matches("[data-vote]");
  const correct = form.matches("[data-correct]");
  if (!voting && !correct) return;

  event.preventDefault();
  const lock = voting ? form : document.querySelector("#answer-list");
  if (lock.dataset.pending) return;
  lock.dataset.pending = "true";

  try {
    const data = new FormData(form, event.submitter);
    const response = await fetch(form.action, {
      method: "POST",
      body: data,
      headers: { "X-CSRFToken": data.get("csrfmiddlewaretoken"), "Accept": "application/json" },
      credentials: "same-origin",
    });
    const result = response.headers.get("Content-Type")?.includes("application/json")
      ? await response.json() : {};
    if (response.status === 401 && result.login_url) {
      goToLogin(result.login_url);
      return;
    }
    if (!response.ok) {
      const fallback = response.status === 403
        ? "Защита формы отклонила запрос. Обновите страницу и попробуйте ещё раз."
        : "Не удалось выполнить действие. Попробуйте ещё раз.";
      showActionError(result.error || fallback);
      return;
    }

    if (voting) {
      form.querySelector("[data-score]").textContent = result.rating;
      form.querySelectorAll("[data-value]").forEach((button) => {
        button.setAttribute("aria-pressed", String(Number(button.value) === result.value));
      });
    } else {
      document.querySelectorAll("[data-correct]").forEach((widget) => {
        const answerId = widget.elements.answer_id.value;
        widget.querySelector("button").setAttribute("aria-pressed", String(answerId === String(result.answer_id)));
      });
    }
  } catch {
    showActionError("Не удалось связаться с сервером. Попробуйте ещё раз.");
  } finally {
    delete lock.dataset.pending;
  }
});
