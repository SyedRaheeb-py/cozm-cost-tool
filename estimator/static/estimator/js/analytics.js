document.addEventListener("DOMContentLoaded", () => {
    const dataEl = document.getElementById("analytics-data");
    if (!dataEl) {
        return;
    }

    const data = JSON.parse(dataEl.textContent);
    const fmtGBP = (value) =>
        value.toLocaleString("en-GB", {
            style: "currency",
            currency: "GBP",
            maximumFractionDigits: 0,
        });

    const TEAL = "#0d9488";
    const NEGATIVE_COLOR = "#dc2626";
    const DEPT_COLORS = ["#0d9488", "#3b82f6", "#f59e0b", "#8b5cf6", "#64748b"];

    const moneyCanvas = document.getElementById("money-breakdown-chart");
    if (moneyCanvas && Array.isArray(data.money_bars)) {
        const labels = data.money_bars.map((item) => item.label);
        const values = data.money_bars.map((item) => item.amount_gbp);
        const colors = values.map((v) => (v < 0 ? NEGATIVE_COLOR : TEAL));

        const totalNet = values.reduce((acc, v) => acc + v, 0);
        const homePayItem = data.money_bars.find((item) => item.key === "Home pay");
        const findingEl = document.getElementById("money-chart-finding");
        if (findingEl && homePayItem && totalNet > 0) {
            const pct = Math.round((homePayItem.amount_gbp / totalNet) * 100);
            findingEl.textContent = `Home pay is only ${pct}% of the net cost.`;
        }

        new Chart(moneyCanvas, {
            type: "bar",
            data: {
                labels,
                datasets: [
                    {
                        label: "Amount (GBP)",
                        data: values,
                        backgroundColor: colors,
                        borderRadius: 4,
                    },
                ],
            },
            options: {
                indexAxis: "y",
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: (ctx) => fmtGBP(ctx.parsed.x),
                        },
                    },
                },
                scales: {
                    x: {
                        ticks: {
                            callback: (value) => fmtGBP(Number(value)),
                        },
                    },
                },
            },
        });
    }

    const deptCanvas = document.getElementById("department-donut-chart");
    const legendEl = document.getElementById("department-legend");
    if (deptCanvas && Array.isArray(data.departments) && data.departments.length > 0) {
        const rawGroups = data.departments;
        const groups = rawGroups.length > 5
            ? [
                ...rawGroups.slice(0, 4),
                rawGroups.slice(4).reduce(
                    (acc, item) => ({
                        label: "Other",
                        amount_gbp: acc.amount_gbp + Number(item.amount_gbp || 0),
                        share_pct: Number((acc.share_pct + Number(item.share_pct || 0)).toFixed(1)),
                        headcount: acc.headcount + Number(item.headcount || 0),
                    }),
                    { label: "Other", amount_gbp: 0, share_pct: 0, headcount: 0 }
                ),
            ]
            : rawGroups;

        const formatPeople = (count) => {
            const n = Number(count || 0);
            return `${n} ${n === 1 ? "person" : "people"}`;
        };

        const labels = groups.map((d) => d.label);
        const values = groups.map((d) => d.amount_gbp);
        const sliceColors = groups.map((_, idx) => DEPT_COLORS[idx % DEPT_COLORS.length]);

        const topGroup = groups[0];
        const deptFindingEl = document.getElementById("dept-chart-finding");
        if (deptFindingEl && topGroup) {
            deptFindingEl.textContent = `${topGroup.label} accounts for ${topGroup.share_pct}% of the team's cost.`;
        }

        new Chart(deptCanvas, {
            type: "doughnut",
            data: {
                labels,
                datasets: [
                    {
                        data: values,
                        backgroundColor: sliceColors,
                        borderWidth: 1,
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: (ctx) => {
                                const group = groups[ctx.dataIndex];
                                return `${group.label} · ${formatPeople(group.headcount)} · ${group.share_pct}%`;
                            },
                        },
                    },
                },
            },
        });

        if (legendEl) {
            legendEl.innerHTML = groups
                .map((group, idx) => {
                    const color = sliceColors[idx];
                    return `
                        <li class="d-flex align-items-center justify-content-between py-1">
                            <span class="d-inline-flex align-items-center gap-2">
                                <span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:${color};"></span>
                                <span>${group.label} &middot; ${formatPeople(group.headcount)} &middot; ${group.share_pct}%</span>
                            </span>
                        </li>
                    `;
                })
                .join("");
        }
    }
});