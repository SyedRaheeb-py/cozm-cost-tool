document.addEventListener("DOMContentLoaded", () => {
    if (window.bootstrap?.Tooltip) {
        document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach((el) => {
            window.bootstrap.Tooltip.getOrCreateInstance(el);
        });
    }

    const parseNum = (val) => {
        const cleaned = String(val ?? "").replace(/[^0-9.-]+/g, "");
        const num = Number(cleaned);
        return Number.isFinite(num) ? num : 0;
    };

    document.querySelectorAll("[data-sortable-table]").forEach((table) => {
        const bodies = Array.from(table.querySelectorAll("tbody"));
        if (!bodies.length) return;

        let activeCol = null;
        let direction = "asc";

        const buttons = Array.from(table.querySelectorAll("[data-sort-col]"));
        buttons.forEach((btn) => {
            btn.addEventListener("click", (event) => {
                event.preventDefault();
                const col = btn.dataset.sortCol;
                const type = btn.dataset.sortType || "text";

                if (activeCol === col) {
                    direction = direction === "asc" ? "desc" : "asc";
                } else {
                    activeCol = col;
                    direction = type === "num" ? "desc" : "asc";
                }

                const attrName = `data-sort-${col}`;

                bodies.forEach((tbody) => {
                    const rows = Array.from(tbody.querySelectorAll("tr"));
                    rows.sort((a, b) => {
                        const rawA = a.getAttribute(attrName) ?? "";
                        const rawB = b.getAttribute(attrName) ?? "";
                        let cmp = 0;

                        if (type === "num") {
                            cmp = parseNum(rawA) - parseNum(rawB);
                        } else {
                            cmp = rawA.localeCompare(rawB, undefined, { sensitivity: "base" });
                        }

                        return direction === "asc" ? cmp : -cmp;
                    });
                    tbody.append(...rows);
                });

                buttons.forEach((other) => {
                    const icon = other.querySelector(".bi");
                    const isCurrent = other === btn;
                    other.classList.toggle("is-active", isCurrent);
                    if (!icon) return;
                    icon.className = "bi " + (
                        !isCurrent
                            ? "bi-arrow-down-up"
                            : direction === "asc"
                                ? "bi-arrow-up"
                                : "bi-arrow-down"
                    );
                });
            });
        });
    });
});