(() => {
    const input = document.getElementById("employee-input");
    const listEl = document.getElementById("employee-results");
    const dataEl = document.getElementById("employee-search-data");
    if (!input || !listEl || !dataEl) return;

    let rawEmployees = [];
    try {
        rawEmployees = JSON.parse(dataEl.textContent || "[]");
    } catch (_err) {
        return;
    }

    const fold = (text) =>
        String(text || "")
            .toLowerCase()
            .normalize("NFD")
            .replace(/[\u0300-\u036f]/g, "");

    const employees = rawEmployees.map((emp) => ({
        id: String(emp.id || ""),
        name: String(emp.name || ""),
        role: String(emp.role || ""),
        department: String(emp.department || ""),
        foldedId: fold(emp.id),
        foldedName: fold(emp.name),
    }));

    let matches = [];
    let activeIndex = -1;

    const hideList = () => {
        activeIndex = -1;
        listEl.classList.add("d-none");
        listEl.textContent = "";
    };

    const setActive = (nextIndex) => {
        const items = Array.from(listEl.querySelectorAll(".app-search-item"));
        if (!items.length) {
            activeIndex = -1;
            return;
        }
        activeIndex = Math.max(0, Math.min(nextIndex, items.length - 1));
        items.forEach((el, idx) => {
            const isActive = idx === activeIndex;
            el.classList.toggle("active", isActive);
            el.setAttribute("aria-selected", isActive ? "true" : "false");
        });
        items[activeIndex].scrollIntoView({ block: "nearest" });
    };

    const buildHighlightedName = (originalName, foldedName, query) => {
        const span = document.createElement("span");
        span.className = "app-search-name";
        const idx = query ? foldedName.indexOf(query) : -1;
        if (idx === -1) {
            span.textContent = originalName;
            return span;
        }
        const before = originalName.slice(0, idx);
        const match = originalName.slice(idx, idx + query.length);
        const after = originalName.slice(idx + query.length);

        if (before) span.appendChild(document.createTextNode(before));
        const strong = document.createElement("strong");
        strong.textContent = match;
        span.appendChild(strong);
        if (after) span.appendChild(document.createTextNode(after));
        return span;
    };

    const pickEmployee = (id) => {
        input.value = id;
        hideList();
        const form = input.form;
        if (form) {
            if (typeof form.requestSubmit === "function") {
                form.requestSubmit();
            } else {
                form.submit();
            }
        }
    };

    const renderList = (query) => {
        listEl.textContent = "";
        activeIndex = -1;
        matches = [];

        if (!query) {
            listEl.classList.add("d-none");
            return;
        }

        matches = employees
            .filter((emp) => emp.foldedName.includes(query) || emp.foldedId.includes(query))
            .slice(0, 20);

        if (!matches.length) {
            const emptyLi = document.createElement("li");
            emptyLi.className = "list-group-item text-muted app-search-empty";
            emptyLi.textContent = "No matches";
            listEl.appendChild(emptyLi);
            listEl.classList.remove("d-none");
            return;
        }

        for (const emp of matches) {
            const li = document.createElement("li");
            li.className = "list-group-item list-group-item-action app-search-item";
            li.setAttribute("role", "option");
            li.setAttribute("aria-selected", "false");
            li.dataset.id = emp.id;

            li.appendChild(buildHighlightedName(emp.name, emp.foldedName, query));

            const meta = document.createElement("span");
            meta.className = "text-muted app-search-meta";
            const parts = [emp.role, emp.department].filter(Boolean);
            meta.textContent = parts.length ? ` · ${parts.join(" · ")}` : "";
            li.appendChild(meta);

            const idEl = document.createElement("span");
            idEl.className = "app-search-id";
            idEl.textContent = emp.id;
            li.appendChild(idEl);

            li.addEventListener("mousedown", (e) => {
                e.preventDefault();
                pickEmployee(emp.id);
            });

            listEl.appendChild(li);
        }

        listEl.classList.remove("d-none");
    };

    input.addEventListener("input", () => {
        renderList(fold(input.value.trim()));
    });

    input.addEventListener("keydown", (e) => {
        const isOpen = !listEl.classList.contains("d-none");
        if (e.key === "ArrowDown") {
            if (!isOpen) return;
            e.preventDefault();
            setActive(activeIndex + 1);
        } else if (e.key === "ArrowUp") {
            if (!isOpen) return;
            e.preventDefault();
            setActive(activeIndex - 1);
        } else if (e.key === "Enter") {
            if (isOpen && activeIndex >= 0 && matches[activeIndex]) {
                e.preventDefault();
                pickEmployee(matches[activeIndex].id);
            }
        } else if (e.key === "Escape") {
            if (isOpen) {
                e.preventDefault();
                hideList();
            }
        }
    });

    document.addEventListener("mousedown", (e) => {
        if (e.target === input || listEl.contains(e.target)) return;
        hideList();
    });
})();