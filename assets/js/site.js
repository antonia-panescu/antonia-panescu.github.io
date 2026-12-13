// "Abs" buttons toggle the abstract below each publication;
// "N more authors" swaps the shortened author list for the full one.
document.addEventListener("click", (event) => {
  const abs = event.target.closest(".abs-btn");
  if (abs) {
    const panel = document.getElementById(abs.getAttribute("aria-controls"));
    const open = abs.getAttribute("aria-expanded") === "true";
    abs.setAttribute("aria-expanded", String(!open));
    panel.hidden = open;
    return;
  }
  const more = event.target.closest(".more-authors");
  if (more) {
    const list = more.closest(".authors");
    list.querySelector(".authors-short").hidden = true;
    list.querySelector(".authors-full").hidden = false;
  }
});
