(() => {
  const answers = document.querySelector("#answers[data-ws-url]");
  const notice = document.querySelector("#live-answer-notice");
  const fragment = document.querySelector("#answer-fragment");
  let pending;
  let unseen = 0;

  async function getConnectionToken() {
    const response = await fetch(answers.dataset.tokenUrl, { credentials: "same-origin", cache: "no-store" });
    if (!response.ok) throw new Error("Не удалось получить токен.");
    return (await response.json()).token;
  }

  function announce(count) {
    notice.textContent = count > 1 ? `Новые ответы: ${count}. ` : "У вопроса появился новый ответ. ";
    const firstPage = document.createElement("a");
    const address = new URL(window.location.href);
    address.searchParams.delete("page");
    address.searchParams.delete("answer");
    address.hash = "answers";
    firstPage.href = address.href;
    firstPage.textContent = "Открыть первую страницу ответов";
    notice.append(firstPage);
    notice.hidden = false;
  }

  async function refreshAnswerList(answerId) {
    pending?.abort();
    const controller = new AbortController();
    pending = controller;
    const url = new URL(answers.dataset.fragmentUrl, window.location.origin);
    url.searchParams.set("new_answer", answerId);

    try {
      const response = await fetch(url, { credentials: "same-origin", signal: controller.signal });
      if (!response.ok) throw new Error("Не удалось обновить ответы.");
      const html = await response.text();
      if (controller.signal.aborted) return;
      const template = document.createElement("template");
      template.innerHTML = html;
      const newList = template.content.querySelector("#answer-list");
      if (!newList) throw new Error("Не получен список ответов.");
      fragment.replaceChildren(template.content);
      document.querySelector("[data-answer-count]").textContent = `Ответов: ${newList.dataset.total}`;
      notice.hidden = true;
    } catch {
      if (!controller.signal.aborted) announce(++unseen);
    }
  }

  const client = new Centrifuge(answers.dataset.wsUrl, { getToken: getConnectionToken });
  const subscription = client.newSubscription(answers.dataset.channel);
  subscription.on("publication", ({ data }) => {
    if (document.getElementById(`answer-${data.answer_id}`)) return;
    if (answers.dataset.page === "1") {
      refreshAnswerList(data.answer_id);
    } else {
      announce(++unseen);
    }
  });
  subscription.subscribe();
  client.connect();
})();
