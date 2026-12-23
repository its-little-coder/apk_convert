function formatINRFromPaise(paise) {
  const rupees = Number(paise || 0) / 100;
  return (
    "Rs. " +
    rupees.toLocaleString("en-IN", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })
  );
}

function showError(message) {
  const box = document.getElementById("error-box");
  box.textContent = message;
  box.style.display = "block";
}

function renderFilesTable(files) {
  const tbody = document.getElementById("files-tbody");
  tbody.innerHTML = "";

  if (files.length === 0) {
    tbody.innerHTML = '<tr><td colspan="5">No imported files yet.</td></tr>';
    return;
  }

  for (const item of files) {
    const tr = document.createElement("tr");
    const shortHash = String(item.sha256 || "").slice(0, 12);

    tr.innerHTML = `
      <td>${item.file_name ?? ""}</td>
      <td>#${item.batch_run_id ?? "-"}</td>
      <td class="num">${item.row_count ?? 0}</td>
      <td class="num">${formatINRFromPaise(item.total_paise)}</td>
      <td><code title="${item.sha256 ?? ""}">${shortHash}</code></td>
    `;
    tbody.appendChild(tr);
  }
}

function renderRunsTable(runs) {
  const tbody = document.getElementById("runs-tbody");
  tbody.innerHTML = "";

  if (runs.length === 0) {
    tbody.innerHTML = '<tr><td colspan="6">No batch runs recorded yet.</td></tr>';
    return;
  }

  for (const run of runs) {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>#${run.id ?? "-"}</td>
      <td class="num">${run.files_imported ?? 0}</td>
      <td class="num">${run.files_skipped_dup ?? 0}</td>
      <td class="num">${run.rows_imported ?? 0}</td>
      <td class="num">${formatINRFromPaise(run.total_paise)}</td>
      <td>${run.created_at ?? "-"}</td>
    `;
    tbody.appendChild(tr);
  }
}

function renderDashboard(data) {
  const summary = data.summary || {};
  const files = Array.isArray(data.files) ? data.files : [];
  const runs = Array.isArray(data.runs) ? data.runs : [];

  document.getElementById("generated-at").textContent = data.generated_at
    ? `Generated: ${data.generated_at}`
    : "Read-only SQLite snapshot";

  document.getElementById("total-inr").textContent = formatINRFromPaise(
    summary.total_paise
  );
  document.getElementById("files-count").textContent = String(
    summary.files_imported ?? files.length
  );
  document.getElementById("rows-count").textContent = String(
    summary.rows_imported ?? 0
  );
  document.getElementById("dups-count").textContent = String(
    summary.files_skipped_dup ?? 0
  );

  renderFilesTable(files);
  renderRunsTable(runs);
}

document.getElementById("print-btn").addEventListener("click", () => {
  window.print();
});

fetch("./report.json", { cache: "no-store" })
  .then((res) => {
    if (!res.ok) {
      throw new Error(`HTTP ${res.status} while loading report.json`);
    }
    return res.json();
  })
  .then(renderDashboard)
  .catch((err) => {
    showError(
      `report.json load nahi hua (${err.message}). Make sure static/ folder se local server chal raha ho.`
    );
  });
document.getElementById("csv-btn").addEventListener("click", () => {
  const stamp = new Date().toISOString().slice(0, 10).replace(/-/g, "_");
  const sampleCsv = [
    "date,category,description,amount_inr,status",
    `${new Date().toISOString().slice(0, 10)},Fees,Sample entry,500.00,OK`,
  ].join("\n");

  const blob = new Blob([sampleCsv + "\n"], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);

  const link = document.createElement("a");
  link.href = url;
  link.download = `${stamp}_expenses.csv`;
  document.body.appendChild(link);
  link.click();
  link.remove();

  URL.revokeObjectURL(url);
});
