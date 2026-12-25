(async function () {
  const TABLES = {
    maang_financials: "data/sql_tables/maang_financials.json",
    retail_monthly_kpis: "data/sql_tables/retail_monthly_kpis.json",
    ev_expansion_priority: "data/sql_tables/ev_expansion_priority.json",
    streaming_cohorts: "data/sql_tables/streaming_cohorts.json",
    us_tech_sponsorship: "data/sql_tables/us_tech_sponsorship.json",
  };

  const PRESETS = [
    {
      label: "MAANG AI CapEx Leaders (Latest FY)",
      sql: "SELECT ticker, company_name, fiscal_year, revenue_busd, capex_busd, capex_to_revenue_pct, operating_margin_pct\nFROM maang_financials\nWHERE fiscal_year = (SELECT MAX(fiscal_year) FROM maang_financials)\nORDER BY capex_busd DESC;",
    },
    {
      label: "Retail Monthly Revenue & SLA",
      sql: "SELECT order_month, net_revenue_musd, total_orders, on_time_sla_pct, return_rate_pct\nFROM retail_monthly_kpis\nORDER BY order_month DESC\nLIMIT 12;",
    },
    {
      label: "US EV Expansion Priority",
      sql: "SELECT state_code, primary_metro, dc_fast_ports, registered_evs_k, evs_per_dc_fast_port, expansion_priority_score\nFROM ev_expansion_priority\nORDER BY expansion_priority_score DESC;",
    },
    {
      label: "Streaming Retention by Tier",
      sql: "SELECT plan_tier, month_offset, retention_pct, avg_watch_mins\nFROM streaming_cohorts\nWHERE month_offset IN (0, 3, 6, 12)\nORDER BY plan_tier, month_offset;",
    },
    {
      label: "US Tech Sponsorship Top 10",
      sql: "SELECT canonical_company, tier, total_approvals, approval_rate_pct, median_wage_usd\nFROM us_tech_sponsorship\nORDER BY total_approvals DESC\nLIMIT 10;",
    },
  ];

  const statusEl = document.getElementById("sql-status");
  const sqlInput = document.getElementById("sql-input");
  const resultEl = document.getElementById("sql-result");
  const presetBar = document.getElementById("sql-presets");
  const runBtn = document.getElementById("run-sql-btn");

  const loadedJson = {};
  await Promise.all(
    Object.entries(TABLES).map(async ([name, url]) => {
      const resp = await fetch(url);
      loadedJson[name] = await resp.json();
    })
  );

  let db = null;
  let conn = null;
  try {
    const duckdb = await import("https://cdn.jsdelivr.net/npm/@duckdb/duckdb-wasm@1.29.0/+esm");
    const bundle = await duckdb.selectBundle({
      mvp: {
        mainModule: "https://cdn.jsdelivr.net/npm/@duckdb/duckdb-wasm@1.29.0/dist/duckdb-mvp.wasm",
        mainWorker: "https://cdn.jsdelivr.net/npm/@duckdb/duckdb-wasm@1.29.0/dist/duckdb-browser-mvp.worker.js",
      },
      eh: {
        mainModule: "https://cdn.jsdelivr.net/npm/@duckdb/duckdb-wasm@1.29.0/dist/duckdb-eh.wasm",
        mainWorker: "https://cdn.jsdelivr.net/npm/@duckdb/duckdb-wasm@1.29.0/dist/duckdb-browser-eh.worker.js",
      },
    });
    const workerUrl = URL.createObjectURL(new Blob([`importScripts("${bundle.mainWorker}");`], { type: "text/javascript" }));
    const worker = new Worker(workerUrl);
    db = new duckdb.AsyncDuckDB(new duckdb.ConsoleLogger(), worker);
    await db.instantiate(bundle.mainModule);
    conn = await db.connect();

    for (const [name, rows] of Object.entries(loadedJson)) {
      await db.registerFileText(`${name}.json`, JSON.stringify(rows));
      await conn.query(`CREATE TABLE ${name} AS SELECT * FROM read_json_auto('${name}.json');`);
    }
    statusEl.textContent = "DuckDB-Wasm Ready (5 Gold tables loaded in-browser)";
  } catch (err) {
    statusEl.textContent = "Fallback Mode (Local JSON Table Viewer — CDN offline)";
  }

  function renderTable(rows) {
    if (!rows.length) {
      resultEl.innerHTML = "<p class='muted'>Query returned 0 rows.</p>";
      return;
    }
    const cols = Object.keys(rows[0]);
    resultEl.innerHTML = `<div class="table-wrap"><table><thead><tr>${cols.map((c) => `<th>${c}</th>`).join("")}</tr></thead><tbody>${rows
      .slice(0, 100)
      .map((r) => `<tr>${cols.map((c) => `<td>${r[c]}</td>`).join("")}</tr>`)
      .join("")}</tbody></table></div><p class="muted" style="margin-top:8px;">Showing ${Math.min(rows.length, 100)} of ${rows.length} row(s).</p>`;
  }

  async function executeQuery() {
    const query = sqlInput.value.trim();
    if (!query) return;
    if (conn) {
      try {
        const res = await conn.query(query);
        const rows = res.toArray().map((r) => r.toJSON());
        renderTable(rows);
        return;
      } catch (e) {
        resultEl.innerHTML = `<div class="metric-pill" style="color:var(--danger); border-color:var(--danger);">SQL Error: ${e.message}</div>`;
        return;
      }
    }
    // Pure-JS fallback if DuckDB-Wasm CDN is blocked
    const match = query.match(/FROM\s+([a-zA-Z0-9_]+)/i);
    const tbl = match && loadedJson[match[1]] ? loadedJson[match[1]] : loadedJson.maang_financials;
    renderTable(tbl);
  }

  presetBar.innerHTML = PRESETS.map(
    (p, idx) => `<button class="pill ${idx === 0 ? "active" : ""}" data-idx="${idx}" type="button">${p.label}</button>`
  ).join("");
  presetBar.querySelectorAll(".pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      presetBar.querySelectorAll(".pill").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      sqlInput.value = PRESETS[Number(btn.dataset.idx)].sql;
      executeQuery();
    });
  });

  sqlInput.value = PRESETS[0].sql;
  runBtn.addEventListener("click", executeQuery);
  executeQuery();
})();
