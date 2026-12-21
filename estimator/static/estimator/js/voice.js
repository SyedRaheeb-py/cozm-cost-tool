(() => {
    const btn = document.getElementById("voice-button");
    const panel = document.getElementById("voice-panel");
    const statusEl = document.getElementById("voice-status");
    const userBubble = document.getElementById("voice-user-bubble");
    const replyBubble = document.getElementById("voice-reply-bubble");
    const closeBtn = document.getElementById("voice-close-btn");

    const RecognitionCtor = window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!btn) return;

    if(!RecognitionCtor) {
        btn.disabled = true;
        btn.title = "Voice works in Chrome or Edge";
        return;
    }

    const urls = JSON.parse(document.getElementById("voice-urls-data")?.textContent || "{}");
    const immigration = JSON.parse(document.getElementById("voice-immigration-data")?.textContent || "{}");
    const pageResultEl = document.getElementById("voice-result-data");
    const team = JSON.parse(document.getElementById("voice-team-data")?.textContent || "null");
    const pageTab = JSON.parse(document.getElementById("voice-page-data")?.textContent || "null");
    const analyticsVoice = JSON.parse(document.getElementById("voice-analytics-data")?.textContent || "null");
    const methodEl = document.getElementById("voice-method");
    
    let cachedResult = pageResultEl ? JSON.parse(pageResultEl.textContent) : null;

    const costForm = document.getElementById("assignment-cost-form");
    const groupForm = document.getElementById("group-form");
    const suggestBtn = document.getElementById("suggest-team-btn");
    const PENDING_KEY = "pendingVoice";
    const invalidateCachedResult = () => {
        cachedResult = null;
    };
    costForm?.addEventListener("input", invalidateCachedResult);
    costForm?.addEventListener("change", invalidateCachedResult);

    const gbpFormatter = new Intl.NumberFormat("en-GB", {
        style: "currency",
        currency: "GBP",
    });

    const formatGbp = (val) => gbpFormatter.format(Number(val));

    const showPanel = (statusText) => {
        if (!panel) return;
        panel.classList.remove("d-none");
        if (statusEl) statusEl.textContent = statusText;
    };

    const setReply = (text) => {
        if (replyBubble) replyBubble.textContent = text;
    };

    const formatForSpeech = (text) =>
        text.replace(/£([\d,]+(?:\.\d{1,2})?)/g, (_match, numStr) => {
            const val = Number(numStr.replace(/,/g, ""));
            if (!Number.isFinite(val)) return _match;
            if (val >= 1_000_000) {
                const millions = (val / 1_000_000).toFixed(2).replace(/\.?0+$/, "");
                return `${millions} million pounds`;
            }
            const whole = Math.floor(val);
            const pence = Math.round((val - whole) * 100);
            if (pence === 0) return `${whole} pounds`;
            return `${whole} pounds and ${pence} pence`;
        });

    const speak = (text, onEndCallback) => {
        setReply(text);
        if (!("speechSynthesis" in window)) {
            if (onEndCallback) onEndCallback();
            return;
        }
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(formatForSpeech(text));
        utterance.lang = "en-GB";
        if (onEndCallback) {
            utterance.onend = onEndCallback;
            utterance.onerror = onEndCallback; 
        }
        window.speechSynthesis.speak(utterance);
    };

    const needsTeamFirst = () => Boolean(!team && groupForm && suggestBtn);

    const suggestTeamThenAnswer = (name, tab, text) => {
        if (!groupForm || !suggestBtn) {
            speak("Choose a team on the Group page first.");
            return;
        }
        if (typeof groupForm.checkValidity === "function" && !groupForm.checkValidity()) {
            if (typeof groupForm.reportValidity === "function") {
                groupForm.reportValidity();
            }
            speak("Check the team inputs before suggesting a team.");
            return;
        }
        try {
            sessionStorage.setItem(PENDING_KEY, JSON.stringify({ name, tab, text }));
        } catch (_err) {
            
        }
        speak("Suggesting a team with the current inputs…", () => {
            groupForm.requestSubmit(suggestBtn);
        });
    };

    const handleCostQuestion = async (transcript, intentName = "total") => {
        if (cachedResult) {
            speak(buildCostSentence(cachedResult, transcript, intentName));
            return;
        }

        if (!costForm || !urls.cost_estimate_json) {
            speak("Open the cost estimate tab and ask again.");
            return;
        }

        try {
            const response = await fetch(urls.cost_estimate_json, {
                method: "POST",
                body: new FormData(costForm),
            });

            if (response.status === 400) {
                speak("Some inputs need fixing", () => costForm.submit());
                return;
            }

            if (!response.ok) {
                speak("Sorry, I couldn't calculate the estimate right now.");
                return;
            }

            const data = await response.json();
            cachedResult = data;
            speak(buildCostSentence(data, transcript, intentName), () => costForm.submit());
        } catch (e) {
            console.warn("Cost estimate JSON fetch failed:", e);
            speak("Sorry, I couldn't calculate the estimate right now.");
        }
    };

    const isPersonPage = Boolean(cachedResult && cachedResult.person_name);

    const buildCostSentence = (data, transcript, intentName) => {
        const suffix = isPersonPage ? " including immigration" : "";
        const prefix = isPersonPage ? `For ${data.person_name}, ` : "";
        if (intentName === "year_one" || transcript.includes("year one") || transcript.includes("year 1")) {
            return `${prefix}the Year 1 total cost is ${formatGbp(data.year_1_total_gbp)}.`;
        }
        if (intentName === "year_two" || transcript.includes("year two") || transcript.includes("year 2")) {
            return `${prefix}the Year 2 total cost is ${formatGbp(data.year_2_total_gbp)}.`;
        }
        if (intentName === "multiple" || transcript.includes("multiple")) {
            return `${prefix}the two-year cost${suffix} is ${Number(data.multiple_of_home_pay).toFixed(2)} times home pay.`;
        }
        return `${prefix}the two-year cost${suffix} is ${formatGbp(data.two_year_total_gbp)}, which is ${Number(data.multiple_of_home_pay).toFixed(2)} times home pay.`;
    };

    const HANDLERS = {
        navigate: (_text, tab) => {
            const targetUrl = urls[tab];
            if (!targetUrl) {
                speak("I don't have a link for that section.");
                return;
            }
            const label = tab.replace("_", " ");
            speak(`Showing ${label}.`, () => {
                window.location.href = targetUrl;
            });
        },
        summary: (text) => {
            if (needsTeamFirst()) {
                suggestTeamThenAnswer("summary", null, text);
                return;
            }
            if (pageTab === "analytics" && team && analyticsVoice) {
                const parts = [
                    `On Analytics, ${team.team_size} people use ${analyticsVoice.budget_used_pct}% of the budget`,
                ];
                if (analyticsVoice.home_pay_pct !== null && analyticsVoice.home_pay_pct !== undefined) {
                    parts.push(`home pay is ${analyticsVoice.home_pay_pct}% of net cost`);
                }
                if (analyticsVoice.top_group_label) {
                    parts.push(
                        `${analyticsVoice.top_group_label} is the largest ${analyticsVoice.breakdown_by || "group"} share at ${analyticsVoice.top_group_share_pct}%`
                    );
                }
                speak(`${parts.join(", ")}.`);
                return;
            }
            if (team) {
                const statusPhrase = team.within_budget
                    ? `within budget by ${formatGbp(team.difference_gbp)}`
                    : `over budget by ${formatGbp(team.difference_gbp)}`;
                const biggestPhrase = team.biggest_cost_label
                    ? ` After home pay, the biggest cost is ${team.biggest_cost_label} at ${formatGbp(team.biggest_cost_gbp)}, including ${formatGbp(team.tax_on_tax_gbp)} of tax on tax.`
                    : "";
                speak(`${team.team_size} people, ${formatGbp(team.total_gbp)} over two years, ${statusPhrase}.${biggestPhrase}`);
                return;
            }
            if (cachedResult) {
                speak(buildCostSentence(cachedResult, text, "total"));
                return;
            }
            if (costForm) {
                return handleCostQuestion(text, "total");
            }
            speak("Choose a team on the Group page first.");
        },
        budget: (text) => {
            if (needsTeamFirst()) {
                suggestTeamThenAnswer("budget", null, text);
                return;
            }
            if (!team) {
                speak("Choose a team on the Group page first.");
                return;
            }
            const phrase = team.within_budget
                ? `within budget by ${formatGbp(team.difference_gbp)}`
                : `over budget by ${formatGbp(team.difference_gbp)}`;
            speak(`The budget is ${formatGbp(team.budget_gbp)}, and the team is ${phrase}.`);
        },
        how_many: (text) => {
            if (needsTeamFirst()) {
                suggestTeamThenAnswer("how_many", null, text);
                return;
            }
            if (!team) {
                speak("Choose a team on the Group page first.");
                return;
            }
            speak(`There are ${team.team_size} people on the team.`);
        },
        most_expensive: (text) => {
            if (needsTeamFirst()) {
                suggestTeamThenAnswer("most_expensive", null, text);
                return;
            }
            if (!team || !team.most_expensive_name) {
                speak("Choose a team on the Group page first.");
                return;
            }
            speak(`The most expensive person is ${team.most_expensive_name} at ${formatGbp(team.most_expensive_gbp)}.`);
        },
        visa: () => {
            const routeName = immigration.recommended_route;
            const totalText = immigration.total_gbp ? ` and the immigration cost is ${formatGbp(immigration.total_gbp)}` : "";
            speak(`The recommended route is ${routeName}${totalText}.`);
        },
        year_one: (text) => handleCostQuestion(text, "year_one"),
        year_two: (text) => handleCostQuestion(text, "year_two"),
        multiple: (text) => handleCostQuestion(text, "multiple"),
        total: async (text) => {
            if (!cachedResult && !costForm) {
                if (needsTeamFirst()) {
                    suggestTeamThenAnswer("total", null, text);
                    return;
                }
                if (team) {
                    speak(`The team total over two years is ${formatGbp(team.total_gbp)}.`);
                    return;
                }
            }
            await handleCostQuestion(text, "total");
        },
        unknown: () => {
            speak("You can ask for summary, budget, total, year one, visa, or say show analytics.");
        },
    };

    const NAV_VERBS = ["show", "open", "go to"];
    const NAV_TABS = [
        { tab: "analytics", keywords: ["analytics", "chart", "charts", "breakdown"] },
        { tab: "immigration", keywords: ["immigration", "visa"] },
        { tab: "sources", keywords: ["sources", "source", "citations"] },
        { tab: "cost_estimate", keywords: ["cost estimate", "estimate", "calculator", "group", "individual"] },
    ];

    const INTENTS = [
        {
            name: "navigate",
            match: (text) => {
                const hasVerb = NAV_VERBS.some((v) => text.includes(v));
                if (!hasVerb) return null;
                const found = NAV_TABS.find((t) => t.keywords.some((k) => text.includes(k)));
                return found ? { tab: found.tab } : null;
            },
        },
        { name: "budget", keywords: ["budget", "within budget", "over budget"] },
        { name: "how_many", keywords: ["how many", "headcount", "team size", "people"] },
        { name: "most_expensive", keywords: ["most expensive", "priciest", "highest cost"] },
        { name: "summary", keywords: ["summary", "summarise", "summarize", "overview"] },
        { name: "visa", keywords: ["visa", "route"] },
        { name: "year_one", keywords: ["year one", "year 1"] },
        { name: "year_two", keywords: ["year two", "year 2"] },
        { name: "multiple", keywords: ["multiple"] },
        { name: "total", keywords: ["total", "cost", "two year", "2-year", "2 year"] },
        { name: "unknown", keywords: [] },
    ];

    const matchIntent = (text) => {
        for (const entry of INTENTS) {
            if (entry.name === "navigate") {
                const navMatch = entry.match(text);
                if (navMatch) return { name: "navigate", tab: navMatch.tab };
                continue;
            }
            if (entry.keywords.some((kw) => text.includes(kw))) {
                return { name: entry.name, tab: null };
            }
        }
        return { name: "unknown", tab: null };
    };

    const classifyIntent = async (text) => {
        const csrfToken = panel?.querySelector('input[name="csrfmiddlewaretoken"]')?.value || "";
        const endpoint = urls.voice_intent || "voice/intent/";
        const formData = new FormData();
        formData.append("text", text);
        if (csrfToken) {
            formData.append("csrfmiddlewaretoken", csrfToken);
        }

        try {
            const response = await fetch(endpoint, {
                method: "POST",
                body: formData,
            });
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            const data = await response.json();
            if (!data || !data.intent) {
                throw new Error("Invalid intent payload");
            }
            return {
                name: data.intent,
                tab: data.tab || null,
                method: data.method === "llm" ? "llm" : "keywords",
            };
        } catch (_err) {
            const fallback = matchIntent(text);
            return {
                name: fallback.name,
                tab: fallback.tab,
                method: "keywords",
            };
        }
    };

    const handleTranscript = async (rawText) => {
        const text = (rawText || "").toLowerCase().trim();
        if (userBubble) userBubble.textContent = text;
        if (statusEl) statusEl.textContent = "Thinking…";

        const matched = await classifyIntent(text);
        if (methodEl) {
            methodEl.textContent = matched.method === "llm" ? "via LLM" : "via keywords";
        }
        const handler = HANDLERS[matched.name] || HANDLERS.unknown;
        await handler(text, matched.tab);

        if (statusEl) statusEl.textContent = "Answered";
    };

    closeBtn?.addEventListener("click", () => {
        panel?.classList.add("d-none");
        if ("speechSynthesis" in window) {
            window.speechSynthesis.cancel();
        }
    });

    btn.addEventListener("click", () => {
        showPanel("Listening…");
        if (userBubble) userBubble.textContent = "";
        setReply("");

        const recognition = new RecognitionCtor();
        recognition.lang = "en-GB";
        recognition.interimResults = false;
        recognition.maxAlternatives = 1;

        recognition.onresult = (event) => {
            const transcript = event.results?.[0]?.[0]?.transcript || "";
            handleTranscript(transcript);
        };

        recognition.onerror = (event) => {
            const code = event?.error || "unknown";
            console.warn("SpeechRecognition error:", code);
            if (statusEl) statusEl.textContent = "Error";
            if (code === "not-allowed") {
                speak("Microphone access is blocked. Allow microphone permission in your browser settings and try again.");
                return;
            }
            if (code === "network") {
                speak("Speech recognition hit a network error. If you are in Brave, try Chrome or Edge.");
                return;
            }
            speak("Sorry, I couldn't hear you clearly.");
        };

        recognition.onend = () => {
            if (statusEl && statusEl.textContent === "Listening…") {
                statusEl.textContent = "Ready";
            }
        };

        recognition.start();
    });

    const resumePendingVoice = () => {
        let raw = null;
        try {
            raw = sessionStorage.getItem(PENDING_KEY);
            sessionStorage.removeItem(PENDING_KEY);
        } catch (_err) {
            return;
        }
        if (!raw) return;

        let pending = null;
        try {
            pending = JSON.parse(raw);
        } catch (_err) {
            return;
        }
        if (!pending || !pending.name) return;

        const text = pending.text || "";
        const tab = pending.tab || null;

        if (team) {
            showPanel("Answered");
            if (userBubble) userBubble.textContent = text;
            if (methodEl) methodEl.textContent = "via voice (after Suggest team)";
            const handler = HANDLERS[pending.name] || HANDLERS.unknown;
            handler(text, tab);
            return;
        }

        showPanel("Error");
        speak("I couldn't build a team with these inputs. Check the form.");
    };
    resumePendingVoice();

})();