const scanBtn = document.getElementById("scan-btn");
const scanBtnText = document.getElementById("scan-btn-text");
const subnetInput = document.getElementById("subnet");
const scanPortsCheckbox = document.getElementById("scan-ports");
const progressSection = document.getElementById("progress-section");
const progressFill = document.getElementById("progress-fill");
const progressText = document.getElementById("progress-text");
const summary = document.getElementById("summary");
const summaryHosts = document.getElementById("summary-hosts");
const summaryPorts = document.getElementById("summary-ports");
const summaryTime = document.getElementById("summary-time");
const emptyState = document.getElementById("empty-state");
const resultsGrid = document.getElementById("results-grid");

let pollTimer = null;
let scanStartTime = null;

scanBtn.addEventListener("click", startScan);

async function startScan() {
    const subnet = subnetInput.value.trim();
    if (!subnet) {
        alert("Please enter a subnet, e.g. 192.168.1.0/24");
        return;
    }

    resetUI();
    scanBtn.disabled = true;
    scanBtnText.textContent = "Scanning...";
    progressSection.style.display = "block";
    scanStartTime = Date.now();

    try {
        const res = await fetch("/api/scan", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                subnet: subnet,
                scan_ports: scanPortsCheckbox.checked,
            }),
        });
        const data = await res.json();
        if (data.error) {
            alert(data.error);
            finishScanUI();
            return;
        }
        pollJob(data.job_id);
    } catch (err) {
        alert("Failed to start scan: " + err.message);
        finishScanUI();
    }
}

function pollJob(jobId) {
    pollTimer = setInterval(async () => {
        try {
            const res = await fetch(`/api/scan/${jobId}`);
            const job = await res.json();

            if (job.total > 0) {
                const pct = Math.round((job.progress / job.total) * 100);
                progressFill.style.width = pct + "%";
                progressText.textContent = `Pinging hosts... ${job.progress}/${job.total} (${pct}%)`;
            }

            if (job.status === "done") {
                clearInterval(pollTimer);
                renderResults(job.results);
                finishScanUI();
            } else if (job.status === "error") {
                clearInterval(pollTimer);
                alert("Scan error: " + (job.error || "unknown error"));
                finishScanUI();
            }
        } catch (err) {
            clearInterval(pollTimer);
            finishScanUI();
        }
    }, 700);
}

function finishScanUI() {
    scanBtn.disabled = false;
    scanBtnText.textContent = "Start Scan";
    progressSection.style.display = "none";
}

function resetUI() {
    resultsGrid.innerHTML = "";
    emptyState.style.display = "none";
    summary.style.display = "none";
    progressFill.style.width = "0%";
}

function renderResults(devices) {
    const elapsed = ((Date.now() - scanStartTime) / 1000).toFixed(1);
    let totalPorts = 0;

    if (!devices || devices.length === 0) {
        emptyState.style.display = "block";
        emptyState.querySelector("p").innerHTML = "No devices found on this subnet.";
        summary.style.display = "none";
        return;
    }

    resultsGrid.innerHTML = "";
    devices.forEach((device) => {
        totalPorts += device.open_ports.length;

        const card = document.createElement("div");
        card.className = "device-card";

        const portsHtml = device.open_ports.length
            ? `<div class="ports-list">${device.open_ports
                  .map((p) => `<span class="port-chip">${p.port} · ${p.service}</span>`)
                  .join("")}</div>`
            : `<p class="no-ports">No common open ports detected</p>`;

        card.innerHTML = `
            <div class="device-header">
                <span class="device-ip">${device.ip}</span>
                <span class="badge">online</span>
            </div>
            <div class="device-hostname">${device.hostname ? device.hostname : "Hostname not resolved"}</div>
            ${device.mac ? `<div class="device-mac">MAC: ${device.mac}</div>` : ""}
            ${portsHtml}
        `;
        resultsGrid.appendChild(card);
    });

    summaryHosts.textContent = devices.length;
    summaryPorts.textContent = totalPorts;
    summaryTime.textContent = elapsed + "s";
    summary.style.display = "grid";
}
