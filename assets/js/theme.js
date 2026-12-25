(function () {
  const saved = localStorage.getItem("mohit-portfolio-theme") || "dark";
  document.documentElement.setAttribute("data-theme", saved);

  window.addEventListener("DOMContentLoaded", () => {
    const btn = document.getElementById("theme-toggle");
    if (!btn) return;
    const syncLabel = () => {
      const cur = document.documentElement.getAttribute("data-theme");
      btn.textContent = cur === "dark" ? "Light Mode" : "Dark Mode";
    };
    syncLabel();
    btn.addEventListener("click", () => {
      const cur = document.documentElement.getAttribute("data-theme");
      const next = cur === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      localStorage.setItem("mohit-portfolio-theme", next);
      syncLabel();
      window.dispatchEvent(new CustomEvent("portfolio-theme-change", { detail: next }));
    });
  });
})();
