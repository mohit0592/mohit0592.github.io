window.PortfolioCharts = (function () {
  const instances = [];

  function palette() {
    const isLight = document.documentElement.getAttribute("data-theme") === "light";
    return {
      text: isLight ? "#0f172a" : "#e2e8f0",
      muted: isLight ? "#475569" : "#94a3b8",
      grid: isLight ? "#e2e8f0" : "#1e293b",
      accent: isLight ? "#0284c7" : "#38bdf8",
      green: isLight ? "#059669" : "#34d399",
      purple: isLight ? "#7c3aed" : "#a78bfa",
      amber: isLight ? "#d97706" : "#fbbf24",
      red: isLight ? "#dc2626" : "#f87171",
    };
  }

  function render(elId, buildOptionFn) {
    const el = document.getElementById(elId);
    if (!el || typeof echarts === "undefined") return null;
    const chart = echarts.init(el);
    const apply = () => {
      const p = palette();
      const opt = buildOptionFn(p);
      chart.setOption(
        {
          backgroundColor: "transparent",
          textStyle: { color: p.text, fontFamily: "Inter, sans-serif" },
          tooltip: { trigger: "axis", backgroundColor: "#0f172a", borderColor: "#334155", textStyle: { color: "#f8fafc" } },
          ...opt,
        },
        true
      );
    };
    apply();
    instances.push({ chart, apply });
    window.addEventListener("resize", () => chart.resize());
    window.addEventListener("portfolio-theme-change", apply);
    return chart;
  }

  return { render, palette };
})();
