document.querySelectorAll("[data-preview-form]").forEach((form) => {
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    let notice = form.querySelector("[data-preview-notice]");
    if (!notice) {
      notice = document.createElement("p");
      notice.className = "alert alert-info mt-3 mb-0";
      notice.dataset.previewNotice = "";
      notice.setAttribute("role", "status");
      form.append(notice);
    }
    notice.textContent = "Поля заполнены. В макете данные не отправляются.";
  });
});

document.querySelectorAll("[data-vote]").forEach((widget) => {
  const score = widget.querySelector("[data-score]");
  const buttons = [...widget.querySelectorAll("[data-value]")];
  buttons.forEach((button) => {
    button.addEventListener("click", () => {
      const current = buttons.find((item) => item.getAttribute("aria-pressed") === "true");
      const next = current === button ? null : button;
      score.textContent = Number(score.textContent) - Number(current?.dataset.value || 0)
        + Number(next?.dataset.value || 0);
      buttons.forEach((item) => item.setAttribute("aria-pressed", String(item === next)));
    });
  });
});
